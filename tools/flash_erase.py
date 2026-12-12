#!/usr/bin/env python3
"""Borra el blackbox (dataflash) de INAV por USB usando MSPv2.

Uso: python3 tools/flash_erase.py /dev/ttyACM0 respaldo.bbl
Solo borra si el flash tiene exactamente los bytes del respaldo (bajado antes con flash_dl.py):
si hay datos nuevos sin bajar, no borra.
"""
import os, termios, time, sys, struct

MSP_DATAFLASH_SUMMARY = 70
MSP_DATAFLASH_ERASE = 72

dev, backup = sys.argv[1], sys.argv[2]
size = os.path.getsize(backup)
fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0] = 0; a[1] = 0; a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL; a[3] = 0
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


def req(cmd, payload=b'', timeout=1.0):
    global buf
    hdr = struct.pack('<BHH', 0, cmd, len(payload))
    os.write(fd, b'$X<' + hdr + payload + bytes([crc8(hdr + payload)]))
    end = time.time() + timeout
    while time.time() < end:
        try:
            d = os.read(fd, 65536)
            if d:
                buf += d
        except BlockingIOError:
            time.sleep(0.001)
        i = buf.find(b'$X')
        if i < 0:
            buf = buf[-1:]
            continue
        if i > 0:
            del buf[:i]
        if len(buf) < 8:
            continue
        _, c, ln = struct.unpack('<BHH', buf[3:8])
        if len(buf) < 9 + ln:
            continue
        frame = bytes(buf[:9 + ln])
        del buf[:9 + ln]
        if frame[2:3] == b'!':
            raise RuntimeError(f'MSP error cmd {c}')
        if c != cmd or crc8(frame[3:8 + ln]) != frame[8 + ln]:
            continue
        return frame[8:8 + ln]
    raise TimeoutError(cmd)


def summary():
    return struct.unpack('<BIII', req(MSP_DATAFLASH_SUMMARY)[:13])


time.sleep(0.3)
ready, sectors, total, used = summary()
print(f'flash: total={total} usado={used}  respaldo={size}', flush=True)
if used != size:
    sys.exit('el flash no coincide con el respaldo: no se borra (bajarlo de nuevo con flash_dl.py)')
req(MSP_DATAFLASH_ERASE)
t0 = time.time()
while time.time() - t0 < 300:
    time.sleep(2)
    try:
        ready, sectors, total, used = summary()
    except TimeoutError:
        continue
    print(f'{time.time() - t0:.0f}s  ready={ready} usado={used}', flush=True)
    if ready & 1 and used == 0:
        print('borrado')
        break
else:
    sys.exit('no termino de borrar en 5 min')
