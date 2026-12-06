#!/usr/bin/env python3
"""Descarga el blackbox (dataflash) de INAV por USB usando MSPv2.

Uso: python3 tools/flash_dl.py /dev/ttyACM0 salida.bbl
Decodificar con blackbox_decode (github.com/iNavFlight/blackbox-tools).
"""
import os, termios, time, sys, struct

MSP_DATAFLASH_SUMMARY = 70
MSP_DATAFLASH_READ = 71

dev, out = sys.argv[1], sys.argv[2]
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


time.sleep(0.3)
ready, sectors, total, used = struct.unpack('<BIII', req(MSP_DATAFLASH_SUMMARY)[:13])
print(f'flash: total={total} usado={used}', flush=True)
data = bytearray()
addr = 0
t0 = time.time()
while addr < used:
    n = min(4096, used - addr)
    for _ in range(5):
        try:
            r = req(MSP_DATAFLASH_READ, struct.pack('<IH', addr, n))
            break
        except TimeoutError:
            time.sleep(0.2)
    else:
        sys.exit(f'timeout en {addr}')
    if struct.unpack('<I', r[:4])[0] != addr:
        continue
    chunk = r[4:]
    if not chunk:
        break
    data += chunk
    addr += len(chunk)
    if addr % (512 * 1024) < len(chunk):
        print(f'{addr / 1e6:.1f} MB  {time.time() - t0:.0f}s', flush=True)
open(out, 'wb').write(data)
print('listo:', len(data), 'bytes en', round(time.time() - t0), 's')
