#!/usr/bin/env python3
"""Simula el AHRS de INAV (Mahony) con el giroscopo y acelerometro de un blackbox decodificado (CSV de blackbox_decode --merge-gps)
y lo compara con el horizonte que registro INAV, con distintas compensaciones centrifugas.
Uso: python3 tools/ahrs_sim.py vuelo.csv KP t_ini t_fin NONE,TR_inav,VELNED [fit]
  KP = ahrs_dcm_kp/10000 (2000 -> 0.2). Con "fit" muestra el error RMS de cada variante contra el horizonte de INAV:
  la variante con menor error es la que INAV esta usando de verdad.
"""
import csv, math, sys, statistics as st, bisect
f=sys.argv[1]; KP=float(sys.argv[2]); A,Bt=float(sys.argv[3]),float(sys.argv[4])
rows=[{k.strip():v.strip() for k,v in r.items()} for r in csv.DictReader(open(f))]
t0=float(rows[0]['time (us)']); fl=lambda r,k: float(r[k])
T=[(fl(r,'time (us)')-t0)/1e6 for r in rows]
g=9.81; G1=2037
def norm(v): n=math.sqrt(sum(x*x for x in v)); return [x/n for x in v]
def cross(a,b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def qmul(a,b):
    w1,x1,y1,z1=a; w2,x2,y2,z2=b
    return [w1*w2-x1*x2-y1*y2-z1*z2, w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2]
def q2C(q):  # body->nav rotation matrix (FRD body, NED nav)
    w,x,y,z=q
    return [[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]]
def eul(q):
    C=q2C(q); return math.degrees(math.atan2(C[2][1],C[2][2])), math.degrees(-math.asin(max(-1,min(1,C[2][0])))), (math.degrees(math.atan2(C[1][0],C[0][0]))+360)%360
def fromeul(r,p,y):
    r,p,y=[math.radians(v)/2 for v in (r,p,y)]
    cr,sr,cp,sp,cy,sy=math.cos(r),math.sin(r),math.cos(p),math.sin(p),math.cos(y),math.sin(y)
    return [cr*cp*cy+sr*sp*sy, sr*cp*cy-cr*sp*sy, cr*sp*cy+sr*cp*sy, cr*cp*sy-sr*sp*cy]
def bell(x,w=0.2): return math.exp(-x*x/(2*w*w))
def vned(r): return [fl(r,f'GPS_velned[{i}]')/100 for i in range(3)]
def run(method):
    i=bisect.bisect_left(T,A-60)  # start 60 s before window
    r=rows[i]; q=fromeul(fl(r,'attitude[0]')/10, -fl(r,'attitude[1]')/10, fl(r,'attitude[2]')/10)
    Vf=math.sqrt(sum(x*x for x in vned(r))); Vprev=Vf; lastgps=tuple(vned(r)); lastgps_t=T[i]; aEF=[0,0,0]; lastV=list(lastgps)
    out=[]
    for j in range(i+1,len(rows)):
        if T[j]>Bt: break
        dt=T[j]-T[j-1]
        if dt<=0 or dt>0.3: continue
        r=rows[j]
        w=[math.radians(fl(r,'gyroADC[0]')), -math.radians(fl(r,'gyroADC[1]')), -math.radians(fl(r,'gyroADC[2]'))]
        fF=[fl(r,'accSmooth[0]')/G1*g, -fl(r,'accSmooth[1]')/G1*g, -fl(r,'accSmooth[2]')/G1*g]
        v=tuple(vned(r))
        newgps = v!=lastgps
        C=q2C(q); Ct=[[C[k][m] for k in range(3)] for m in range(3)]  # nav->body
        # VELNED: GPS accel at each new GPS sample
        if newgps:
            gdt=T[j]-lastgps_t
            if gdt>0.02: aEF=[(v[k]-lastV[k])/gdt for k in range(3)]
            lastV=list(v); lastgps_t=T[j]
            # INAV-like lagged speed filter: pt1 with loop dt (1 ms) applied once per GPS update
            V3=math.sqrt(sum(x*x for x in v)); RC=1/(2*math.pi*3); Vf+= (0.001/(RC+0.001))*(V3-Vf)
        lastgps=v
        aB_vel=[sum(Ct[k][m]*aEF[m] for m in range(3)) for k in range(3)]
        if method=='TR_inav': V=Vf; dV=(Vf-Vprev)/dt
        elif method=='TR_ideal':
            V=math.sqrt(sum(x*x for x in v)); dV=0
        Vprev=Vf
        if method.startswith('TR'): aB=[dV, V*w[2], -V*w[1]]
        elif method=='NONE': aB=[0,0,0]
        else: aB=aB_vel
        gb=[aB[k]-fF[k] for k in range(3)]  # gravity (down) in body
        n=math.sqrt(sum(x*x for x in gb))/g
        rate=math.sqrt(sum(x*x for x in w))/4
        wr=1.0 if rate<math.radians(10) else 0.0 if rate>math.radians(20) else (math.radians(20)-rate)/math.radians(10)
        wt=bell(n-1)*wr
        est_down=[C[2][0],C[2][1],C[2][2]]  # nav down in body
        meas=norm(gb)
        e=cross(meas,est_down)
        wc=[w[k]+KP*wt*e[k] for k in range(3)]
        # heading correction from GPS course (simple)
        gs=math.hypot(v[0],v[1])
        if gs>5:
            crs=math.atan2(v[1],v[0]); _,_,yaw=eul(q); dy=(math.degrees(crs)-yaw+540)%360-180
            # rotate about nav-down axis -> body
            k_=0.2*math.radians(dy); wc=[wc[k]+k_*est_down[k] for k in range(3)]
        ang=math.sqrt(sum(x*x for x in wc))*dt
        if ang>0:
            ax=[x/ (ang/dt) for x in wc]; dq=[math.cos(ang/2)]+[ax[k]*math.sin(ang/2) for k in range(3)]
            q=qmul(q,dq); nq=math.sqrt(sum(x*x for x in q)); q=[x/nq for x in q]
        if T[j]>=A: out.append((T[j],eul(q),r))
    return out
res={m:run(m) for m in sys.argv[5].split(',')}
import os
if len(sys.argv)>6:
    for m in res:
        eL=[];eT=[]
        for (t,e,r) in res[m]:
            eL.append((e[0]-fl(r,'attitude[0]')/10)**2+(e[1]+fl(r,'attitude[1]')/10)**2)
        print(f"  {m:9} kp={KP}: RMS diferencia con el horizonte de INAV (roll+pitch) = {math.sqrt(sum(eL)/len(eL)):5.1f} grados")
    sys.exit()
if len(sys.argv)>6:
    for m in res:
        eL=[(e[0]-fl(r,'attitude[0]')/10)**2+(e[1]+fl(r,'attitude[1]')/10)**2 for (t,e,r) in res[m]]
        print(f"  {m:9} kp={KP}: RMS diferencia con el horizonte de INAV = {math.sqrt(sum(eL)/len(eL)):5.1f} grados")
    sys.exit()
print(f"{'t':>5} | {'INAVlog':>13} | {'sim TR_inav':>13} | {'sim TR_ideal':>13} | {'sim VELNED':>13} | GPS bank, gamma")
last=-9
for k,(t,_,r) in enumerate(res['TR_inav']):
    if t-last<1: continue
    last=t
    gs=fl(r,'GPS_speed (m/s)'); gam=math.degrees(math.atan2(fl(r,'navVel[2]')/100,gs))
    s=' | '.join(f"{res[m][k][1][0]:6.1f},{res[m][k][1][1]:6.1f}" for m in res)
    print(f"{t:5.0f} | {fl(r,'attitude[0]')/10:6.1f},{-fl(r,'attitude[1]')/10:6.1f} | {s} | {gam:6.1f}")
