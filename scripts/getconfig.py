#!/usr/bin/env python3
import re, sys, time
sys.path.insert(0, "/tmp/opencode")
from authreq import Session

s = Session()
print("login:", s.login())
time.sleep(1)

cfg = s.raw("/html/ssmp/cfgfile/cfgfile.asp")
open("/tmp/opencode/cfgfile_page.html", "w").write(cfg)
m = re.search(r'name="onttoken"[^>]*value="([0-9a-f]+)"', cfg)
if not m:
    m = re.search(r'id="onttoken"[^>]*value="([0-9a-f]+)"', cfg)
if not m:
    m = re.search(r'var onttoken\s*=\s*"([0-9a-f]+)"', cfg)
if not m:
    m = re.search(r'name="hwonttoken"[^>]*value="([0-9a-f]+)"', cfg)
print("onttoken:", m.group(1) if m else "NOT FOUND")
if not m:
    sys.exit(1)
tok = m.group(1)

print("StartFileLoad:", s.raw("/html/ssmp/common/StartFileLoad.asp")[:200])
time.sleep(1)

data = ("x.X_HW_Token=" + tok).encode()
try:
    body = s.raw("/html/ssmp/cfgfile/cfgfiledown.cgi?&RequestFile=html/ssmp/cfgfile/cfgfile.asp", data)
    open("/tmp/opencode/config_download.bin", "wb").write(body.encode("latin-1", errors="replace"))
    print("downloaded bytes:", len(body))
    print("first 300:", repr(body[:300]))
except Exception as e:
    print("download error:", e)
