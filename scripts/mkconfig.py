#!/usr/bin/env python3
src = "/tmp/opencode/config_download.bin"
dst = "/tmp/opencode/config_modified.xml"
data = open(src, "r", encoding="utf-8").read()

changes = [
    ('TELNETLanEnable="0"', 'TELNETLanEnable="1"'),
    ('TELNETWifiEnable="0"', 'TELNETWifiEnable="1"'),
    ('SSHLanEnable="0"', 'SSHLanEnable="1"'),
    ('<X_HW_LocalAccess Enable="1" Port="80,443" Protocol="HTTP,HTTPS"',
     '<X_HW_LocalAccess Enable="1" Port="80,443,22,23" Protocol="HTTP,HTTPS,SSH,TELNET"'),
]
for old, new in changes:
    n = data.count(old)
    print(f"{old!r}: {n} occurrence(s)")
    if n != 1:
        raise SystemExit("unexpected occurrence count; aborting")
    data = data.replace(old, new)

open(dst, "w", encoding="utf-8").write(data)
print("wrote", dst, len(data))
