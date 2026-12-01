import base64, json, time, unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from tempfile import TemporaryDirectory
from PIL import Image
from io import BytesIO
from elevator_server import Elevator, StableCounts, validate_config, alert_for, analyze, DEFAULTS, VERSION
from elevator_vision import PersonDetector, MODEL

class ElevatorTests(unittest.TestCase):
    def test_dark_camera_is_unknown_not_zero(self):
        image=BytesIO();Image.new('RGB',(320,240),(10,10,10)).save(image,format='JPEG')
        detector=MagicMock()
        _,result=analyze(detector,image.getvalue(),DEFAULTS)
        self.assertIsNone(result['count']);self.assertFalse(result['valid']);detector.detect.assert_not_called()
    def test_alert_priority_and_rear_space(self):
        for counts,track in [((0,0,0),0),((1,1,0),0),((2,1,1),0),((2,2,0),2),((4,2,2),2),((4,1,3),0),((5,2,3),1),((6,3,3),3)]:
            self.assertEqual(alert_for(*counts)[1],track)

    def test_empty_needs_three_frames_and_jitter_is_not_confirmed(self):
        s=StableCounts()
        self.assertIsNone(s.update((2,2,0)))
        self.assertEqual(s.update((2,2,0)),(2,2,0))
        self.assertIsNone(s.update((3,2,1)))
        self.assertIsNone(s.update((2,2,0)))
        for _ in range(3): self.assertIsNone(s.update((1,1,0)))
        self.assertEqual(s.update((1,1,0)),(1,1,0))
        self.assertIsNone(s.update((0,0,0)))
        self.assertIsNone(s.update((0,0,0)))
        self.assertEqual(s.update((0,0,0)),(0,0,0))

    def test_config_rejects_invalid_regions_and_nonfinite_values(self):
        self.assertEqual(validate_config({'rotation':180,'cabin':[.1,.1,.9,.9]}),{'rotation':180,'cabin':[.1,.1,.9,.9]})
        for data in ({'rotation':True},{'rotation':45},{'confidence':float('nan')},{'door_split':2},{'cabin':[0,0,.01,1]},{'cabin':[-.1,0,1,1]},{'automatic':1},{'password':'x'}):
            with self.assertRaises(ValueError): validate_config(data)

    def test_serial_frames_and_wrong_firmware(self):
        e=Elevator(start=False)
        e.process(json.dumps({'type':'telemetry','version':'old'}));self.assertIsNone(e.telemetry)
        def send(kind,**fields): e.process(json.dumps({'type':kind,**fields}))
        jpeg=b'\xff\xd8fixture\xff\xd9'
        send('frame_begin',id=1,bytes=len(jpeg));send('frame_chunk',id=1,data=base64.b64encode(jpeg).decode());send('frame_end',id=1)
        self.assertEqual(e.raw,jpeg)
        send('frame_begin',id=2,bytes=len(jpeg));send('frame_chunk',id=2,data='%%%');send('frame_end',id=2)
        self.assertEqual(e.raw_id,1)
        send('frame_begin',id=3,bytes=len(jpeg));send('frame_chunk',id=3,data=base64.b64encode(jpeg[:-2]).decode());send('frame_end',id=3)
        self.assertEqual(e.raw_id,1)

    def test_typed_volume_and_voice_commands(self):
        e=Elevator(start=False);e.device=MagicMock();e.telemetry={'version':VERSION};e.seen=time.monotonic()
        e.command({'command':'play','track':3});e.device.write.assert_called_with(b'DFPLAYER_INDEX 3\n')
        for level in (0,10,30):
            e.command({'command':'volume','value':level});e.device.write.assert_called_with(f'DFPLAYER_VOLUME {level}\n'.encode())
        for value in (True,-1,31,'10',10.5):
            with self.assertRaises(ValueError):e.command({'command':'volume','value':value})
        for value in (True,0,4,'1\nAUTO ON'):
            with self.assertRaises(ValueError):e.command({'command':'play','track':value})
        e.seen=time.monotonic()-6
        with self.assertRaises(ValueError):e.command({'command':'volume','value':10})

    def test_manual_outputs_pause_automatic_without_turning_off_other_load(self):
        e=Elevator(start=False); e.device=MagicMock(); e.seen=time.monotonic()
        e.telemetry={'version':VERSION,'manual_outputs_supported':True}; e.config['automatic']=True
        with TemporaryDirectory() as directory, patch('elevator_server.SETTINGS',Path(directory)/'settings.json'):
            for kind,on in [('light',True),('fan',True),('light',False),('fan',False)]:
                e.command({'command':kind,'on':on})
            self.assertEqual([c.args[0] for c in e.device.write.call_args_list],
                             [b'LED ON\n',b'FAN ON\n',b'LED OFF\n',b'FAN OFF\n'])
            self.assertFalse(e.config['automatic'])
            self.assertFalse(json.loads((Path(directory)/'settings.json').read_text())['automatic'])
            e.device.write.reset_mock(); e.set_config({'rotation':90})
            e.device.write.assert_not_called()
            e.set_config({'automatic':True})
            e.device.write.assert_called_once_with(b'AUTO ON\n'); self.assertTrue(e.config['automatic'])

    def test_manual_output_rejects_invalid_values_old_firmware_and_stale_connection(self):
        e=Elevator(start=False); e.device=MagicMock(); e.seen=time.monotonic()
        e.telemetry={'version':VERSION,'manual_outputs_supported':True}; e.config['automatic']=True
        for kind in ('light','fan'):
            for on in (None,0,1,'ON','false',[],{}):
                with self.assertRaises(ValueError):e.command({'command':kind,'on':on})
        e.telemetry['manual_outputs_supported']=False
        with self.assertRaises(ValueError):e.command({'command':'light','on':True})
        e.telemetry['manual_outputs_supported']=True; e.seen=time.monotonic()-6
        with self.assertRaises(ValueError):e.command({'command':'fan','on':True})
        e.device.write.assert_not_called(); self.assertTrue(e.config['automatic'])

    def test_manual_heartbeat_does_not_depend_on_camera_and_stops_in_automatic(self):
        e=Elevator(start=False); e.device=MagicMock(); e.seen=time.monotonic()
        e.telemetry={'version':VERSION,'manual_active':True}; e.config['automatic']=False; e.vision=None
        e._keep_manual_alive(); e._keep_manual_alive()
        e.device.write.assert_called_once_with(b'MANUAL_KEEPALIVE\n')
        e.last_manual_ping=0; e.config['automatic']=True
        e._keep_manual_alive(); e.device.write.assert_called_once()
        e.config['automatic']=False; e.seen=time.monotonic()-6
        e._keep_manual_alive(); e.device.write.assert_called_once()

@unittest.skipUnless(MODEL.exists(),'Download official YOLOX-s model first')
class RealImageTests(unittest.TestCase):
    def test_all_seven_images_are_detected_not_read_from_names(self):
        model=PersonDetector()
        paths=sorted((Path(__file__).resolve().parent.parent/'Ảnh').glob('*.webp'))
        expected_counts=[1,2,2,3,4,5,6];expected_tracks=[0,0,2,0,0,1,3]
        self.assertEqual(len(paths),7)
        for path,count,track in zip(paths,expected_counts,expected_tracks):
            _,result=analyze(model,path.read_bytes(),DEFAULTS,rotate=False)
            self.assertEqual(result['count'],count,path.name)
            self.assertEqual(result['track'],track,path.name)

if __name__=='__main__':unittest.main()
