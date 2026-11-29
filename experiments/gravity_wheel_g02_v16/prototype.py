"""V16E assembly/export entry point; fixture and rotor are separate modules."""
from pathlib import Path
import argparse
import json
import cadquery as cq
from brickcad.verify import mesh_check
from . import design as d, mounts as m

VERSION="GW02-V16E"

def export(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    front,rear=d.rotor_halves()
    raw={"rotor_front":front,"rotor_rear":rear,
         "lever":d.lever(),"pivot_pin":d.pivot_pin(),
         "return_stop":d.return_stop(),
         "joiner":d.cyl(1.75,32.,0.,-16.,0.),
         "axle":m.axle(),**m.fixed_parts()}
    angles={"rotor_front":90,"rotor_rear":-90,"lever":90,
            "pivot_pin":90,"return_stop":90,"joiner":90,"axle":90}
    counts={name:1 for name in raw}
    counts.update(lever=2,pivot_pin=2,return_stop=2,joiner=4)
    meshes={}
    poses={}
    for name,shape in raw.items():
        printed=d.flat(shape,angles.get(name,0))
        bounds=printed.BoundingBox()
        poses[name]={"x_mm":bounds.xlen,"y_mm":bounds.ylen,"z_mm":bounds.zlen,
                     "bed_contact_mm2":sum(face.Area() for face in printed.Faces()
                       if abs(face.BoundingBox().zmin)<.02 and abs(face.BoundingBox().zmax)<.02)}
        path=out/(name+".stl")
        cq.exporters.export(printed,str(path),tolerance=.06,angularTolerance=.15)
        meshes[name]=mesh_check(path)
    assembly=[d.rotor_at(front,0.),d.rotor_at(rear,0.)]
    for a in (0.,180.):
        assembly.extend(d.rotor_at(raw[name],a) for name in ("lever","pivot_pin","return_stop"))
    assembly.extend(d.rotor_at(d.cyl(1.75,32.,x,-16.,z),0.) for x,z in d.JOIN)
    assembly.extend(raw[name] for name in ("stand_front","stand_rear","guard_mount",
                                             "entry_adapter","exit_adapter","axle"))
    assembly=[s.translate((0,0,m.AXIS_HEIGHT)) for s in assembly]
    cq.exporters.export(cq.Compound.makeCompound(assembly),str(out/"assembly.step"))
    checks=d.checks()
    checks.update(m.checks())
    checks.update({"bed_envelope_"+name:all(p[k]<=180. for k in ("x_mm","y_mm","z_mm"))
                   for name,p in poses.items()})
    report={"model_id":VERSION,"checks":checks,"meshes":meshes,
            "passed":all(checks.values()) and all(x["passed"] for x in meshes.values()),
            "print_poses":poses,"required_quantities":counts,
            "axis_height_mm":m.AXIS_HEIGHT,
            "port_x_mm":m.PORT_X,"port_floor_heights_mm":[
                m.AXIS_HEIGHT-side*m.PORT_RISE-d.BALL_TRACK.radius for side in (1,-1)],
            "physical_validated":False,"slicer_validated":False,
            "single_plate_complete":False,"axle_positive_retainer_complete":False,
            "warning":"Bench prototype; vertical fixture print poses and lever need actual "
                      "slicing. No child-safe retention, final indexing, or dynamic transfer proof."}
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"model_id":VERSION,"passed":report["passed"],
                      "failures":[k for k,v in checks.items() if not v]},indent=2),flush=True)
    if not report["passed"]:
        raise ValueError("V16E assembly static/mesh checks failed")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",default="build/gw02-v16e")
    export(p.parse_args().out)
