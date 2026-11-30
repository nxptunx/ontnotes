#!/usr/bin/env python3
import socket, ssl, struct, json, sys

HOST = "192.168.100.1"
PORT = 27998

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def send(obj):
    if isinstance(obj, str):
        data = obj.encode()
    else:
        data = json.dumps(obj).encode()
    with socket.create_connection((HOST, PORT), timeout=5) as raw:
        with ctx.wrap_socket(raw, server_hostname=HOST) as s:
            s.sendall(struct.pack(">I", len(data)) + data)
            s.settimeout(5)
            try:
                hdr = s.recv(4)
                if len(hdr) < 4:
                    return f"short header: {hdr!r}"
                n = struct.unpack(">I", hdr)[0]
                buf = b""
                while len(buf) < n:
                    chunk = s.recv(n - len(buf))
                    if not chunk:
                        break
                    buf += chunk
                return buf.decode(errors="replace")
            except Exception as e:
                return f"error: {e}"

payloads = [
    "",
    "{}",
    "hello",
    '{"Command":"GetDeviceInfo"}',
    '{"cmd":"GetDeviceInfo"}',
    '{"method":"GetDeviceInfo"}',
    '{"action":"GetDeviceInfo"}',
    '{"Request":"GetDeviceInfo"}',
    '{"Type":"GetDeviceInfo"}',
    '{"command":"help"}',
    '[1,2,3]',
    'null',
]
for p in payloads:
    print(f"--- SEND: {p!r}")
    print("RECV:", send(p)[:500])
