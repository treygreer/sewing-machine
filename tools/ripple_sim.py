import numpy as np
def run(P, C, Rs, Vrms=120.0, L=100e-6, f=60.0, Vf=0.9, cycles=14, dt=2e-6):
    Vp=Vrms*2**0.5; w=2*np.pi*f
    n=int(cycles/f/dt); Vc=Vp-2*Vf-5; i=0.0
    ic=[];il=[];vc=[]
    for k in range(n):
        t=k*dt; v=abs(Vp*np.sin(w*t))-2*Vf
        # inductor current through bridge (unidirectional)
        di=(v-Rs*i-Vc)/L
        i=max(0.0,i+di*dt)
        Il=P/max(Vc,20.0)
        Vc+= (i-Il)/C*dt
        if t>(cycles-4)/f: ic.append(i-Il); il.append(i); vc.append(Vc)
    ic=np.array(ic); il=np.array(il); vc=np.array(vc)
    return dict(Iavg=il.mean(), Irms_line=np.sqrt((il**2).mean()), Ic_rms=np.sqrt((ic**2).mean()),
                Vmean=vc.mean(), Vpp=vc.max()-vc.min(), Vmin=vc.min(), Ipk=il.max(), Pin=Vrms*np.sqrt((il**2).mean()))
if __name__=="__main__":
    print("case, Vrms, Rs, C(uF), P_bus -> I_avg, I_line_rms, I_cap120_rms, Vmean, Vpp, I_pk, PF")
    for name,P,C in [("Sailrite 150W",150,470e-6),("Sailrite 250W",250,470e-6),("Wheel 500W",500,940e-6),("Wheel 700W",700,940e-6),("Wheel 700W 1can",700,470e-6)]:
        for V in (108,120,132):
            for Rs in (0.3,0.6,1.0):
                r=run(P,C,Rs,V)
                pf=P/(V*r['Irms_line'])
                print(f"{name:16s} {V:3d} {Rs:.1f} {C*1e6:4.0f} {P:4d} -> {r['Iavg']:.2f} {r['Irms_line']:.2f} {r['Ic_rms']:.2f} {r['Vmean']:.0f} {r['Vpp']:.0f} {r['Ipk']:.1f} {pf:.2f}")
