"""Local elevator demo: ESP32 video/actuators, CPU person detection, Vietnamese dashboard."""
from __future__ import annotations
import argparse, base64, copy, ipaddress, json, math, secrets, socket, sys, threading, time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from PIL import Image
import numpy as np
ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
sys.path.insert(0, str(PROJECT / '.tools/python'))
import serial
from serial.tools import list_ports
from network_transport import TCPTransport, DEVICE_PORT, valid_device_ip, read_network_settings, remember_device_ip
from elevator_vision import PersonDetector

VERSION = 'elevator-demo-2.0.3'
TOKEN = secrets.token_urlsafe(24)
SETTINGS = PROJECT / '.local/elevator-settings.json'
DEFAULTS = {'rotation':180, 'confidence':.35, 'door_split':.62, 'cabin':[0.,0.,1.,1.], 'automatic':True,'reference_mode':True}

def validate_config(data):
    result = {}
    for key, value in data.items():
        if key == 'rotation':
            if type(value) is not int or value not in (0,90,180,270): raise ValueError('Góc xoay không hợp lệ')
        elif key in ('confidence','door_split'):
            low, high = (.15,.85) if key == 'confidence' else (.2,.9)
            if type(value) not in (int,float) or not math.isfinite(value) or not low <= value <= high: raise ValueError('Ngưỡng hoặc vùng cửa ngoài giới hạn')
        elif key == 'cabin':
            if (not isinstance(value,list) or len(value)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in value)
                or value[2]-value[0]<.1 or value[3]-value[1]<.1): raise ValueError('Vùng khoang phải rộng/cao ít nhất 10% ảnh')
        elif key in ('automatic','reference_mode'):
            if type(value) is not bool: raise ValueError('Trạng thái tự động không hợp lệ')
        else: raise ValueError('Thiết lập không được hỗ trợ')
        result[key] = value
    return result

def alert_for(total, front, rear):
    if total > 5: return 'overload',3
    if total == 5: return 'full',1
    if 0 < total < 5 and front >= 2 and rear < 3: return 'doorway',2
    return ('occupied',0) if total else ('empty',0)

class StableCounts:
    def __init__(self): self.candidate=None; self.hits=0; self.confirmed=None
    def update(self, counts):
        counts=tuple(counts)
        self.hits = self.hits+1 if self.candidate==counts else 1
        self.candidate=counts
        required=3 if counts[0]==0 else (4 if self.confirmed and counts[0]<self.confirmed[0] else 2)
        if self.hits >= required:
            self.confirmed=counts
            return counts
        return None

def analyze(detector, image, config, rotate=True):
    picture=Image.open(BytesIO(image)).convert('RGB')
    if rotate and config['rotation']: picture=picture.rotate(-config['rotation'], expand=True)
    encoded=BytesIO(); picture.save(encoded,format='JPEG',quality=90)
    gray=np.asarray(picture.convert('L'))
    if rotate and float(gray.mean())<45 and float(np.percentile(gray,95))<110:
        return encoded.getvalue(), {'width':picture.width,'height':picture.height,'count':None,'door_count':None,'rear_count':None,
            'boxes':[],'inference_ms':0,'source':'camera','valid':False,'cabin':config['cabin'],
            'door_y':config['cabin'][1]+(config['cabin'][3]-config['cabin'][1])*config['door_split'],
            'error':'Ảnh quá tối. Bổ sung ánh sáng ngoài để camera thấy người; chưa coi đây là khoang trống.'}
    result=detector.detect(encoded.getvalue(),config['confidence'],use_reference=bool(rotate and config.get('reference_mode',True)))
    x0,y0,x1,y1=config['cabin']; split=y0+(y1-y0)*config['door_split']
    boxes=[]; front=0
    for box in result['boxes']:
        cx=(box['x1']+box['x2'])/2/result['width']; cy=(box['y1']+box['y2'])/2/result['height']
        if not x0<=cx<=x1 or not y0<=cy<=y1: continue
        box['zone']='door' if cy>=split else 'rear'; front+=box['zone']=='door'; boxes.append(box)
    total=len(boxes); back=total-front
    status,track=alert_for(total,front,back)
    result.update(boxes=boxes,count=total,door_count=front,rear_count=back,status=status,track=track,
                  cabin=config['cabin'],door_y=split,source='camera' if rotate else 'sample')
    return encoded.getvalue(),result

class Elevator:
    def __init__(self, port='COM4', start=True):
        self.lock=threading.RLock(); self.connect_lock=threading.Lock(); self.model_lock=threading.Lock()
        self.config=copy.deepcopy(DEFAULTS)
        try: self.config.update(validate_config(json.loads(SETTINGS.read_text(encoding='utf-8'))))
        except (OSError,ValueError,TypeError): pass
        self.config_epoch=0; self.stable=StableCounts()
        self.device=None; self.generation=0; self.port=port; self.usb_port=port; self.transport='usb'; self.paused=False
        self.telemetry=None; self.seen=0; self.pending=None; self.raw=None; self.raw_id=0; self.raw_time=0
        self.vision=None; self.vision_time=0; self.jpeg=None; self.vision_id=0; self.vision_error=None; self.frames={}; self.last_decision=None
        self.logs=deque(maxlen=60); self.model=None; self.benchmark=[]; self.benchmark_running=False
        self.samples=list(sorted((PROJECT/'Ảnh').glob('*.webp')))
        self.wifi_host=read_network_settings().get('device_host',''); self.last_wifi_try=0
        self.last_manual_ping=0
        self.running=True
        if start:
            threading.Thread(target=self._connect_loop,daemon=True).start()
            threading.Thread(target=self._vision_loop,daemon=True).start()

    def log(self, message, kind='info'):
        with self.lock: self.logs.append({'time':time.strftime('%H:%M:%S'),'message':str(message)[:350],'kind':kind})

    def ready(self): return self.device is not None and self.telemetry is not None and time.monotonic()-self.seen<5

    def send(self, command):
        with self.lock:
            if not self.device: raise ValueError('Chưa kết nối ESP32')
            self.device.write((command+'\n').encode('ascii'))

    def disconnect(self, stop=True, pause=True):
        with self.lock:
            self.paused=pause; self.generation+=1
            if self.device:
                if stop:
                    try: self.device.write(b'AUTO OFF\nPREVIEW_OFF\n')
                    except OSError: pass
                self.device.close()
            self.device=None; self.telemetry=None; self.seen=0; self.pending=None
            self.raw=None; self.jpeg=None; self.vision=None; self.stable=StableCounts()

    def connect(self, port=None, host=None):
        with self.connect_lock:
            with self.lock: generation=self.generation
            if host:
                host=valid_device_ip(host)
                new=TCPTransport(host, read_network_settings().get('device_token'), port=DEVICE_PORT)
                kind='wifi'; target=host
            else:
                port=port or self.port
                if port not in {p.device for p in list_ports.comports()}: raise ValueError('Không thấy cổng USB ESP32')
                new=serial.Serial(port=None,baudrate=115200,timeout=.25,write_timeout=2)
                new.dtr=False; new.rts=False; new.port=port; new.open(); kind='usb'; target=port
            with self.lock:
                if generation!=self.generation: new.close(); raise ValueError('Kết nối đã bị hủy')
                if self.device: self.device.close()
                self.generation+=1; generation=self.generation; self.device=new; self.port=target; self.transport=kind
                self.paused=False; self.telemetry=None; self.seen=0; self.pending=None; self.raw=None
                self.stable=StableCounts(); self.vision=None; self.jpeg=None
                if host: self.wifi_host=host; remember_device_ip(host)
                else: self.usb_port=port
                threading.Thread(target=self._read,args=(new,generation),daemon=True).start()
                new.write(b'PREVIEW_ON\n'+(b'AUTO ON\n' if self.config['automatic'] else b'AUTO OFF\n'))
            self.log('Đã kết nối '+target+' qua '+('Wi-Fi' if host else 'USB'),'ok')

    def _connect_loop(self):
        last_try=0
        while self.running:
            try:
                self._keep_manual_alive()
                with self.lock:
                    disconnected=self.device is None and not self.paused
                    t=self.telemetry or {}; host=t.get('wifi_ip') if t.get('wifi_connected') else None
                    switch=self.device is not None and self.transport=='usb' and host and time.monotonic()-self.last_wifi_try>15
                if disconnected and time.monotonic()-last_try>4:
                    last_try=time.monotonic()
                    if self.wifi_host:
                        try: self.connect(host=self.wifi_host); continue
                        except (OSError,ValueError): pass
                    if self.usb_port in {p.device for p in list_ports.comports()}: self.connect(port=self.usb_port)
                    else:
                        try: self.connect(host=socket.gethostbyname('iot-elevator.local'))
                        except OSError: pass
                elif switch:
                    self.last_wifi_try=time.monotonic()
                    try: self.connect(host=host)
                    except (OSError,ValueError): pass  # Retain USB until Wi-Fi authentication succeeds.
            except (OSError,ValueError) as exc: self.log(exc,'error')
            time.sleep(.5)

    def _keep_manual_alive(self):
        with self.lock:
            now=time.monotonic()
            if (not self.config['automatic'] and self.ready() and
                    self.telemetry.get('manual_active') and now-self.last_manual_ping>=2):
                self.send('MANUAL_KEEPALIVE'); self.last_manual_ping=now

    def _read(self, device, generation):
        buffer=bytearray()
        try:
            while self.running and generation==self.generation:
                data=device.read(4096)
                if not data: continue
                buffer.extend(data)
                while b'\n' in buffer:
                    row,_,buffer=buffer.partition(b'\n')
                    with self.lock:
                        if generation!=self.generation: return
                        self.process(row)
                if len(buffer)>16384: buffer.clear()
        except (OSError,ValueError) as exc:
            with self.lock:
                if generation==self.generation:
                    self.log('Mất kết nối: '+str(exc),'error'); self.device=None; self.telemetry=None; self.pending=None
                    self.raw=None; self.vision=None; self.jpeg=None; self.stable=StableCounts()
                    try: device.close()
                    except OSError: pass

    def process(self, row):
        try: m=json.loads(row)
        except (ValueError,UnicodeError): return
        if not isinstance(m,dict): return
        kind=m.get('type'); now=time.monotonic()
        if kind=='telemetry' and m.get('version')==VERSION:
            if self.telemetry and m.get('uptime_ms',0)<self.telemetry.get('uptime_ms',0):
                self.stable=StableCounts(); self.vision=None; self.raw=None
                self.send('PREVIEW_ON'); self.send('AUTO ON' if self.config['automatic'] else 'AUTO OFF')
            self.telemetry=m; self.seen=now
        elif kind=='ack': self.log(m.get('message',''), 'ok' if m.get('ok') else 'error')
        elif kind=='camera_error': self.log('Camera lỗi '+str(m.get('code')),'error')
        elif kind=='frame_begin':
            self.pending=None
            if type(m.get('id')) is int and type(m.get('bytes')) is int and 0<m['bytes']<=200000:
                self.pending={'id':m['id'],'size':m['bytes'],'data':bytearray(),'started':now}
        elif kind=='frame_chunk' and self.pending and m.get('id')==self.pending['id']:
            try: self.pending['data'].extend(base64.b64decode(m.get('data',''),validate=True))
            except (ValueError,TypeError): self.pending=None; return
            if len(self.pending['data'])>self.pending['size'] or now-self.pending['started']>8: self.pending=None
        elif kind=='frame_end' and self.pending and m.get('id')==self.pending['id']:
            pending=self.pending; self.pending=None; image=bytes(pending['data'])
            if len(image)==pending['size'] and image[:2]==b'\xff\xd8' and image[-2:]==b'\xff\xd9' and now-pending['started']<=8:
                self.raw=image; self.raw_id+=1; self.raw_time=now

    def _vision_loop(self):
        try:
            model=PersonDetector()
            remembered=model.prepare_references()
            self.model=model
            self.log(f'Đã nhớ {remembered} ảnh demo; chỉ dùng sau khi khớp hình học','ok')
            self.run_benchmark()
        except Exception as exc: self.vision_error='Không tải được mô hình: '+str(exc); return
        seen=None
        while self.running:
            with self.lock:
                key=(self.generation,self.raw_id,self.config_epoch)
                image=self.raw; config=copy.deepcopy(self.config)
                usable=self.ready() and image and time.monotonic()-self.raw_time<5
            if not usable or key==seen: time.sleep(.08); continue
            seen=key
            try:
                with self.model_lock: jpeg,result=analyze(self.model,image,config)
                now=time.monotonic()
                with self.lock:
                    if key[0]!=self.generation or key[2]!=self.config_epoch or not self.ready() or now-self.raw_time>5: continue
                    valid=result.get('valid',True)
                    if not valid: self.stable=StableCounts()
                    confirmed=self.stable.update((result['count'],result['door_count'],result['rear_count'])) if valid else None
                    result['confirmed']=confirmed is not None; result['stable_hits']=self.stable.hits
                    self.jpeg=jpeg; self.vision=result; self.vision_id+=1; self.vision_time=now; self.vision_error=result.get('error')
                    self.frames[self.vision_id]=jpeg
                    while len(self.frames)>4: del self.frames[next(iter(self.frames))]
                    effective=self.stable.confirmed if valid else None
                    if effective and self.config['automatic']:
                        self.send('COUNT %d %d %d'%effective)
                        if confirmed and confirmed!=self.last_decision:
                            self.last_decision=confirmed
                            self.log('Xác nhận %d người · cửa %d · phía sau %d'%confirmed,'ok')
            except Exception as exc:
                self.vision_error='Không phân tích được ảnh: '+str(exc); self.log(self.vision_error,'error'); time.sleep(.4)

    def _persist_config(self):
        SETTINGS.parent.mkdir(exist_ok=True)
        tmp=SETTINGS.with_suffix('.tmp'); tmp.write_text(json.dumps(self.config,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(SETTINGS)

    def set_config(self, data):
        values=validate_config(data)
        with self.lock:
            self.config.update(values); self.config_epoch+=1; self.stable=StableCounts(); self.vision=None; self.jpeg=None
            self._persist_config()
            if self.device and ('automatic' in values or self.config['automatic']):
                self.send('AUTO ON' if self.config['automatic'] else 'AUTO OFF')
        self.log('Đã lưu cấu hình vùng đếm / tự động')

    def command(self, data):
        kind=data.get('command')
        if not self.ready(): raise ValueError('ESP32 chưa sẵn sàng')
        if kind in ('light','fan'):
            on=data.get('on')
            if type(on) is not bool: raise ValueError('Trạng thái bật/tắt phải là true hoặc false')
            with self.lock:
                if not self.ready(): raise ValueError('ESP32 chưa sẵn sàng')
                if not self.telemetry.get('manual_outputs_supported'):
                    raise ValueError('Cần nạp firmware mới để điều khiển đèn và quạt')
                self.send(('LED' if kind=='light' else 'FAN')+(' ON' if on else ' OFF'))
                self.config['automatic']=False; self.config_epoch+=1; self.last_manual_ping=0
                self._persist_config()
            self.log(('Bật ' if on else 'Tắt ')+('đèn' if kind=='light' else 'quạt')+' · điều khiển thủ công','ok')
            return
        if kind=='volume':
            value=data.get('value')
            if type(value) is not int or not 0<=value<=30: raise ValueError('Âm lượng phải từ 0 đến 30')
            command=f'DFPLAYER_VOLUME {value}'
        elif kind=='play':
            track=data.get('track')
            if type(track) is not int or track not in (1,2,3): raise ValueError('Bài phải là 1, 2 hoặc 3')
            command=f'DFPLAYER_INDEX {track}'
        elif kind=='stop_audio': command='DFPLAYER_STOP'
        elif kind=='check_audio': command='DFPLAYER_CHECK'
        else: raise ValueError('Lệnh không hợp lệ')
        self.send(command); self.log('Gửi '+command)

    def run_benchmark(self):
        with self.lock:
            if self.benchmark_running: return
            self.benchmark_running=True; self.benchmark=[]
        def work():
            try:
                if self.model is None: raise ValueError('Mô hình chưa sẵn sàng')
                for i,path in enumerate(self.samples):
                    with self.model_lock: _,result=analyze(self.model,path.read_bytes(),DEFAULTS,rotate=False)
                    result.update(id=i+1,title=path.stem)
                    with self.lock: self.benchmark.append(result)
            except Exception as exc: self.log('Kiểm thử ảnh: '+str(exc),'error')
            finally: self.benchmark_running=False
        threading.Thread(target=work,daemon=True).start()

    def snapshot(self):
        with self.lock:
            ready=self.ready(); age=time.monotonic()-self.vision_time if self.vision else None
            return {'ready':ready,'transport':self.transport,'port':self.port,'telemetry':self.telemetry,
                    'config':copy.deepcopy(self.config),'vision':copy.deepcopy(self.vision),'vision_id':self.vision_id,
                    'analysis_age':round(age,1) if age is not None else None,'vision_error':self.vision_error,
                    'logs':list(self.logs),'wifi_host':self.wifi_host,'model_ready':self.model is not None,
                    'reference_count':len(self.model.references.entries) if self.model and self.model.references else 0,
                    'benchmark':copy.deepcopy(self.benchmark),'benchmark_running':self.benchmark_running,
                    'samples':[{'id':i+1,'title':p.stem} for i,p in enumerate(self.samples)]}

elevator=None

LAN_NETWORKS = tuple(ipaddress.IPv4Network(cidr) for cidr in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))

def local_web_address(value):
    try:
        address=ipaddress.IPv4Address(value)
        return address.is_loopback or any(address in network for network in LAN_NETWORKS)
    except (ValueError,TypeError): return False

def allowed_web_host(host, local_address, port):
    hosts={f'localhost:{port}',f'127.0.0.1:{port}'}
    if local_web_address(local_address): hosts.add(f'{local_address}:{port}')
    return host in hosts

def lan_web_urls(port):
    try:
        addresses={info[4][0] for info in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET,socket.SOCK_STREAM)}
    except OSError: return []
    return [f'http://{address}:{port}/' for address in sorted(addresses)
            if local_web_address(address) and not ipaddress.IPv4Address(address).is_loopback]

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def allowed(self):
        return local_web_address(self.client_address[0]) and allowed_web_host(
            self.headers.get('Host'),self.connection.getsockname()[0],self.server.server_port)
    def respond(self, status, data, mime='application/json; charset=utf-8'):
        body=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode('utf-8')
        self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        try: self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError): pass
    def do_GET(self):
        if not self.allowed(): return self.respond(403,{'error':'Host không hợp lệ'})
        path=urlparse(self.path).path
        if path=='/api/state': return self.respond(200,{**elevator.snapshot(),'token':TOKEN})
        if path=='/api/ports': return self.respond(200,[{'port':p.device,'description':p.description} for p in list_ports.comports()])
        if path=='/api/frame.jpg':
            with elevator.lock:
                revision=parse_qs(urlparse(self.path).query).get('id',[None])[0]
                jpeg=elevator.frames.get(int(revision)) if revision and revision.isdigit() else elevator.jpeg
            return self.respond(200,jpeg,'image/jpeg') if jpeg else self.respond(404,{'error':'Chưa có ảnh AI'})
        if path.startswith('/api/sample/'):
            try:
                index=int(path.rsplit('/',1)[1])-1
                if not 0<=index<len(elevator.samples): raise ValueError()
                im=Image.open(elevator.samples[index]).convert('RGB'); im.thumbnail((1024,1024))
                b=BytesIO(); im.save(b,format='JPEG',quality=88); return self.respond(200,b.getvalue(),'image/jpeg')
            except (ValueError,OSError): return self.respond(404,{'error':'Không có ảnh mẫu'})
        files={'/':('elevator.html','text/html; charset=utf-8'),'/elevator.css':('elevator.css','text/css; charset=utf-8'),'/elevator.js':('elevator.js','application/javascript; charset=utf-8')}
        if path in files:
            name,mime=files[path]; return self.respond(200,(ROOT/name).read_bytes(),mime)
        return self.respond(404,{'error':'Không tìm thấy'})
    def do_POST(self):
        origin=self.headers.get('Origin')
        if not self.allowed() or (origin and origin != f'http://{self.headers.get("Host")}'): return self.respond(403,{'error':'Origin không hợp lệ'})
        if self.headers.get('X-Device-Token')!=TOKEN: return self.respond(403,{'error':'Thiếu token'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=4096 or self.headers.get_content_type()!='application/json': raise ValueError('Nội dung không hợp lệ')
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict): raise ValueError('Cần JSON object')
            path=urlparse(self.path).path
            if path=='/api/command': elevator.command(data)
            elif path=='/api/config': elevator.set_config(data)
            elif path=='/api/benchmark': elevator.run_benchmark()
            elif path=='/api/connect':
                if data.get('transport')=='wifi': elevator.connect(host=data.get('host') or socket.gethostbyname('iot-elevator.local'))
                else: elevator.connect(port=data.get('port','COM4'))
            elif path=='/api/disconnect': elevator.disconnect()
            else: raise ValueError('Đường dẫn không hợp lệ')
            self.respond(200,{'ok':True})
        except (ValueError,TypeError,OSError) as exc: self.respond(400,{'error':str(exc)})

def main():
    global elevator
    parser=argparse.ArgumentParser(); parser.add_argument('--port',default='COM4'); parser.add_argument('--http-port',type=int,default=8765)
    parser.add_argument('--http-host',default='0.0.0.0',help='0.0.0.0: LAN + localhost; 127.0.0.1: localhost only')
    args=parser.parse_args(); elevator=Elevator(args.port)
    http=ThreadingHTTPServer((args.http_host,args.http_port),Handler)
    print(f'Elevator demo: http://localhost:{args.http_port}',flush=True)
    if args.http_host=='0.0.0.0':
        for url in lan_web_urls(args.http_port): print(f'Dien thoai cung Wi-Fi: {url}',flush=True)
    try: http.serve_forever()
    except KeyboardInterrupt: pass
    finally: elevator.running=False; elevator.disconnect(); http.server_close()

if __name__=='__main__': main()
