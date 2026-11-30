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
    time.sleep(0.3)
    c.sendline("set userpasswd")
    try:
        c.expect(r"WAP>", timeout=6)
        print("\n[captured]\n" + c.before.strip()[:2000])
    except Exception as e:
        print("\n[timeout, capturing buffer]\n" + c.before.strip()[:2000])
        print("ERR:", e)
finally:
    time.sleep(0.5)
    c.close(force=True)
