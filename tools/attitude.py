#!/usr/bin/env python3
"""Lee el horizonte de INAV (MSP_ATTITUDE) por USB durante unos segundos y muestra el promedio.

Uso: python3 tools/attitude.py /dev/ttyACM0 [segundos]
Sirve para verificar que la placa esta nivelada: con el ala apoyada con las puntas a la misma altura,
el roll deberia dar ~0. Si da X grados, la placa esta inclinada X grados respecto del ala.
"""
import os, termios, time, sys, struct

MSP_ATTITUDE = 108
dev = sys.argv[1]; secs = float(sys.argv[2]) if len(sys.argv) > 2 else 3
fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd); a[0] = 0; a[1] = 0; a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL; a[3] = 0
a[4] = a[5] = termios.B115200
termios.tcsetattr(fd, termios.TCSANOW, a)


def crc8(data):
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ 0xD5) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c


buf = bytearray()


def req(cmd):
    global buf
    hdr = struct.pack('<BHH', 0, cmd, 0)
    os.write(fd, b'$X<' + hdr + bytes([crc8(hdr)]))
    end = time.time() + 0.5
    while time.time() < end:
        try:
            buf += os.read(fd, 4096)
        except BlockingIOError:
            time.sleep(0.002)
        i = buf.find(b'$X>')
        if i < 0 or len(buf) < i + 8:
            continue
        del buf[:i]
        _, c, ln = struct.unpack('<BHH', buf[3:8])
        if len(buf) < 9 + ln:
            continue
        frame = bytes(buf[:9 + ln]); del buf[:9 + ln]
        if c == cmd and crc8(frame[3:8 + ln]) == frame[8 + ln]:
            return frame[8:8 + ln]
    raise TimeoutError


time.sleep(0.3)
rs, ps = [], []
end = time.time() + secs
while time.time() < end:
    r, p, y = struct.unpack('<hhh', req(MSP_ATTITUDE)[:6])
    rs.append(r / 10); ps.append(p / 10)
    time.sleep(0.05)
print(f'roll {sum(rs)/len(rs):+.1f} grados (positivo = ala derecha abajo)   pitch {sum(ps)/len(ps):+.1f} (INAV: negativo = nariz arriba)   muestras {len(rs)}')
