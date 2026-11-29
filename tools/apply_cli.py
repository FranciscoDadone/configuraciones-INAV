#!/usr/bin/env python3
"""Aplica un archivo de comandos CLI de INAV por USB. Solo guarda (save) si no hubo errores."""
import os, termios, time, sys
dev, path = sys.argv[1], sys.argv[2]
fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0]=0; a[1]=0; a[2]=termios.CS8|termios.CREAD|termios.CLOCAL; a[3]=0
a[4]=a[5]=termios.B115200
termios.tcsetattr(fd, termios.TCSANOW, a)
def rd(t=0.25):
    out=b''; end=time.time()+t
    while time.time()<end:
        try:
            d=os.read(fd,4096)
            if d: out+=d; end=max(end, time.time()+0.15)
        except BlockingIOError: time.sleep(0.02)
    return out.decode(errors='replace')
os.write(fd, b'#\r\n'); rd(0.8)
lines=[l.strip() for l in open(path) if l.strip() and not l.strip().startswith('#')]
errors=[]
for l in lines:
    if l == 'save': continue
    os.write(fd, (l+'\r\n').encode()); r = rd()
    if 'ERROR' in r.upper(): errors.append((l, r.strip()))
if errors:
    print("ERRORES (no se guardo):")
    for l, r in errors: print(" ", l, "=>", r.replace('\n',' | '))
    sys.exit(1)
print(f"{len(lines)} comandos sin errores. Guardando...")
os.write(fd, b'save\r\n'); print(rd(2).strip()[-200:])
