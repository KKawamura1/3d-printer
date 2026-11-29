"""GW02-V16C dynamics sensitivity; reduced-order model, NOT physical validation.

Ball rolls radially in a rigid rotating pocket; transverse ball motion, latch
contact/relock, bearing deformation, early escape, and actual slicer mass are
not solved. Guard is idealized as closed until the final index. All dynamics
units SI; CAD volume/inertia converted from mm units.
"""
from dataclasses import dataclass, asdict
import argparse
import json
import math

G = 9.80665

@dataclass(frozen=True)
class Parameters:
    rotor_mass_g: float = 30.
    rotor_inertia_kg_m2: float = 30e-3 * .0315**2
    ball_mass_g: float = 4.
    axle_radius_mm: float = 2.45
    axle_mu: float = .15
    guard_mu: float = .15
    tilt_deg: float = 35.
    inner_mm: float = 26.13
    outer_mm: float = 44.87
    start_r_mm: float = 31.
    start_angle_deg: float = 5.
    dt: float = .0005

def simulate(p=Parameters()):
    """Integrate positive rotation up to 180deg or first stall.

    Rotor+ball angular momentum I(theta,r)*omega includes the 2mr*rdot*omega
    term. Radial effective mass 1.4m approximates solid-sphere rolling.
    Bearing normal load approximated by static weight. Guard uses effective
    tangential drag at ball-center radius; coefficient is not measured PLA
    sliding friction. Radial end impact is inelastic. No release impulse.
    """
    M,m=p.rotor_mass_g/1000,p.ball_mass_g/1000
    I=p.rotor_inertia_kg_m2
    th,w,r,v,t=math.radians(p.start_angle_deg),0.,p.start_r_mm/1000,0.,0.
    inner,outer=p.inner_mm/1000,p.outer_mm/1000
    if not (M>0 and m>0 and I>0 and inner<=r<=outer and p.dt>0):
        raise ValueError("Invalid model parameters")
    tilt=math.radians(p.tilt_deg)
    ta=p.axle_mu*(M+m)*G*p.axle_radius_mm/1000
    wa,wg,peak=0.,0.,0.
    while t<12 and th<math.pi:
        phi=tilt-th
        J=I+m*r*r
        radial=r*w*w-G*math.sin(phi)
        N=max(0.,m*radial) if r>=outer-1e-8 else 0.
        tg=p.guard_mu*N*r
        drive=m*G*r*math.cos(phi)-2*m*r*v*w
        alpha=(drive-ta-tg)/J
        wn=w+alpha*p.dt
        if wn<=0 and alpha<0:
            break
        vn=v+radial/1.4*p.dt
        rn=r+vn*p.dt
        if rn<inner:
            rn,vn=inner,max(0.,vn)
        if rn>outer:
            rn,vn=outer,min(0.,vn)
        step=max(0.,wn)*p.dt
        wa+=ta*step
        wg+=tg*step
        th+=step
        w,r,v=wn,rn,vn
        t+=p.dt
        peak=max(peak,w)
    return dict(reached_180=th>=math.pi, angle_deg=min(180.,math.degrees(th)),
                seconds=t, final_omega_rad_s=w, peak_omega_rad_s=peak,
                final_ball_radius_mm=r*1000,
                axle_loss_mJ=wa*1000,guard_loss_mJ=wg*1000)

def cad_solid_properties(*, lightweight=True):
    """Exact CAD solid volume and axis inertia; not actual infill mass."""
    from experiments.gravity_wheel_g02_v16 import design as d
    import cadquery as cq
    moving=list(d.rotor_halves(lightweight=lightweight))
    for a in (0.,180.):
        moving.extend(d.rot(s,a) for s in (d.lever(),d.pivot_pin(),d.return_stop()))
    moving.extend(d.cyl(1.75,32.,x,-16.,z) for x,z in d.JOIN)
    rho=1.24e-6 # kg/mm^3
    groups=[]
    for s in moving:
        volume=s.Volume()
        c=s.Center()
        inertia=cq.Shape.matrixOfInertia(s)[1][1]+volume*(c.x*c.x+c.z*c.z)
        groups.append((volume,inertia))
    vol=sum(v for v,_ in groups)
    return dict(volume_mm3=vol,solid_mass_g=vol*rho*1000,
                solid_inertia_kg_m2=sum(i for _,i in groups)*rho*1e-6,
                caveat="Additive nominal solids, symmetric rest configuration. "
                       "Axle treated as stationary; overlaps/fill not subtracted.")

def sweep():
    from dataclasses import replace
    rows=[]
    for M in (25.,30.,40.,60.,77.):
        for m in (3.5,4.):
            for a in (.1,.15,.2,.3):
                for g in (.05,.15,.3):
                    p=Parameters(rotor_mass_g=M,rotor_inertia_kg_m2=M/1000*.0315**2,
                                 ball_mass_g=m,axle_mu=a,guard_mu=g)
                    rows.append(dict(parameters=asdict(p),**simulate(p)))
    return rows

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cad",action="store_true")
    args=parser.parse_args()
    report={"model":"reduced-order, assumed friction and inertia", "cases":sweep()}
    if args.cad:
        report["cad_solid"]=cad_solid_properties()
        report["cad_baseline"]=cad_solid_properties(lightweight=False)
    print(json.dumps(report,indent=2))
