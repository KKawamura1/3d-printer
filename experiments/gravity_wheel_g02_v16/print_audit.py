"""Conservative mesh layer audit for A1 mini PLA, not a slicer.

Run with SciPy installed: python -m experiments.gravity_wheel_g02_v16.print_audit
A layer that extends >1.5 mm from previous material is NOT certified as a
bridge: it is rejected pending a real toolpath or a geometry fix. A new
disconnected island is also rejected. Finite raster/tessellation resolution
means a pass is only a screening result, not proof of no support toolpaths.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import label, distance_transform_edt

def audit(shape, step=.2, pitch=.25):
    verts,faces=shape.tessellate(.065,.15)
    xyz=np.array([p.toTuple() for p in verts])
    tri=xyz[np.array(faces)]
    lo,hi=xyz.min(0),xyz.max(0)
    xs=np.arange(lo[0]-pitch,hi[0]+pitch,pitch)+pitch*.37
    ys=np.arange(lo[1]-pitch,hi[1]+pitch,pitch)+pitch*.61
    tmin,tmax=tri[:,:,2].min(1),tri[:,:,2].max(1)
    prev=None
    worst=0.
    islands,large=[],[]
    for z in np.arange(lo[2]+step*.51,hi[2],step):
        t=tri[(tmin<z)&(tmax>z)]
        by={}
        for a,b in ((0,1),(1,2),(2,0)):
            u,v=t[:,a],t[:,b]
            ok=(u[:,2]<z)!=(v[:,2]<z)
            u,v=u[ok],v[ok]
            p=u[:,:2]+((z-u[:,2])/(v[:,2]-u[:,2]))[:,None]*(v[:,:2]-u[:,:2])
            for i,k in zip(np.flatnonzero(ok),p):
                by.setdefault(i,[]).append(k)
        seg=np.array([p for p in by.values() if len(p)==2])
        cur=np.zeros((len(ys),len(xs)),bool)
        if len(seg):
            for j,y in enumerate(ys):
                a,b=seg[:,0],seg[:,1]
                ok=(a[:,1]>y)!=(b[:,1]>y)
                a,b=a[ok],b[ok]
                cross=a[:,0]+(y-a[:,1])*(b[:,0]-a[:,0])/(b[:,1]-a[:,1])
                cross.sort()
                cur[j]=np.searchsorted(cross,xs,side="right")%2==1
        if prev is not None and cur.any():
            dist=distance_transform_edt(~prev,sampling=pitch) if prev.any() else np.full(cur.shape,np.inf)
            md=float(dist[cur].max())
            worst=max(worst,md)
            if md>1.5:
                large.append([round(float(z-lo[2]),2),round(md,2) if np.isfinite(md) else None])
            lab,n=label(cur,structure=np.ones((3,3)))
            for k in range(1,n+1):
                comp=lab==k
                if comp.sum()*pitch*pitch>=.5 and not (comp & (dist<=step+pitch*.51)).any():
                    islands.append([round(float(z-lo[2]),2),round(float(comp.sum()*pitch*pitch),2)])
        prev=cur
    return dict(passed=not large and not islands,
                worst_distance_mm=round(worst,2) if np.isfinite(worst) else None,
                islands=islands,large_overhangs=large)

def main():
    from . import print_split as p, design as d
    parser=argparse.ArgumentParser()
    parser.add_argument("--part",action="append",default=[])
    parser.add_argument("--out",default="build/gw02-v16f-audit")
    args=parser.parse_args()
    from brickcad.verify import mesh_check
    import cadquery as cq
    out=Path(args.out)
    out.mkdir(parents=True,exist_ok=True)
    results={}
    for name,(shape,angle,count) in p.proposed_print_parts().items():
        if args.part and name not in args.part:
            continue
        printed=d.flat(shape,angle)
        path=out/(name+".stl")
        cq.exporters.export(printed,str(path),tolerance=.065,angularTolerance=.15)
        result=audit(printed)
        mesh=mesh_check(path)
        bb=printed.BoundingBox()
        result.update(mesh_passed=bool(mesh["passed"]),quantity=count,
                      bounds_mm=[bb.xlen,bb.ylen,bb.zlen])
        result["passed"]=result["passed"] and result["mesh_passed"] and max(result["bounds_mm"])<=180.
        results[name]=result
        # Persist after every part, including failures.
        (out/"audit.json").write_text(json.dumps(results,indent=2)+"\n")
        print(name,json.dumps(result),flush=True)
    if not results or not all(r["passed"] for r in results.values()):
        raise SystemExit(1)

if __name__=="__main__":
    main()
