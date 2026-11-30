#!/usr/bin/env python3
import pexpect, sys, time

cmd = ("sshpass -p adminHW ssh -tt "
       "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "
       "-o HostKeyAlgorithms=ssh-rsa -o PubkeyAcceptedAlgorithms=ssh-rsa "
       "-o KexAlgorithms=diffie-hellman-group14-sha256 "
       "-c aes128-ctr -m hmac-sha2-256 -o RequiredRSASize=512 "
       "root@192.168.100.1")

child = pexpect.spawn(cmd, encoding="utf-8", timeout=20, dimensions=(40, 120))
child.logfile_read = sys.stdout

def send(line, wait=2):
    time.sleep(0.5)
    child.sendline(line)
    time.sleep(wait)

try:
    child.expect(r"WAP>|[$#] ", timeout=20)
    print("\n--- got CLI prompt")
    send("su", 3)
    send("shell", 3)
    send("id", 2)
    send("uname -a", 2)
    send("pwd", 2)
    send("ls /mnt/jffs2 | head -20", 2)
    time.sleep(1)
except Exception as e:
    print("\nERR:", e)
finally:
    child.close(force=True)
