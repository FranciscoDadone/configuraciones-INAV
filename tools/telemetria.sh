#!/bin/sh
# Abre mwp leyendo la telemetria CRSF que la radio GX12 copia por USB (EdgeTX: SYS > Hardware > USB-VCP = Telem Mirror;
# al enchufar elegir "USB Serial (VCP)"). En mwp: selector de protocolo = CRSF y "Connect".
DEV=$(for d in /dev/ttyACM*; do udevadm info -q property -n "$d" 2>/dev/null | grep -q 'ID_MODEL=Radiomaster_GX12' && echo "$d"; done | head -1)
[ -z "$DEV" ] && { echo "No encuentro la radio GX12 por USB (modo USB Serial / VCP)"; exit 1; }
echo "Radio en $DEV"
exec "$HOME/.local/bin/mwp" -d "$DEV" -N "$@"
