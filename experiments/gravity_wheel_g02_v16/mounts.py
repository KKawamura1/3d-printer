"""V16E fixed structure; V16D rotor, latch, and guard geometry unchanged.

Assembly coordinates: axle at z=0; DUPLO receiver base at -AXIS_HEIGHT.
Port adapters return to horizontal and align on the existing course grid.
This is a static assembly prototype, not a verified support-free print.
"""
import math
import cadquery as cq
from brickcad.standards import BALL_TRACK,DUPLO
from brickcad.course_contract import course_fit,add_course_receiver_features,RECEIVER_DEPTH_MM
from brickcad.model import receiver
from brickcad.course_section_profiles import passage_section_wire
from . import design as d

PORT_X=6*DUPLO.pitch-.1
PORT_RISE=3*DUPLO.height
AXIS_HEIGHT=PORT_RISE+BALL_TRACK.radius+BALL_TRACK.floor+DUPLO.height
FOOT_H=6.35
AXIAL_FACE=16.7
BEARING_Y=32.
TRANSITION_START_R=80.
STATIONS=24
GUIDE_FOOT_X=5*DUPLO.pitch

def foot(x,y):
    """V14 receiver + conical ceiling, same E31 contract as the course."""
    p=course_fit(nx=2,ny=2,height_units=1,height=FOOT_H)
    outer=(cq.Workplane("XY").box(p.width,p.depth,p.height,
           centered=(True,True,False)).edges("|Z").fillet(.8))
    s=receiver(p,outer,RECEIVER_DEPTH_MM,.25).val()
    s=add_course_receiver_features(s,p.tubes(),p.tube_radius,
                                   receiver_depth=RECEIVER_DEPTH_MM)
    return s.translate((x,y,-AXIS_HEIGHT))

def cone(x,y):
    # V14 proven receiver ceiling geometry; preserve insertion depth.
    return cq.Solid.makeCone(4.68,.15,8.,
        d.vec(x,y,-AXIS_HEIGHT+4.74),d.vec(0,0,1))

def post(x,y,top,dx=12.,dy=12.):
    bottom=-AXIS_HEIGHT+FOOT_H-.2
    return d.box(dx,dy,top-bottom,x,y,(top+bottom)/2)

def bearing(side):
    """Only a hub-sized thrust face approaches the rotor; no broad side rub."""
    y=side*BEARING_Y
    outer=foot(0.,y).fuse(post(0.,y,0.,12.,10.))
    lo,hi=((-37.,-AXIAL_FACE) if side<0 else (AXIAL_FACE,37.))
    boss=d.cyl(6.,hi-lo,0.,lo,0.)
    # Front and rear support same clearance bore. Headed shaft needs a
    # positive retainer for final child-safe assembly (not yet designed).
    outer=outer.fuse(boss)
    if side>0:
        outer=outer.fuse(d.fixed_latch())
    return outer.cut(d.cyl(d.BORE_R,hi-lo+2.,0.,lo-1.,0.)).cut(cone(0.,y)).clean()

def guard_mount():
    """Fixed arc on a central E31 foot, with no supports inside R56."""
    base=d.fixed_parts()["guard"]
    return base.fuse(foot(0.,0.)).fuse(post(0.,0.,-59.,10.,12.)).cut(cone(0.,0.)).clean()

def path(t):
    """Cubic Hermite centreline, tangent 35deg at moving end, 0 at port."""
    a=math.radians(d.TILT)
    x0=TRANSITION_START_R*math.cos(a)
    z0=TRANSITION_START_R*math.sin(a)
    dx=PORT_X-x0
    z1=PORT_RISE
    slope=math.tan(a)*dx
    z=(2*t**3-3*t*t+1)*z0+(t**3-2*t*t+t)*slope+(-2*t**3+3*t*t)*z1
    dz=(6*t*t-6*t)*z0+(3*t*t-4*t+1)*slope+(-6*t*t+6*t)*z1
    return x0+t*dx,z,math.atan2(dz,dx)

def wires(t):
    x,z,a=path(t)
    w=cq.Workplane(cq.Plane(origin=(x,0,z),xDir=(0,1,0),
                           normal=(math.cos(a),0,math.sin(a))))
    outer=w.rect(32.,32.).val()
    r=BALL_TRACK.radius
    inner=passage_section_wire(w,floor=-r,radius=r,roof=r,blend=0.)
    return outer,inner

def transition():
    pairs=[wires(i/STATIONS) for i in range(STATIONS+1)]
    outer=cq.Solid.makeLoft([p[0] for p in pairs],ruled=True)
    inner=cq.Solid.makeLoft([p[1] for p in pairs],ruled=True)
    return outer,inner

def guide_with_mount(side):
    # Remove the old straight guide beyond the exact 80mm joint plane.
    # Overlap by 0.2mm into its unmodified straight section before union.
    outer,inner=transition()
    raw=d.box(26.2,32.,32.,67.1,0.,0.)
    r=BALL_TRACK.radius
    bore=cq.Solid.makeLoft([d.circle_wire(x,r) for x in (53.,81.)],ruled=True)
    straight=raw.cut(d.cyl(d.GUARD_R,34.,0,-17.,0.)).cut(bore)
    straight=d.rot(straight,-d.TILT)
    bore=d.rot(bore,-d.TILT)
    if side<0:
        straight,outer,inner,bore=(d.rot(s,180.) for s in (straight,outer,inner,bore))
    # The vertical pillar is cut by the same ball passage as the guide.
    # Extend the pillar into the shell to avoid a tangential-only contact.
    tx=GUIDE_FOOT_X
    x0=path(0.)[0]
    t=(tx-x0)/(PORT_X-x0)
    z=path(t)[1]*side
    x=tx*side
    pillar=post(x,0.,z-5.,10.,16.)
    body=straight.fuse(outer).fuse(foot(x,0.)).fuse(pillar)
    return body.cut(inner).cut(bore).cut(cone(x,0.)).clean()

def fixed_parts():
    return {"stand_front":bearing(-1),"stand_rear":bearing(1),
            "guard_mount":guard_mount(),"entry_adapter":guide_with_mount(1),
            "exit_adapter":guide_with_mount(-1)}

def axle():
    return d.cyl(d.AXLE_R,77.,0.,-39.,0.).fuse(
        d.cyl(5.5,3.,0.,-42.,0.)).clean()

def checks():
    parts=fixed_parts()
    result={}
    for name,s in parts.items():
        result["valid_"+name]=s.isValid() and len(s.Solids())==1
        result["receiver_on_base_"+name]=abs(s.BoundingBox().zmin+AXIS_HEIGHT)<.02
    sweep=d.cyl(d.R,32.,0.,-16.,0.)
    for name,s in parts.items():
        result["outside_rotor_sweep_"+name]=s.intersect(sweep).Volume()<.1
    # Include pawl and pivot swept envelope; the rear latch is intentionally
    # in the pawl path, so test its underlying bearing boss separately.
    hardware=d.pivot_pin().fuse(d.return_stop())
    for a in range(0,360,10):
        for name in ("stand_front","stand_rear","guard_mount","entry_adapter","exit_adapter"):
            result[f"hardware_{a}_{name}"]=parts[name].intersect(d.rotor_at(hardware,a)).Volume()<.1
    # Worst nominal axial play: the rotor may touch a small thrust face,
    # but the large rotor/lever surfaces must not enter either stand.
    travel=AXIAL_FACE-16.
    for shift in (-travel,travel):
        shifted_sweep=sweep.translate((0,shift,0))
        for name in ("stand_front","stand_rear"):
            result[f"axial_sweep_{shift}_{name}"]=parts[name].intersect(shifted_sweep).Volume()<.1
        for a in range(0,360,15):
            h=d.rotor_at(hardware,a).translate((0,shift,0))
            result[f"axial_hardware_{shift}_{a}"]=all(
                parts[name].intersect(h).Volume()<.1 for name in ("stand_front","stand_rear"))
    shaft=axle()
    for name in ("stand_front","stand_rear"):
        result["shaft_clear_"+name]=parts[name].intersect(shaft).Volume()<.1
    names=list(parts)
    for i,name in enumerate(names):
        for other in names[i+1:]:
            result[f"fixed_clear_{name}_{other}"]=parts[name].intersect(parts[other]).Volume()<.1
    # Ball at both actual port/transition centre paths, plus floor-side offset.
    for side,name in ((1,"entry_adapter"),(-1,"exit_adapter")):
        s=parts[name]
        for i in range(STATIONS+1):
            x,z,a=path(i/STATIONS)
            for offset in (0.,-.65):
                p=(side*x-offset*math.sin(a),0.,side*z+offset*math.cos(a))
                sphere=cq.Solid.makeSphere(d.BALL_R,d.vec(*p),angleDegrees1=-90)
                result[f"ball_{name}_{i}_{offset}"]=s.intersect(sphere).Volume()<.1
    result["horizontal_port"]=abs(path(1.)[2])<1e-9
    for side in (-1,1):
        floor=AXIS_HEIGHT+side*PORT_RISE-BALL_TRACK.radius
        n=(floor-BALL_TRACK.floor)/DUPLO.height
        result[f"course_floor_grid_{side}"]=abs(n-round(n))<1e-9
    return result
