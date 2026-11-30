#!/usr/bin/env python3
# the real new password is redacted here because this repo is public
import pexpect, sys, time

cmd = ("sshpass -p adminHW ssh -tt "
       "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "
       "-o HostKeyAlgorithms=ssh-rsa -o PubkeyAcceptedAlgorithms=ssh-rsa "
       "-o KexAlgorithms=diffie-hellman-group14-sha256 "
       "-c aes128-ctr -m hmac-sha2-256 -o RequiredRSASize=512 "
       "root@192.168.100.1")

c = pexpect.spawn(cmd, encoding="utf-8", timeout=20, dimensions=(40, 160))
c.logfile_read = sys.stdout

def step(label, expect, send, timeout=10):
    try:
        i = c.expect(expect, timeout=timeout)
        print(f"\n[{label} matched {i}]")
    except Exception as e:
        print(f"\n[{label} timeout: {e}]")
        print("buffer:", repr(c.before[-400:]))
        return False
    time.sleep(0.3)
    c.sendline(send)
    return True

try:
    c.expect(r"WAP>", timeout=20)
    print("\n=== cli ready ===")
    time.sleep(0.3)
    c.sendline("set userpasswd root")
    step("old password", r"[Oo]ld [Pp]assword\s*:", "adminHW")
    step("new password", r"[Nn]ew [Pp]assword\s*:", "redacted")
    step("reenter", r"[Rr]eenter|[Cc]onfirm|[Rr]epeat|[Nn]ew [Pp]assword\s*:", "redacted")
    try:
        c.expect(r"WAP>", timeout=10)
        print("\n[result]\n" + c.before.strip()[:800])
    except Exception as e:
        print("\n[result timeout]", e, repr(c.before[-400:]))
    time.sleep(0.5)
    c.sendline("save data")
    try:
        c.expect(r"WAP>", timeout=10)
        print("\n[save result]\n" + c.before.strip()[:500])
    except Exception as e:
        print("\n[save timeout]", e)
except Exception as e:
    print("\nERR:", e)
finally:
    time.sleep(1)
    c.close(force=True)
