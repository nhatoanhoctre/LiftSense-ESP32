import socket
import threading
import unittest
from network_transport import TCPTransport, valid_device_ip

TOKEN = 'a' * 48

class NetworkTests(unittest.TestCase):
    def serve(self, handler):
        listener = socket.socket()
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        port = listener.getsockname()[1]
        errors = []
        def worker():
            try:
                client, _ = listener.accept()
                with client:
                    client.settimeout(3)
                    handler(client)
            except Exception as exc:
                errors.append(exc)
            finally:
                listener.close()
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        return port, thread, errors

    @staticmethod
    def auth(client):
        line = client.makefile('rb').readline()
        if line != ('AUTH ' + TOKEN + '\n').encode():
            raise AssertionError('Invalid authentication request')
        return b'{"type":"transport","transport":"wifi","authenticated":true}\n'

    def test_tcp_auth_preserves_following_data_and_detects_disconnect(self):
        def handler(client):
            client.sendall(self.auth(client) + b'first\nsecond\n')
            self.assertEqual(client.recv(100), b'STATUS\n')
        port, thread, errors = self.serve(handler)
        device = TCPTransport('127.0.0.1', TOKEN, port)
        device.write(b'STATUS\n')
        result = bytearray()
        while b'second\n' not in result:
            result.extend(device.read(3))
        self.assertEqual(result, b'first\nsecond\n')
        thread.join(3)
        with self.assertRaises(ConnectionError):
            device.read(10)
        device.close()
        self.assertEqual(errors, [])

    def test_invalid_ip_and_authentication_are_rejected(self):
        for value in ('iot.local', '0.0.0.0', '255.255.255.255', '224.0.0.1', '1.2.3.4\nSTATUS', True, 123):
            with self.assertRaises(ValueError): valid_device_ip(value)
        def handler(client):
            client.recv(512)
            client.sendall(b'{"authenticated":false}\n')
        port, thread, errors = self.serve(handler)
        with self.assertRaises(ConnectionError): TCPTransport('127.0.0.1', TOKEN, port)
        thread.join(3)
        self.assertEqual(errors, [])

if __name__ == '__main__': unittest.main()
