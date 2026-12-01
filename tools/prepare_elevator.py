"""Fetch the official YOLOX-s ONNX asset once; verify before local inference."""
from pathlib import Path
import hashlib
import urllib.request

ROOT=Path(__file__).resolve().parent.parent
TARGET=ROOT/'.local/models/yolox_s.onnx'
URL='https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx'
SHA256='c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063'

def main():
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    if not TARGET.exists():
        temp=TARGET.with_suffix('.download')
        with urllib.request.urlopen(URL,timeout=30) as source, temp.open('wb') as dest:
            while chunk:=source.read(1024*1024): dest.write(chunk)
        if hashlib.sha256(temp.read_bytes()).hexdigest()!=SHA256: raise RuntimeError('Downloaded model checksum mismatch')
        temp.replace(TARGET)
    if hashlib.sha256(TARGET.read_bytes()).hexdigest()!=SHA256: raise RuntimeError('Local model checksum mismatch')
    print('Official YOLOX-s ONNX verified: '+str(TARGET.stat().st_size)+' bytes')

if __name__=='__main__':main()
