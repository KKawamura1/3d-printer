"""V16F experimental print decomposition, not a released print plate.

A static pin is separated from the lever and the retaining arc is printed
flat, separately from its foot. Assembly contact is preserved; no new moving
interface. Remaining fixture orientations are intentionally unchanged until
the layer audit shows which interfaces need splitting.
"""
import math
import cadquery as cq
from . import design as d, mounts as m
from brickcad.course_contract import course_fit, RECEIVER_DEPTH_MM

TRIGGER_SOCKET_R=2.5
TRIGGER_BOSS_R=4.3
TRIGGER_HEAD_R=3.2
TAB_WIDTH=8.
TAB_DEPTH=5.
TAB_CLEARANCE=.25

def lever_parts():
    old=d.lever()
    # Remove the long downward-facing trigger and drill its seating socket.
    # Pin is inserted from the outside, with the flange against the lever.
    x,z=d.TRIGGER
    plate=old.fuse(d.cyl(TRIGGER_BOSS_R,3.,x,17.,z)).cut(
        d.cyl(TRIGGER_SOCKET_R,25.,x,-4.,z)).clean()
    pin=d.cyl(d.TRIGGER_R,23.,x,-3.,z).fuse(
        d.cyl(TRIGGER_HEAD_R,1.5,x,20.,z)).clean()
    return plate,pin

def support_foot(x,y):
    """E31-05 receiver with self-supporting roof above its insertion zone.

    Keep the proven socket, tube, bead, slots and entry chamfer unchanged
    through z=4.75. Above that plane, shrink the square cavity and enlarge
    the central tube envelope at 45 degrees until the annular void closes.
    The original separate centre-bore cone is still cut by each caller.
    Scoped to these support feet; do not change existing course parts.
    """
    p=course_fit(nx=2,ny=2,height_units=1,height=m.FOOT_H)
    z0=-m.AXIS_HEIGHT
    base=m.foot(x,y)
    roof_h=5.5
    # Preserve external footprint; raise the solid collar to cap the roof.
    extra=(cq.Workplane("XY",origin=(x,y,z0+m.FOOT_H-.2))
           .box(p.width,p.depth,11.5-m.FOOT_H+.2,
                centered=(True,True,False)).edges("|Z").fillet(.8).val())
    a,b=p.cavity_xy
    bottom=z0+RECEIVER_DEPTH_MM
    taper=cq.Solid.makeLoft([
        cq.Workplane("XY",origin=(x,y,bottom)).rect(a,b).val(),
        cq.Workplane("XY",origin=(x,y,bottom+roof_h))
            .rect(a-2*roof_h,b-2*roof_h).val()],ruled=True)
    tube=cq.Solid.makeCone(p.tube_radius,p.tube_radius+roof_h,roof_h,
                           d.vec(x,y,bottom),d.vec(0,0,1))
    return base.fuse(extra).cut(taper.cut(tube)).clean()

def guard_parts():
    # A tab spanning the full print-face thickness is present on every
    # layer when the arc is printed flat. The pocket is open at the top of
    # the vertical support; no roof/bridge needed.
    arc=d.fixed_parts()["guard"]
    tab=d.box(TAB_WIDTH,32.,6.,0.,0.,-61.)
    arc=arc.fuse(tab).clean()
    support=support_foot(0.,0.).fuse(m.post(0.,0.,-59.,12.,12.)).cut(m.cone(0.,0.))
    # Upper face of the post contacts the arc; clearance cut includes its
    # local shape as well as the tab. The open socket has a 5mm seat depth.
    pocket=d.box(TAB_WIDTH+2*TAB_CLEARANCE,14.,6.,0.,0.,-61.5)
    support=support.cut(pocket).cut(arc).clean()
    return arc,support

def bearing_parts(side):
    """Print bearing/latch plate on its outer axial face, post upright.

    The tongue is stationary, with an open-top socket and nominal lateral
    clearance. Shaft and thrust-face locations are identical to V16E.
    """
    lo,hi=((-37.,-28.) if side<0 else (28.,37.))
    blo,bhi=((-37.,-m.AXIAL_FACE) if side<0 else (m.AXIAL_FACE,37.))
    y=side*32.5
    plate=d.capsule((0.,0.),(0.,-64.),6.,lo,hi).fuse(
        d.box(12.,9.,13.,0.,y,-68.5))
    if side>0:
        p=d.rotated_point(d.FIXED_PIN,-d.TILT)
        plate=plate.fuse(d.capsule((0.,0.),p,5.,lo,hi)).fuse(
            d.cyl(d.PIN_R,4.,p[0],24.,p[1]))
    plate=plate.fuse(d.cyl(6.,bhi-blo,0.,blo,0.)).cut(
        d.cyl(d.BORE_R,bhi-blo+2.,0.,blo-1.,0.)).clean()
    # Tongue bottom at z=-75; socket floor seats at exactly the same datum.
    support=support_foot(0.,side*m.BEARING_Y).fuse(
        m.post(0.,side*m.BEARING_Y,-63.,20.,18.)).cut(
        d.box(12.5,9.5,13.5,0.,y,-68.25)).cut(plate).cut(
        m.cone(0.,side*m.BEARING_Y)).clean()
    return plate,support

def guide_half_wire(x,z,a,sign):
    """Half of the shared nominal circular passage, open at the split plane.

    Sweep the closed C-profile directly; avoid cutting a complicated
    multi-loft tube in half, which left non-watertight tessellations.
    """
    w=cq.Workplane(cq.Plane(origin=(x,0,z),xDir=(0,1,0),
                            normal=(math.cos(a),0,math.sin(a))))
    r=d.BALL_TRACK.radius
    h=d.HALF_WIDTH
    return (w.moveTo(0,-h).lineTo(sign*h,-h).lineTo(sign*h,h)
            .lineTo(0,h).lineTo(0,r).threePointArc((sign*r,0),(0,-r))
            .close().val())

GUIDE_PRINT_STATIONS=8

def guide_parts(side):
    a=math.radians(d.TILT)
    stations=[(s*math.cos(a),s*math.sin(a),a) for s in (54.,65.)]
    stations.extend(m.path(i/GUIDE_PRINT_STATIONS) for i in range(GUIDE_PRINT_STATIONS+1))
    halves=[]
    x=m.GUIDE_FOOT_X*side
    low=None
    for sign in (-1,1):
        shape=cq.Solid.makeLoft([guide_half_wire(*p,sign) for p in stations],
                                 ruled=True).cut(d.cyl(d.GUARD_R,34.,0.,-17.,0.)).clean()
        if side<0:
            shape=d.rot(shape,180.)
        z=shape.intersect(d.box(10.,40.,200.,x,0.,0.)).BoundingBox().zmin
        if low is None:
            low=z
        elif abs(z-low)>.01:
            raise ValueError("Asymmetric guide halves")
        # Tab extends through the full print thickness, no cantilever at
        # its root. Its top is 2.5mm above the local outer lower bound.
        shape=shape.fuse(d.box(10.,16.,9.5,x,sign*8.,low-2.25)).clean()
        halves.append(shape)
    # Widen the stand below the socket, not inside it: the side walls
    # then have continuous material beneath them. Open top throughout.
    seat=low-2.
    start=low-7.2
    ramp0=start-4.
    ramp=cq.Solid.makeLoft([
        cq.Workplane("XY",origin=(x,0,ramp0)).rect(18.,30.).val(),
        cq.Workplane("XY",origin=(x,0,start)).rect(18.,36.5).val()],ruled=True)
    support=(support_foot(x,0.).fuse(m.post(x,0.,ramp0+.15,18.,30.))
             .fuse(ramp).fuse(d.box(18.,36.5,seat-start+.15,x,0.,(seat+start-.15)/2))
             .cut(d.box(10.5,32.5,5.5,x,0.,low-4.25))
             .cut(*halves).cut(m.cone(x,0.)).clean())
    return *halves,support

def proposed_print_parts():
    front,rear=d.rotor_halves(print_relief=True)
    plate,pin=lever_parts()
    arc,support=guard_parts()
    parts={"rotor_front":(front,90,1),"rotor_rear":(rear,-90,1),
           "lever_plate":(plate,90,2),"trigger_pin":(pin,-90,2),
           "pivot_pin":(d.pivot_pin(),-90,2),
           "return_stop":(d.return_stop(),-90,2),
           "joiner":(d.cyl(1.75,32.,0.,-16.,0.),90,4),
           "axle":(m.axle(),90,1),
           "guard_arc":(arc,90,1),"guard_support":(support,0,1)}
    for side,name in ((-1,"front"),(1,"rear")):
        bearing,support=bearing_parts(side)
        parts["bearing_"+name]=(bearing,-90*side,1)
        parts["bearing_support_"+name]=(support,0,1)
    for side,name in ((1,"entry"),(-1,"exit")):
        front,rear,support=guide_parts(side)
        parts[name+"_guide_front"]=(front,90,1)
        parts[name+"_guide_rear"]=(rear,-90,1)
        parts[name+"_guide_support"]=(support,0,1)
    return parts

def checks():
    plate,pin=lever_parts()
    arc,support=guard_parts()
    parts=proposed_print_parts()
    result={name+"_valid":s.isValid() and len(s.Solids())==1
            for name,(s,_,_) in parts.items()}
    lever=plate.fuse(pin)
    result["trigger_socket_wall_at_least_1_6mm"]=TRIGGER_BOSS_R-TRIGGER_SOCKET_R>=1.6
    result["original_lever_material_preserved"]=d.lever().cut(lever).Volume()<.1
    result["trigger_pin_plate_no_volume_overlap"]=pin.intersect(plate).Volume()<.1
    result["guard_original_surface_preserved"]=d.fixed_parts()["guard"].cut(arc).Volume()<.1
    result["guard_tab_outside_rotor_sweep"]=arc.intersect(d.cyl(d.R,32.,0.,-16.,0.)).Volume()<.1
    result["guard_tab_seat_no_overlap"]=arc.intersect(support).Volume()<.1
    # Pin flange must not enter the stationary latch fixture or other
    # rotation hardware. Its fit/retention must be established physically.
    for a in range(0,360,10):
        for name in ("bearing_front","bearing_rear","bearing_support_front","bearing_support_rear","entry_guide_front","entry_guide_rear","entry_guide_support","exit_guide_front","exit_guide_rear","exit_guide_support"):
            result[f"trigger_flange_clear_{a}_{name}"]=(
                parts[name][0].intersect(d.rotor_at(pin,a)).Volume()<.1)
    sweep=d.cyl(d.R,32.,0.,-16.,0.)
    axle=m.axle()
    hardware=d.pivot_pin().fuse(d.return_stop())
    for side,name in ((-1,"front"),(1,"rear")):
        bearing,support=bearing_parts(side)
        result["bearing_socket_clear_"+name]=bearing.intersect(support).Volume()<.1
        result["bearing_shaft_clear_"+name]=bearing.intersect(axle).Volume()<.1
        for shift in (-(m.AXIAL_FACE-16.),0.,m.AXIAL_FACE-16.):
            result[f"bearing_sweep_{name}_{shift}"]=all(
                s.intersect(sweep.translate((0,shift,0))).Volume()<.1
                for s in (bearing,support))
            for a in range(0,360,15):
                h=d.rotor_at(hardware,a).translate((0,shift,0))
                result[f"bearing_hardware_{name}_{shift}_{a}"]=all(
                    s.intersect(h).Volume()<.1 for s in (bearing,support))
    for side,name in ((1,"entry"),(-1,"exit")):
        a,b,stand=guide_parts(side)
        result["guide_halves_no_overlap_"+name]=a.intersect(b).Volume()<.1
        result["guide_seat_no_overlap_"+name]=all(s.intersect(stand).Volume()<.1 for s in (a,b))
        result["guide_outside_sweep_"+name]=all(s.intersect(sweep).Volume()<.1 for s in (a,b,stand))
        # Check the real reduced-station loft, including the added tabs.
        for i in range(33):
            x,z,angle=m.path(i/32)
            for offset in (0.,-.65):
                p=(side*x-offset*math.sin(angle),0.,side*z+offset*math.cos(angle))
                ball=cq.Solid.makeSphere(d.BALL_R,d.vec(*p),angleDegrees1=-90)
                result[f"guide_ball_{name}_{i}_{offset}"]=all(
                    s.intersect(ball).Volume()<.1 for s in (a,b,stand))
    # Conical pin relief is a subtraction only. Check new rotor solids and
    # all lever strokes; the old assembly checks remain a separate gate.
    original=d.rotor_halves()
    relief=tuple(parts[k][0] for k in ("rotor_front","rotor_rear"))
    result["relief_only_removes_material"]=all(
        new.cut(old).Volume()<.1 for old,new in zip(original,relief))
    result["relief_does_not_change_front"]=original[0].cut(relief[0]).Volume()<.1
    rotor=relief[0].fuse(relief[1])
    for a in range(0,21,2):
        result[f"split_lever_rotor_clear_{a}"]=all(
            rotor.intersect(d.rot(s,a,d.PIVOT)).Volume()<.1 for s in (plate,pin))
    for side,name,angle in ((1,"entry",0.),(-1,"exit",180.)):
        stationary=parts[name+"_guide_front"][0].fuse(
            parts[name+"_guide_rear"][0],arc)
        obstacle=stationary.fuse(d.rotor_at(rotor,angle))
        for r in range(42,81,2):
            for offset in (0.,-.70 if side>0 else .70):
                result[f"new_handoff_{name}_{r}_{offset}"]=obstacle.intersect(
                    d.rotor_at(d.ball(float(r),offset),angle)).Volume()<.1
    # Exact material equality in the entire insertion region, not merely
    # equal dimensions. Do not introduce new material into the sockets.
    for name,(x,y) in {
        "guard_support":(0.,0.),
        "bearing_support_front":(0.,-m.BEARING_Y),
        "bearing_support_rear":(0.,m.BEARING_Y),
        "entry_guide_support":(m.GUIDE_FOOT_X,0.),
        "exit_guide_support":(-m.GUIDE_FOOT_X,0.),
    }.items():
        band=d.box(40.,40.,RECEIVER_DEPTH_MM,x,y,
                   -m.AXIS_HEIGHT+RECEIVER_DEPTH_MM/2)
        reference=m.foot(x,y).cut(m.cone(x,y)).intersect(band)
        actual=parts[name][0].intersect(band)
        result["e31_insertion_material_unchanged_"+name]=(
            reference.cut(actual).Volume()<.01 and actual.cut(reference).Volume()<.01)
    # Full stationary-part collision matrix (not just V16E fixture geometry).
    fixed={k:v[0] for k,v in parts.items() if k.startswith(("bearing_","entry_","exit_","guard_"))}
    for i,(n,s) in enumerate(fixed.items()):
        for other,t in list(fixed.items())[i+1:]:
            result[f"fixed_pair_{n}_{other}"]=s.intersect(t).Volume()<.1
    return result
