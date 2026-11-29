"""V16F experimental print decomposition, not a released print plate.

A static pin is separated from the lever and the retaining arc is printed
flat, separately from its foot. Assembly contact is preserved; no new moving
interface. Remaining fixture orientations are intentionally unchanged until
the layer audit shows which interfaces need splitting.
"""
import math
from . import design as d, mounts as m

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

def guard_parts():
    # A tab spanning the full print-face thickness is present on every
    # layer when the arc is printed flat. The pocket is open at the top of
    # the vertical support; no roof/bridge needed.
    arc=d.fixed_parts()["guard"]
    tab=d.box(TAB_WIDTH,32.,6.,0.,0.,-61.)
    arc=arc.fuse(tab).clean()
    support=m.foot(0.,0.).fuse(m.post(0.,0.,-59.,12.,12.)).cut(m.cone(0.,0.))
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
    support=m.foot(0.,side*m.BEARING_Y).fuse(
        m.post(0.,side*m.BEARING_Y,-63.,20.,18.)).cut(
        d.box(12.5,9.5,13.5,0.,y,-68.25)).cut(plate).cut(
        m.cone(0.,side*m.BEARING_Y)).clean()
    return plate,support

def proposed_print_parts():
    front,rear=d.rotor_halves()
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
    for name,shape in m.fixed_parts().items():
        if name in ("entry_adapter","exit_adapter"):
            parts[name]=(shape,0,1)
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
        for name in ("bearing_front","bearing_rear","bearing_support_front","bearing_support_rear","entry_adapter","exit_adapter"):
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
    return result
