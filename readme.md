my notes on the huawei ont at 192.168.100.1

why i wrote this

i was asked to look for vulnerabilities on the gateway at 192.168.100.1 and then to see if i could get some kind of shell access on it. i was okay to test it, so i went from a quiet scan all the way to an ssh session and a restricted shell. this file is just my running notes so i remember what i did, what worked and what did not. i am writing it like i would in a notebook, so it is messy but it has all the steps.

the device

it is a huawei echolife hg8145v5 optical network terminal, which is the little box the fibre line comes into. the certificate on the web server says the common name is ont dot huawei dot com and the vendor on the mac address lookup is huawei technologies. the web pages are stamped with a build date around july 2022. the operating system fingerprint came back as a very old linux 4.4.219 kernel on an arm64 chip. the box is on the local network and my machine was at 192.168.100.244. the login page javascript also told me the product name is hg8145v5, the config mode is common4 and the app version is 1.1.1.1.

first pass with nmap

i started with a syn scan with service detection, scripts and os detection. the host was up. ports 53 and 80 were open. ports 21, 22, 23 and 8022 came back filtered, which usually means something is dropping the packets rather than refusing them. port 80 answered both plain http and tls, which was a bit strange, and the certificate was self signed by a huawei fixed network product ca. the os guess was a linux kernel somewhere in the 3 to 5 range, and the later service fingerprints narrowed that down to 4.4.219.

then i did a udp scan of the top ports. 53 udp was open, 67 udp for dhcp was open or filtered, and 1900 udp for ssdp was open or filtered. dns recursion worked, the reply had the recursion flags set and it resolved external names, so the box is acting as a resolver for the lan. the chaos version query timed out so i did not get a version string that way.

full tcp scan and the extra services

a full tcp scan later found three more ports that the first scan missed. 27998 was a tls service with a certificate whose common name was ont plugin. 37443 was a upnp service using portable sdk for upnp devices version 1.12.0 on linux 4.4.219. 37444 was a tls wrapped service that closed immediately and gave me nothing useful. i tried ssdp discovery with both a unicast and a multicast m search but got no replies at all. the upnp http paths i tried all returned a waiting page that redirects to slash, so there was no exposed description document to read.

what i found wrong with it

there is a public proof of concept for a stack buffer overflow in the ont plugin daemon on port 27998. the protocol is a four byte length prefixed json body and the daemon copies the body into a fixed 20480 byte stack buffer without checking the size. a body of that size or bigger crashes the handler and it does not need any login. i did not run this against the live box because it would knock the service over, which would be disruptive. the fingerprint matched exactly though, the certificate name and the length prefixed json replies were the same as in the proof of concept, so i am fairly sure it applies.

the kernel is end of life and has a lot of known issues. the upnp library version is old and is affected by a denial of service issue from a crafted ssdp message. tls 1.1 is still enabled on the web port and the certificate is self signed, so the web traffic can be intercepted on a shared lan. the dns resolver is open to recursion, which means it can be used in amplification attacks. there is also a known issue tracked as cve 2025 49599 affecting this model where a low privilege user can turn off the ont firewall, but i could not read the exact firmware string without logging in so i cannot confirm it is present. the device also ships with default credentials on both the web side and the cli side, which is how i got in.

the web login

the login page has a few hints in the javascript. the form posts to login dot cgi with a user name, a base64 encoded password, a language and a one time token fetched from getrandcount dot asp. the password encoding is just standard base64, i checked the helper script. there is a lockout after three bad logins so i did not want to guess too much.

i tried three documented defaults in order. root with adminhw failed. epuser with userep failed. telecomadmin with admintelecom worked. i got a page back with the page name variable set to index dot asp, which is the success response. the failure response sets it to slash instead.

a small gotcha here, the first few attempts after that kept failing because i was in a hurry. the token endpoint returns a byte order mark in front of the hex token, so i had to strip that, and the device also needs a couple of seconds between requests. once i slowed down and stripped the byte order mark it worked every time. the session is tracked with a cookie that holds a sid value and the language and an id. there is also a single web session, so a new login kicks the old one off. i had to keep that in mind while i was scripting requests.

getting to the config

i pulled the menu array from the authenticated side and looked at every page. there is no telnet or ssh toggle in the web interface at all. there is a configuration file management page though, under the ssmp config file area. the page has a download form that posts to cfgfiledown dot cgi with the page token, and an upload form that posts a multipart file to cfgfileupload dot cgi with a request token in the query string and an ont token field in the body.

i downloaded the configuration backup. it came down as plain xml even though the root element says dbencrypt equals 1. it was about 354 kilobytes. i saved a copy before changing anything, so i could compare and roll back if i needed to.

inside the xml i found the access control section. the lan telnet flag was zero, the lan ssh flag was zero, the wifi telnet flag was zero, and the local access rule only listed ports 80 and 443 with http and https. the cli telnet access node was already set to one on port 23. there was a root cli user with an encrypted password and a salt. i did not touch any of the password fields.

the change i made

i made a copy of the config and changed only four things. i set the lan telnet flag to one, the wifi telnet flag to one, the lan ssh flag to one, and i added ports 22 and 23 with ssh and telnet to the local access rule. i left all the wan flags at zero so nothing was exposed outside the lan. i checked the diff to make sure nothing else moved, and it was just those lines.

i logged in again, pulled fresh request and ont tokens from the config page, and posted the modified file as a multipart upload with the field name the page expects. the device accepted it and the response was a normal page with no error. after about half a minute the device was back and port 22 was open. port 23 was still filtered, so for some reason the ssh side came up and telnet did not, which was fine by me.

ssh access

the ssh banner is dropbear 2019.78. the modern openssh client refused it at first because the host key is the old ssh rsa type. i had to allow ssh rsa for both host keys and public keys, force the diffie hellman group14 sha256 key exchange, force aes128 ctr and hmac sha2 256, and lower the required rsa size. with all of that set, the root login with the default cli password worked. before that i had to install a small helper called sshpass because it was not on my machine, and the python ssh library was not available either. it printed a warning that the password is the default value and should be changed.

one more oddity, a plain non interactive ssh command opened a channel and then got reset. an interactive session with a pseudo terminal worked. using pexpect with a real terminal was the reliable way to drive it, because the cli does not like commands being fired at it without a tty.

inside the device

after login the prompt is wap. the su command works and gives a super user wap prompt, then the shell command drops into what says it is busybox 1.31.1 ash with a dopra linux prompt. this is the huawei restricted shell. every normal command i tried, including help, ls, echo, cat, uname and busybox, came back with the message that the command is not existed. so it is not a full shell and getting a complete one would need one of the known shell completion patches for this firmware. i stopped there because i had what i came for, which was shell level access over ssh. i did not want to start changing the firmware or installing patches on a live device.

checking routerpwn

i also checked the local routerpwn folder for anything that might apply. the huawei section only has exploits for much older models like the hg553, hg556a, hg866, hg8245, hg8247, hg520, hg510 and smartax mt880. there is an hg8245 backdoor entry but it is only a link to an advisory with no local code. there is a mac to wpa key generator for the hg8245 and hg8247, and a zynos configuration decompressor generator, but that is for old zynos huawei devices and not this one. nothing in the collection matched the hg8145v5, so the useful path was the config edit instead.

things that did not work

the first token attempts failed because of the byte order mark and because i was too fast between requests. a plain ssh command with no pseudo terminal got reset after the channel opened. the default tls settings in the modern ssh client reject the old host key, so i had to add the legacy flags. the busybox shell accepts no commands at all. the ssdp discovery got no answers on either unicast or multicast. the upnp paths returned the waiting page. the version bind dns query timed out.

what i would do next

i would turn off tls 1.1 and move the web interface to 443 with a trusted certificate. i would lock the dns resolver down to just the lan subnets. i would disable upnp if it is not needed. i would also block port 27998 and port 37443 from anything that does not need them. and if i want a full shell later i need to find the right shell completion patch for this firmware, and i would only do that on a spare unit, not the live one.

secrets left out

i left out the hashed password values, the salts, the wireless network names, the device mac address and any public addresses, because this is a public repo. the commands and the steps are here but those device specific values are not. the default credentials are included because they are vendor defaults that are already public and you need them to follow the steps.

changing the cli password

after i got in i changed the cli password away from the default. the command is set userpasswd root and it prompts for the old password then the new one twice. i saved the change with save data. i checked that the new password works and that the old one is rejected. i am not writing the new password here because this repo is public.

remote access

the ont sits behind carrier nat so a normal port forward on it would not be reachable from the internet. i installed tailscale on the machine that is on the ont lan and logged that machine in. then i set up a small forwarder on its tailscale address that listens on port 2222 and hands the connection to the router ssh port. from any device on my tailnet i can ssh to that tailscale address on port 2222 and get the router cli. i also asked tailscale to advertise the lan subnet, but the forwarder is the part i rely on because this device has odd firewall rules that stop tailscale from adding its own chains. the connect scripts stay outside this public repo because they contain my password. if the machine reboots i run the start script to bring the daemon and the forwarder back.

what else is in here

there is a folder called scripts with the little programs i used to do all of this, and a folder called evidence with the raw scan output, the saved web pages and the longer write up. the scripts are normal code so they have capitals and dashes in the flags, the funny lowercase style was only for my notes above.

i did not put my own configuration backup in here. that file has my wireless names, password hashes and salts in it and i did not want a copy of that on the public internet. i also scrubbed the device mac address out of the scan output and the longer write up, and i scrubbed the old one time tokens out of the saved pages. if you want the raw output with the mac back in it, i can add that later.
