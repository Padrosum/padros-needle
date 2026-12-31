import os, subprocess
b = open("/content/pn/BITTI").read().strip() if os.path.exists("/content/pn/BITTI") else ""
t = subprocess.getoutput("tail -n 2 /content/pn/egit.log") if os.path.exists("/content/pn/egit.log") else ""
print("PING_BITTI=" + b)
print(t)
