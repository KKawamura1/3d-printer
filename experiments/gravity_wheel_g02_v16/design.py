"""GW02-V16D: track-first radial wheel and ball-triggered pawl.
Bench geometry only: fixed guide/guard mount and DUPLO ports are not finished.
All coordinates mm. X radial, Y shaft, Z tangential, origin at wheel axis.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path

import cadquery as cq
from brickcad.standards import BALL_TRACK
from brickcad.course_section_profiles import (
    passage_section_wire, interior_radius_mm, end_relief_blend,
    validate_interior_relief,
)
from brickcad.verify import mesh_check

VERSION = "GW02-V16D"
R = 56.
GUARD_R = 57.
GUARD_OUT = 60.
HALF_WIDTH = 16.
BLIND = 14.
RELIEF = 1.
BALL_R = BALL_TRACK.ball_diameter / 2
TILT = 35.
PIVOT = (44., 22.)
TRIGGER = (23.5, 0.)
PAWL = (44., 2.)
COUNTER = (30., 25.)
COUNTER_R = 7.
RETURN_STOP = (30., 16.45)
FIXED_PIN = (43.7, 2. - math.sqrt(5.**2 - .3**2))
# Small locking-side bias protects against premature release.
RELEASE = 20.
TRIGGER_R = 2.5
PAWL_R = 2.5
PIN_R = 2.5
BORE_R = 2.85
AXLE_R = 2.45
JOIN = ((7., 7.), (7., -7.), (-7., 7.), (-7., -7.))
JOIN_HOLE_R = 1.8
CORNER_FLAT = 6.
WINDOW_R = 4.
WINDOW_POINTS = ((34.,0.),(46.,0.))
HUB_RELIEF_POINTS = ((0.,8.7),(0.,-8.7),(8.7,0.),(-8.7,0.))
HUB_RELIEF_R = 2.5

def vec(x, y, z):
    return cq.Vector(x, y, z)

def box(dx, dy, dz, x=0., y=0., z=0.):
    return cq.Workplane("XY").box(dx, dy, dz).val().translate((x,y,z))

def cyl(r, length, x=0., y=0., z=0.):
    return cq.Solid.makeCylinder(r, length, vec(x,y,z), vec(0,1,0))

def rot(shape, a, pivot=(0., 0.)):
    x,z = pivot
    return shape.rotate((x,0,z),(x,1,z),a)

def rotated_point(p, a, pivot=(0.,0.)):
    x,z = p[0]-pivot[0], p[1]-pivot[1]
    c,s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (pivot[0]+x*c+z*s, pivot[1]-x*s+z*c)

def capsule(a,b,r,y0,y1):
    x,z=a
    u,v=b
    length=math.hypot(u-x,v-z)
    if length < 1e-9:
        return cyl(r,y1-y0,x,y0,z)
    nx,nz=-(v-z)*r/length,(u-x)*r/length
    points=[(x+nx,z+nz),(u+nx,v+nz),(u-nx,v-nz),(x-nx,z-nz)]
    body=(cq.Workplane("XZ").polyline(points).close().extrude(y1-y0).val()
          .translate((0,y1,0)))
    return body.fuse(cyl(r,y1-y0,x,y0,z)).fuse(cyl(r,y1-y0,u,y0,v)).clean()

def circle_wire(x, radius):
    # Reuse the real shared production section, with circular roof (blend=0).
    # Both the upper and lower arcs become load-bearing during rotation.
    return passage_section_wire(cq.Workplane("YZ", origin=(x,0,0)),
                                floor=-radius, radius=radius,
                                roof=radius, blend=0.)

def radius_at(x):
    # The curved mouth spans r=54.5..56; keep nominal radius over all of it.
    blend=end_relief_blend(max(0.,53.-x),mode="linear")
    return interior_radius_mm(blend,extra_radius_mm=RELIEF)

def pocket_void():
    validate_interior_relief(HALF_WIDTH,extra_radius_mm=RELIEF)
    xs=(BLIND,20.,47.,48.,49.,50.,51.,52.,53.,58.)
    return cq.Solid.makeLoft([circle_wire(x,radius_at(x)) for x in xs],ruled=True)

def arm_envelope(lightweight=True):
    if not lightweight:
        return box(48.,32.,32.,32.,0,0)
    # 45-degree corner relief, flat outside face for bed adhesion.
    # The inscribed distance at a diagonal is 22/sqrt(2)=15.56mm;
    # the largest bore radius is 13.87mm -> nominal wall >=1.68mm.
    h,f=HALF_WIDTH,CORNER_FLAT
    points=((-h,-f),(-f,-h),(f,-h),(h,-f),
            (h,f),(f,h),(-f,h),(-h,f))
    return cq.Workplane("YZ",origin=(8.,0,0)).polyline(points).close().extrude(48.).val()

def rotor_halves(*, lightweight=True, print_relief=False):
    # Symmetric two-pocket rotor; the outer faces at Y=+-16 remain flat.
    envelope=cyl(R,32.,0,-16.,0)
    arm=arm_envelope(lightweight)
    hub=cyl(13.,32.,0,-16.,0)
    boss=capsule((PIVOT[0],14.),PIVOT,4.,8.,16.)
    stop_boss=cyl(3.2,8.,RETURN_STOP[0],8.,RETURN_STOP[1])
    boss=boss.fuse(stop_boss)
    body=(arm.fuse(rot(arm,180)).fuse(hub)
          .fuse(boss).fuse(rot(boss,180)).intersect(envelope).clean())
    bore=pocket_void()
    body=body.cut(bore).cut(rot(bore,180)).cut(cyl(BORE_R,34.,0,-17.,0))
    # Rear axial slots follow the trigger through the side wall.
    # The pivot hole is outside the ball running volume.
    rear_cuts=[]
    for a in (0.,180.):
        points=[rotated_point(TRIGGER,angle,PIVOT) for angle in range(0,21,2)]
        # Follow the actual swept arc, rather than a single chord.
        slot=capsule(points[0],points[1],TRIGGER_R+.55,6.,17.)
        for u,v in zip(points[1:],points[2:]):
            slot=slot.fuse(capsule(u,v,TRIGGER_R+.55,6.,17.))
        pivot_hole=cyl(2.25,9.,PIVOT[0],8.,PIVOT[1])
        # Rest stop for the gravity-return counterweight (nominal contact).
        stop_hole=cyl(1.65,8.,RETURN_STOP[0],9.,RETURN_STOP[1])
        cuts=[slot,pivot_hole,stop_hole]
        if print_relief:
            # Taper only beyond the original insertion depths. Preserve
            # the cylindrical bearing/press-fit surfaces themselves.
            for (x,z),y,r in ((PIVOT,8.,2.25),(RETURN_STOP,9.,1.65)):
                cuts.append(cq.Solid.makeCone(r,.05,r,vec(x,y,z),vec(0,-1,0)))
        rear_cuts.extend(rot(s,a) for s in cuts)
    for cut in rear_cuts:
        body=body.cut(cut)
    for x,z in JOIN:
        body=body.cut(cyl(JOIN_HOLE_R,34.,x,-17.,z))
    if lightweight:
        # Side inspection windows are parallel to print Z, narrower than
        # the ball, and remote from the trigger and pivot. Leave two 2mm
        # strips of the 12mm-wide flat bed face beside each window.
        window=capsule(*WINDOW_POINTS,WINDOW_R,-17.,17.)
        body=body.cut(window).cut(rot(window,180))
        # Four through holes in the central web; symmetric about the shaft.
        # Preserve bearing bore, joiner holes and the blind end.
        for x,z in HUB_RELIEF_POINTS:
            body=body.cut(cyl(HUB_RELIEF_R,34.,x,-17.,z))
    # The unrefined split is valid. UnifySameDomain (.clean()) can corrupt
    # the rear shell's curved slot faces; preserve the exact raw BRep.
    halves=tuple(body.intersect(box(130.,16.,130.,0,s*8.,0))
                 for s in (-1,1))
    if not all(s.isValid() and len(s.Solids())==1 for s in halves):
        raise ValueError("Invalid raw rotor split")
    return halves

def lever():
    # The flat lever lives entirely outside the rotating track (Y17..20).
    # Only its rounded trigger finger extends into the blind end.
    links=[capsule(PIVOT,p,2.7,17.,20.) for p in (TRIGGER,PAWL,COUNTER)]
    s=links[0].fuse(*links[1:]).fuse(cyl(COUNTER_R,3.,COUNTER[0],17.,COUNTER[1]))
    s=s.fuse(cyl(TRIGGER_R,23.,TRIGGER[0],-3.,TRIGGER[1]))
    s=s.fuse(cyl(PAWL_R,7.,PAWL[0],19.,PAWL[1]))
    return s.cut(cyl(2.45,5.,PIVOT[0],16.,PIVOT[1])).clean()

def pivot_pin():
    return cyl(2.15,13.,PIVOT[0],8.,PIVOT[1]).fuse(
        cyl(3.5,2.,PIVOT[0],21.,PIVOT[1])).clean()

def return_stop():
    return cyl(1.55,11.,RETURN_STOP[0],9.,RETURN_STOP[1]).fuse(cyl(3.,2.,RETURN_STOP[0],20.,RETURN_STOP[1])).clean()

def fixed_latch():
    # Rear fixture, fixed pin shares ONLY the pawl tip's axial plane.
    # Plate support extends down to a bench datum; DUPLO mounting TBD.
    p=rotated_point(FIXED_PIN,-TILT)
    plate=(capsule((0.,0.),p,5.,28.,34.)
           .fuse(capsule((0.,0.),(0.,-64.),9.,28.,34.)))
    plate=plate.cut(cyl(BORE_R,8.,0,27.,0))
    return plate.fuse(cyl(PIN_R,4.,p[0],24.,p[1])).clean()

def guard():
    # Covers the moving mouth only. Outside the R56 rotor swept envelope.
    # Mouth centre rotates from +35deg to -145deg; guard covers theta 20..164.
    angles=[math.radians(TILT-a) for a in range(20,165)]
    xy=[(GUARD_OUT*math.cos(a),GUARD_OUT*math.sin(a)) for a in angles]
    xy += [(GUARD_R*math.cos(a),GUARD_R*math.sin(a)) for a in reversed(angles)]
    return cq.Workplane("XZ").polyline(xy).close().extrude(16.,both=True).val()

def guide():
    # Same circular passage at the mouth; no stand or ordinary rail port yet.
    raw=box(30.,32.,32.,69.,0.,0.)
    passage=cq.Solid.makeLoft([circle_wire(x,BALL_TRACK.radius)
                              for x in (53.,86.)],ruled=True)
    return raw.cut(cyl(GUARD_R,34.,0,-17.,0)).cut(passage).clean()

def fixed_parts():
    entry,exit=rot(guide(),-TILT),rot(guide(),180-TILT)
    # Trim intersecting fixed shells at the handoff; check ball passage separately.
    shroud=guard().cut(entry).cut(exit).clean()
    return {"guard":shroud, "entry_guide":entry,
            "exit_guide":exit, "fixed_latch":fixed_latch()}

def rotor_at(s,a):
    return rot(s,a-TILT)

def ball(x,z=0.,y=0.):
    return cq.Solid.makeSphere(BALL_R,vec(x,y,z),angleDegrees1=-90)

def trigger_ball_center(a):
    x,z=rotated_point(TRIGGER,a,PIVOT)
    return x+math.sqrt((BALL_R+TRIGGER_R)**2-z*z)

def checks():
    halves=rotor_halves()
    assembled=halves[0].fuse(halves[1])
    l=lever()
    fixed=fixed_parts()
    result={}
    for name,s in {"rotor_front":halves[0],"rotor_rear":halves[1],"lever":l,**fixed}.items():
        result["part_valid_"+name] = s.isValid() and len(s.Solids())==1
    result["shared_nominal_mouth"] = abs(radius_at(55.)-BALL_TRACK.radius)<1e-8
    result["ball_clear_inside"] = all(
        assembled.intersect(ball(x)).Volume()<.1
        for x in (BLIND+BALL_R,30.,38.,45.,51.,56.))
    result["ball_clear_other_side"] = assembled.intersect(ball(-30.)).Volume()<.1
    result["halves_do_not_overlap"] = halves[0].intersect(halves[1]).Volume()<.01
    result["ball_fully_inside_before_trigger"] = trigger_ball_center(0.)+BALL_R<R-5.
    result["trigger_travel_before_blind_end"] = trigger_ball_center(RELEASE)>BLIND+BALL_R
    result["trigger_stays_above_blind_wall"] = rotated_point(TRIGGER,RELEASE,PIVOT)[0]-TRIGGER_R>BLIND
    result["released_pawl_radial_clearance"] = math.hypot(*FIXED_PIN)-math.hypot(*rotated_point(PAWL,RELEASE,PIVOT))>PAWL_R+PIN_R+1.2
    tx,tz=rotated_point(TRIGGER,RELEASE,PIVOT)
    result["floor_ball_can_release_before_blind_wall"] = tx+math.sqrt((BALL_R+TRIGGER_R)**2-(tz+1.74)**2)>BLIND+BALL_R+.5
    # Check the actual lever against the rotor throughout its stroke.
    for a in range(0,21,2):
        result[f"lever_rotor_clear_{a}"] = assembled.intersect(rot(l,a,PIVOT)).Volume()<.1
    result["pin_blocks_clockwise"] = fixed["fixed_latch"].intersect(
        rotor_at(l,1.)).Volume()>.1
    result["pin_clear_after_release"] = all(fixed["fixed_latch"].intersect(
        rotor_at(rot(l,RELEASE,PIVOT),a)).Volume()<.1 for a in range(0,36,3))
    # Approximate swept-volume test: full cylinder is a stronger bound than
    # the body alone. Guard polygon chords are ~0.002mm inside nominal radius.
    sweep=cyl(R,32.,0,-16.,0)
    result["fixed_guides_and_guard_outside_sweep"] = all(
        sweep.intersect(fixed[k]).Volume()<.1
        for k in ("entry_guide","exit_guide","guard"))
    # Keep the latch pin axially separate from the pivot/return hardware
    # throughout a revolution, not just at the initial position.
    hardware = pivot_pin().fuse(return_stop())
    result["fixed_pin_axially_clear_of_hardware"] = hardware.BoundingBox().ymax <= 23.01
    result["fixed_fixture_clear_of_hardware_sweep"] = all(
        fixed["fixed_latch"].intersect(rotor_at(hardware,a)).Volume()<.05
        for a in range(0,360,5))
    # A centered sphere crossing the actual rotor-to-guide gap must not hit
    # a shell, lip, or guard at either intended indexed orientation.
    for a,guide_name in ((0.,"entry_guide"),(180.,"exit_guide")):
        obstacles=rotor_at(assembled,a).fuse(fixed[guide_name]).fuse(fixed["guard"])
        for x in range(42,81,2):
            for offset in (0., -.70 if a==0. else .70):
                result[f"handoff_{guide_name}_{x}_{offset}"] = obstacles.intersect(
                    rotor_at(ball(float(x),offset),a)).Volume()<.1
    # Check the sign of the gravity return moment near the entry index.
    com=l.Center()
    result["gravity_return_near_entry"] = all(
        rotated_point((com.x-PIVOT[0],com.z-PIVOT[1]),a-TILT)[0]<0
        for a in (-10.,0.,10.))
    result["guard_does_not_hit_fixed_guides"] = all(
        fixed["guard"].intersect(fixed[k]).Volume()<.1
        for k in ("entry_guide","exit_guide"))
    return result

def ground(s):
    b=s.BoundingBox()
    return s.translate((-(b.xmin+b.xmax)/2,-(b.ymin+b.ymax)/2,-b.zmin))

def flat(s, angle):
    return ground(s.rotate((0,0,0),(1,0,0),angle))

def export(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    front,rear=rotor_halves()
    l=lever()
    fix=fixed_parts()
    raw={"rotor_front":front,"rotor_rear":rear,
         "lever":l,"pivot_pin":pivot_pin(),"return_stop":return_stop(),**fix}
    raw["axle"]=cyl(AXLE_R,78.,0,-39.,0)
    raw["joiner"]=cyl(1.75,32.,0,-16.,0)
    # Lever has protrusions on both sides, and its final support-free
    # orientation has NOT been established. Individual STLs for review only.
    angles={"rotor_front":90,"rotor_rear":-90,"lever":90,
            "pivot_pin":90,"return_stop":90,"fixed_latch":-90,
            "guard":90,"axle":90,"joiner":90}
    printable={k:flat(s,angles.get(k,0)) for k,s in raw.items()}
    reports={}
    for name,shape in printable.items():
        path=out/(name+".stl")
        cq.exporters.export(shape,str(path),tolerance=.06,angularTolerance=.15)
        reports[name]=mesh_check(path)
    assembly=[rotor_at(front,0),rotor_at(rear,0)]
    for a in (0.,180.):
        assembly.extend(rotor_at(s,a) for s in (l,pivot_pin(),return_stop()))
    assembly.extend(fix.values())
    assembly.extend(rotor_at(cyl(1.75,32.,x,-16.,z),0) for x,z in JOIN)
    assembly.append(raw["axle"])
    cq.exporters.export(cq.Compound.makeCompound(assembly),str(out/"assembly.step"))
    ck=checks()
    report={"model_id":VERSION,"checks":ck,"meshes":reports,
            "passed":all(ck.values()) and all(m["passed"] for m in reports.values()),
            "trigger_start_ball_center_mm":trigger_ball_center(0.),
            "trigger_end_ball_center_mm":trigger_ball_center(RELEASE),
            "physical_validated":False,"slicer_validated":False,
            "mounts_complete":False,"one_plate_complete":False,
            "warning":"Bench geometry only. Do not print as a complete toy. "
            "Guard/guide mounts, front bearing, rail ports, support-free lever, "
            "latch force and full swept-motion tests remain unfinished."}
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"checks":ck,"passed":report["passed"]},indent=2),flush=True)
    # Keep failed geometry available for diagnosis in this design experiment.
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",default="build/gw02-v16a")
    export(p.parse_args().out)
