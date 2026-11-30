#!/usr/bin/env python3
import socket

ms = (
    'M-SEARCH * HTTP/1.1\r\n'
    'HOST: 192.168.100.1:1900\r\n'
    'MAN: "ssdp:discover"\r\n'
    'MX: 2\r\n'
    'ST: ssdp:all\r\n'
    '\r\n'
).encode()

for target in [('192.168.100.1', 1900), ('239.255.255.250', 1900)]:
    print('=== target', target)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(4)
    try:
        s.sendto(ms, target)
        while True:
            data, addr = s.recvfrom(8192)
            print('from', addr)
            print(data.decode(errors='replace')[:1500])
    except Exception as e:
        print('done/error:', e)
    finally:
        s.close()
