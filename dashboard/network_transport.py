"""Authenticated LAN transport using the same JSON-line protocol as USB."""
from __future__ import annotations
import ipaddress
import json
import socket
import threading
from pathlib import Path

NETWORK_SETTINGS = Path(__file__).resolve().parents[1] / '.local' / 'iot-network.json'
DEVICE_PORT = 8766
_settings_lock = threading.Lock()

def read_network_settings():
    try:
        settings = json.loads(NETWORK_SETTINGS.read_text(encoding='utf-8'))
        return settings if isinstance(settings, dict) else {}
    except (OSError, ValueError):
        return {}

def valid_device_ip(value):
    try:
        if not isinstance(value, str) or value.strip() != value:
            raise ValueError()
        address = ipaddress.IPv4Address(value)
        if address.is_multicast or address.is_unspecified or str(address) == '255.255.255.255':
            raise ValueError()
        return str(address)
    except (ValueError, TypeError, ipaddress.AddressValueError):
        raise ValueError('Dia chi ESP32 phai la IPv4 hop le') from None

def remember_device_ip(host):
    host = valid_device_ip(host)
    with _settings_lock:
        settings = read_network_settings()
        settings['device_host'] = host
        NETWORK_SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        temporary = NETWORK_SETTINGS.with_suffix('.tmp')
        temporary.write_text(json.dumps(settings, indent=2), encoding='utf-8')
        temporary.replace(NETWORK_SETTINGS)

class TCPTransport:
    def __init__(self, host, token, port=DEVICE_PORT):
        self.host = valid_device_ip(host)
        if not isinstance(token, str) or len(token) != 48 or any(c not in '0123456789abcdef' for c in token):
            raise ValueError('Thieu khoa ket noi ESP32. Nap firmware Wi-Fi cua du an truoc.')
        self.socket = socket.create_connection((self.host, port), timeout=3)
        self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._write_lock = threading.Lock()
        self._buffer = bytearray()
        try:
            self.socket.sendall(('AUTH ' + token + '\n').encode('ascii'))
            greeting = bytearray()
            while b'\n' not in greeting and len(greeting) <= 512:
                chunk = self.socket.recv(512)
                if not chunk:
                    raise ConnectionError('ESP32 da dong ket noi Wi-Fi')
                greeting.extend(chunk)
            line, separator, rest = greeting.partition(b'\n')
            if not separator or json.loads(line) != {'type': 'transport', 'transport': 'wifi', 'authenticated': True}:
                raise ConnectionError('ESP32 khong xac thuc duoc ket noi Wi-Fi')
            self._buffer.extend(rest)
            self.socket.settimeout(.25)
        except Exception:
            self.socket.close()
            raise

    def read(self, size):
        if self._buffer:
            data = bytes(self._buffer[:size])
            del self._buffer[:size]
            return data
        try:
            data = self.socket.recv(size)
        except socket.timeout:
            return b''
        if not data:
            raise ConnectionError('Mat ket noi ESP32 qua Wi-Fi')
        return data

    def write(self, data):
        with self._write_lock:
            self.socket.sendall(data)
        return len(data)

    def close(self):
        try:
            self.socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.socket.close()
