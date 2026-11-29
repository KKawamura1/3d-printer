"""V16F experimental print decomposition, not a released print plate.

A static pin is separated from the lever and the retaining arc is printed
flat, separately from its foot. Assembly contact is preserved; no new moving
interface. Remaining fixture orientations are intentionally unchanged until
the layer audit shows which interfaces need splitting.
"""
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
    for name,shape in m.fixed_parts().items():
        if name!="guard_mount":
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
        for name in ("stand_front","stand_rear","entry_adapter","exit_adapter"):
            result[f"trigger_flange_clear_{a}_{name}"]=(
                parts[name][0].intersect(d.rotor_at(pin,a)).Volume()<.1)
    return result
