#!/usr/bin/env python3
import pexpect, sys, time

cmd = ("sshpass -p adminHW ssh -tt "
       "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "
       "-o HostKeyAlgorithms=ssh-rsa -o PubkeyAcceptedAlgorithms=ssh-rsa "
       "-o KexAlgorithms=diffie-hellman-group14-sha256 "
       "-c aes128-ctr -m hmac-sha2-256 -o RequiredRSASize=512 "
       "root@192.168.100.1")

c = pexpect.spawn(cmd, encoding="utf-8", timeout=15, dimensions=(40, 160))
c.logfile_read = sys.stdout

try:
    c.expect(r"WAP>", timeout=20)
    for line in ["?", "help", "display", "modify", "password", "passwd", "user", "omcicmd"]:
        time.sleep(0.3)
        print(f"\n>>> {line}")
        c.sendline(line)
        try:
            c.expect(r"WAP>", timeout=4)
            print(f"\n[captured]\n{c.before.strip()[:1200]}")
        except Exception as e:
            print(f"\n[timeout: {e}]")
except Exception as e:
    print("\nERR:", e)
finally:
    c.close(force=True)
