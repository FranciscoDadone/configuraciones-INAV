#!/usr/bin/env python3
"""
Genera una mision INAV (.mission, formato INAV Configurator) de ascenso a altura y descenso.

  WP1  WAYPOINT a <offset> m del despegue, altura <alt>  -> con nav_wp_enforce_altitude el ala
       orbita sobre WP1 subiendo hasta alcanzar la altura antes de seguir.
  WP2  WAYPOINT mismo punto, altura <end_alt>            -> orbita bajando.
  WP3  RTH (sin aterrizaje automatico)                    -> vuelve a casa y orbita a nav_rth_home_altitude (50 m).

Uso:
  python3 tools/gen_mission.py LAT LON [--alt 3000] [--end-alt 120] [--offset 200] [--bearing 0]
                               [--amsl] [-o missions/ascenso_3000m.mission]

  LAT/LON: punto de despegue en grados decimales (ej. -31.4201 -64.1888)
  --bearing: rumbo (grados, 0 = norte) desde el despegue hacia el punto de orbita. Conviene a barlovento
             y lejos de obstaculos/publico. Debe estar a menos de nav_wp_max_safe_distance (500 m).
  --amsl:   alturas sobre el nivel del mar en vez de relativas al despegue.
"""
import argparse, math, os

R = 6371008.8

def offset(lat, lon, dist_m, bearing_deg):
    la1, lo1, b, d = math.radians(lat), math.radians(lon), math.radians(bearing_deg), dist_m / R
    la2 = math.asin(math.sin(la1) * math.cos(d) + math.cos(la1) * math.sin(d) * math.cos(b))
    lo2 = lo1 + math.atan2(math.sin(b) * math.sin(d) * math.cos(la1), math.cos(d) - math.sin(la1) * math.sin(la2))
    return math.degrees(la2), math.degrees(lo2)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("lat", type=float); p.add_argument("lon", type=float)
    p.add_argument("--alt", type=int, default=3000, help="altura maxima en m (default 3000)")
    p.add_argument("--end-alt", type=int, default=120, help="altura al terminar el descenso en m (default 120)")
    p.add_argument("--offset", type=float, default=200, help="distancia del punto de orbita en m (default 200)")
    p.add_argument("--bearing", type=float, default=0, help="rumbo hacia el punto de orbita (default 0 = norte)")
    p.add_argument("--amsl", action="store_true", help="alturas sobre el nivel del mar")
    p.add_argument("-o", "--out", default=None)
    a = p.parse_args()

    if not (-90 <= a.lat <= 90 and -180 <= a.lon <= 180): p.error("coordenadas invalidas")
    if a.offset > 500: p.error("--offset debe ser <= 500 m (nav_wp_max_safe_distance)")
    if a.offset < 120: p.error("--offset debe ser >= 120 m para que la orbita (radio 75 m) no pase sobre el despegue")
    if not (a.end_alt < a.alt): p.error("--end-alt debe ser menor que --alt")

    wlat, wlon = offset(a.lat, a.lon, a.offset, a.bearing)
    p3 = 1 if a.amsl else 0   # bit0 de P3: 0 = altura relativa al home, 1 = AMSL
    items = [
        ("WAYPOINT", wlat, wlon, a.alt, 0, 0, p3, 0),
        ("WAYPOINT", wlat, wlon, a.end_alt, 0, 0, p3, 0),
        ("RTH", 0.0, 0.0, 0, 0, 0, 0, 165),   # parameter1 = 0 -> no aterriza solo; flag 165 = fin de mision
    ]
    out = a.out or f"missions/ascenso_{a.alt}m.mission"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    lines = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', "<mission>",
             '\t<version value="2.3-pre8"/>',
             f'\t<mwp cx="{wlon:.7f}" cy="{wlat:.7f}" home-x="{a.lon:.7f}" home-y="{a.lat:.7f}" zoom="15"/>']
    for n, (act, la, lo, alt, p1, p2, p3_, flag) in enumerate(items, 1):
        lines.append(f'\t<missionitem no="{n}" action="{act}" lat="{la:.7f}" lon="{lo:.7f}" alt="{alt}" '
                     f'parameter1="{p1}" parameter2="{p2}" parameter3="{p3_}" flag="{flag}"/>')
    lines.append("</mission>")
    open(out, "w").write("\n".join(lines) + "\n")
    ref = "AMSL" if a.amsl else "sobre el despegue"
    print(f"Mision escrita en {out}")
    print(f"  WP1 orbita en {wlat:.7f}, {wlon:.7f} ({a.offset:.0f} m a {a.bearing:.0f} grados) subiendo a {a.alt} m {ref}")
    print(f"  WP2 mismo punto bajando a {a.end_alt} m {ref}")
    print(f"  WP3 RTH -> orbita sobre el despegue a 50 m (nav_rth_home_altitude), aterrizaje manual")

if __name__ == "__main__":
    main()
