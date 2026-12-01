import json
import unittest
from io import BytesIO
from email.message import Message
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from elevator_server import Handler, TOKEN, allowed_web_host, local_web_address


class WebAccessTests(unittest.TestCase):
    def handler(self, host='172.20.10.2:8765', peer='172.20.10.4', local='172.20.10.2', origin=None):
        handler=Handler.__new__(Handler)
        handler.server=SimpleNamespace(server_port=8765)
        handler.client_address=(peer,50000)
        handler.connection=MagicMock()
        handler.connection.getsockname.return_value=(local,8765)
        handler.headers=Message()
        handler.headers['Host']=host
        if origin is not None: handler.headers['Origin']=origin
        handler.headers['X-Device-Token']=TOKEN
        handler.headers['Content-Type']='application/json'
        body=json.dumps({'command':'volume','value':7}).encode()
        handler.headers['Content-Length']=str(len(body))
        handler.rfile=BytesIO(body)
        handler.path='/api/command'
        handler.respond=MagicMock()
        return handler

    def test_local_and_lan_addresses_exclude_public_and_vpn(self):
        for address in ('127.0.0.1','10.1.2.3','172.20.10.2','192.168.1.2'):
            self.assertTrue(local_web_address(address),address)
        for address in ('26.207.89.147','8.8.8.8','0.0.0.0','172.32.0.1','bad',None):
            self.assertFalse(local_web_address(address),address)

    def test_only_actual_interface_or_loopback_host_is_accepted(self):
        for host in ('172.20.10.2:8765','127.0.0.1:8765','localhost:8765'):
            self.assertTrue(allowed_web_host(host,'172.20.10.2',8765),host)
        for host in ('attacker.example:8765','172.20.10.3:8765','172.20.10.2:80',None):
            self.assertFalse(allowed_web_host(host,'172.20.10.2',8765),host)
        self.assertTrue(self.handler().allowed())
        self.assertFalse(self.handler(peer='26.207.89.147').allowed())

    def test_phone_commands_require_same_origin_and_token(self):
        for origin in ('http://172.20.10.2:8765',None):
            with patch('elevator_server.elevator') as device:
                handler=self.handler(origin=origin)
                handler.do_POST()
                device.command.assert_called_once_with({'command':'volume','value':7})
                handler.respond.assert_called_once_with(200,{'ok':True})
        for origin,token in (('https://attacker.example',TOKEN),('http://localhost:8765',TOKEN),('http://172.20.10.2:8765','wrong')):
            with patch('elevator_server.elevator') as device:
                handler=self.handler(origin=origin)
                handler.headers.replace_header('X-Device-Token',token)
                handler.do_POST()
                self.assertEqual(handler.respond.call_args.args[0],403)
                device.command.assert_not_called()


if __name__=='__main__': unittest.main()
