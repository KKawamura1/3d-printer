"""WM01: print with the flat board-facing back on the bed (Z=0)."""
from dataclasses import dataclass, asdict
from pathlib import Path
import argparse, json, math, hashlib, struct
import cadquery as cq

PART_ID = 'WM01-V4'

@dataclass(frozen=True)
class Rack:
    # User caliper measurement 2026-12-18 (measurements/2026-12-18-wm01-hardware.json):
    # capped length 130.10, capped maximum 19.42 (cap/tip end), grip 15.66.
    # One cylindrical envelope at the capped maximum is used along the slot.
    marker_length: float = 130.1
    marker_diameter: float = 19.42
    exposed: float = 50.
    clearance: float = 2.0  # diametral
    angle: float = 15.
    cols: int = 3
    rows: int = 4
    wall: float = 2.1
    web: float = 2.6
    back: float = 2.4
    entry: float = .5
    header: float = 7.
    side_window_fraction: float = .78
    vertical_window_fraction: float = .68
    rear_band: float = 5.
    front_band: float = 6.
    # Mikankawa 43 mm rubber-coated M6 male-stud magnet, two pieces.
    magnet_diameter: float = 43.
    magnet_thickness: float = 6.  # public listings of equivalent 43 mm/8.5 kg parts; unmeasured
    stud_diameter: float = 6.
    stud_length: float = 15.  # M6x15 per equivalent listings; unmeasured
    screw_clearance: float = .6  # diametral
    washer_diameter: float = 13.  # envelope over M6 flat (~12) and spring (~12.2) washers
    washer_stack: float = 3.1  # supplied flat (~1.6) + spring (~1.5) washer, standard-size estimate
    nut_height: float = 5.
    tool_radius: float = 8.  # wrench head clearance at nut
    mount_pad: float = 4.5
    mount_tab_width: float = 30.
    mount_offset: float = 13.
    mount_end_margin: float = 15.
    mount_overlap: float = 8.

    def __post_init__(self):
        if any(not math.isfinite(v) or v <= 0 for v in asdict(self).values()):
            raise ValueError('Positive finite parameters required')
        if not isinstance(self.cols,int) or not isinstance(self.rows,int):
            raise ValueError('Integer grid required')
        if not 5 <= self.angle <= 35 or not 25 <= self.exposed < self.marker_length-20:
            raise ValueError('Invalid angle or grip length')
        if self.wall < self.entry+1.5 or self.web < 2*self.entry+1.5 or self.back < 2 or self.header < 6:
            raise ValueError('Insufficient walls')
        if not .2 <= self.side_window_fraction <= .8 or not .2 <= self.vertical_window_fraction <= .75:
            raise ValueError('Invalid window fraction')
        if self.opening*self.vertical_window_fraction >= self.marker_diameter-2 or self.projected*self.side_window_fraction >= self.marker_diameter-1:
            raise ValueError('Window too wide for assumed circular marker envelope')
        if min(self.rear_band,self.front_band)<4 or self.depth-self.rear_band-self.front_band < 2*max(self.projected*self.side_window_fraction/2/(1-math.tan(self.radians)),self.opening*self.vertical_window_fraction/2)+4:
            raise ValueError('Insufficient length for tapered windows')
        if self.mount_pad < 3.5 or self.mount_overlap < 5 or self.mount_end_margin < self.washer_diameter/2+3 or self.mount_tab_width < self.washer_diameter+8:
            raise ValueError('Insufficient mounting lug material')
        if self.stud_length < self.mount_pad+self.washer_stack+self.nut_height+1:
            raise ValueError('Stud too short for pad, washers, nut and thread engagement')
        if self.mount_offset <= self.tool_radius+self.stud_length*math.tan(self.radians)+.5:
            raise ValueError('Increase mount offset for stud/wrench clearance')
        if self.magnet_spacing < self.magnet_diameter+2:
            raise ValueError('Magnet envelopes overlap')
        if max(self.width,self.print_height,self.depth)>180:
            raise ValueError('Exceeds A1 mini nominal envelope')

    @property
    def radians(self): return math.radians(self.angle)
    @property
    def opening(self): return self.marker_diameter+self.clearance
    @property
    def projected(self): return self.opening/math.cos(self.radians)
    @property
    def depth(self):
        return self.back+(self.marker_length-self.exposed)*math.cos(self.radians)+self.marker_diameter/2*math.sin(self.radians)
    @property
    def width(self): return 2*self.wall+self.cols*self.opening+(self.cols-1)*self.web
    @property
    def row_pitch(self): return self.projected+self.web
    @property
    def rear_height(self): return 2*self.wall+self.rows*self.projected+(self.rows-1)*self.web+self.header
    @property
    def height(self): return self.rear_height+self.depth*math.tan(self.radians)
    @property
    def mount_extent(self): return self.mount_offset+self.mount_end_margin
    @property
    def magnet_spacing(self): return self.rear_height+2*self.mount_offset
    @property
    def print_height(self): return self.mount_extent+max(self.height,self.rear_height+self.mount_extent)
    @property
    def screw_hole(self): return self.stud_diameter+self.screw_clearance
    def mount_centers(self):
        return [(0.,-self.mount_offset),(0.,self.rear_height+self.mount_offset)]
    def centers(self):
        for row in range(self.rows):
            for col in range(self.cols):
                yield (-self.width/2+self.wall+self.opening/2+col*(self.opening+self.web), self.wall+self.projected/2+row*self.row_pitch)
    def shift(self,z): return z*math.tan(self.radians)


def rectangle(x,y,z,w,h):
    return cq.Workplane('XY',origin=(x,y,z)).rect(w,h).val()


def window_polygon(p, center, half, slope):
    """Pointed ends reduce print overhang: edge slope <= 1 in print Z."""
    a=p.rear_band; b=p.depth-p.front_band
    ramp=half/(1-abs(slope))
    return [(center+slope*a,a),
            (center+slope*(a+ramp)+half,a+ramp),
            (center+slope*(b-ramp)+half,b-ramp),
            (center+slope*b,b),
            (center+slope*(b-ramp)-half,b-ramp),
            (center+slope*(a+ramp)-half,a+ramp)]


def mount_lugs(p):
    """Flat, reinforced external tabs, bed-facing at Z=0.
    Overlap the original back plate; marker slots will be subtracted later.
    """
    lugs=[]
    length=p.mount_extent+p.mount_overlap
    for _,y in p.mount_centers():
        center=(-p.mount_extent+p.mount_overlap)/2 if y<0 else p.rear_height+(p.mount_extent-p.mount_overlap)/2
        lug=(cq.Workplane('XY').center(0,center).rect(p.mount_tab_width,length)
             .extrude(p.mount_pad).edges('|Z').fillet(3.).val())
        lugs.append(lug)
    return lugs


def build(p=Rack(), *, label=PART_ID):
    # Installed: print Y is up, print Z is outward. A rising centerline
    # toward the opening means gravity pulls the marker toward the board.
    body=cq.Solid.makeLoft([rectangle(0,p.rear_height/2+p.shift(z),z,p.width,p.rear_height) for z in (0,p.depth)],ruled=True)
    body=cq.Workplane(obj=body).edges().fillet(.8).val()
    for lug in mount_lugs(p):
        body=body.fuse(lug).clean()
    for x,y in p.centers():
        wires=[rectangle(x,y+p.shift(z),z,p.opening+2*flare,p.projected+2*flare) for z,flare in ((p.back,0),(p.depth-2,0),(p.depth,p.entry),(p.depth+1,p.entry))]
        body=body.cut(cq.Solid.makeLoft(wires,ruled=True))
    # Front header, clear of the slots and the board-contact face.
    if label:
        cutter=cq.Workplane('XY',origin=(0,p.rear_height+p.shift(p.depth)-p.header/2-p.wall/2,p.depth)).text(label,3.5,-.45,combine=False).val()
        body=body.cut(cutter)
    # Cross-cut long windows through the grid. Preserve the front ring,
    # rear mounting plate, and four continuous corner rails per channel.
    for y in sorted({y for x,y in p.centers()}):
        poly=window_polygon(p,y,p.projected*p.side_window_fraction/2,math.tan(p.radians))
        body=body.cut(cq.Workplane('YZ',origin=(-p.width/2-1,0,0)).polyline(poly).close().extrude(p.width+2).val())
    for x in sorted({x for x,y in p.centers()}):
        poly=window_polygon(p,x,p.opening*p.vertical_window_fraction/2,0)
        body=body.cut(cq.Workplane('XZ',origin=(0,p.height+1,0)).polyline(poly).close().extrude(p.height+2).val())
    # Through holes for the supplied male studs, with the nuts above the
    # tabs (accessible from the outer edges with an open-ended wrench).
    for x,y in p.mount_centers():
        bore=cq.Solid.makeCylinder(p.screw_hole/2,p.mount_pad+2,cq.Vector(x,y,-1))
        body=body.cut(bore)
    return body.clean()


def mounting_checks(shape,p):
    tol=1e-5
    free=[]; seats=[]; pads=[]; disks=[]; access=[]
    for x,y in p.mount_centers():
        stud=cq.Solid.makeCylinder(p.stud_diameter/2,p.stud_length,cq.Vector(x,y,0))
        free.append(shape.intersect(stud).Volume()<tol)
        disk=cq.Solid.makeCylinder(p.magnet_diameter/2,p.magnet_thickness,cq.Vector(x,y,-p.magnet_thickness))
        disks.append(shape.intersect(disk).Volume()<tol)
        # Check the actual washer support on both faces and the continuous
        # material surrounding the hole; use an annular volume, not points.
        r=p.washer_diameter/2
        ring=cq.Solid.makeCylinder(r,p.mount_pad,cq.Vector(x,y,0)).cut(
            cq.Solid.makeCylinder(p.screw_hole/2,p.mount_pad,cq.Vector(x,y,0)))
        pads.append(abs(shape.intersect(ring).Volume()-ring.Volume())<tol)
        seats.append(all(shape.isInside(cq.Vector(x+r*math.cos(a),y+r*math.sin(a),z))
            for a in (0,math.pi/2,math.pi,3*math.pi/2) for z in (.05,p.mount_pad-.05)))
        # Clearance around the stud for washers and a wrench from the side.
        # This does not claim a straight front-to-back socket insertion path.
        tool=cq.Solid.makeCylinder(p.tool_radius,p.stud_length-p.mount_pad,cq.Vector(x,y,p.mount_pad))
        access.append(shape.intersect(tool).Volume()<tol)
    return dict(m6_studs_clear=all(free),magnet_disks_clear=all(disks),
                washer_seats=all(seats),full_annular_pads=all(pads),
                wrench_envelopes_clear=all(access),magnet_spacing=p.magnet_spacing>p.magnet_diameter)


def checks(shape,p):
    tol=1e-5
    bb=shape.BoundingBox()
    a=p.radians
    axis=cq.Vector(0,math.sin(a),math.cos(a))
    clear=[]; stopped=[]; oversize=[]; floors=[]; rails=[]; windows=[]
    for x,y in p.centers():
        r=p.marker_diameter/2
        z=p.back+r*math.sin(a)+.1
        start=cq.Vector(x,y+p.shift(z),z)
        length=(p.depth-z)/math.cos(a)+p.marker_length
        sweep=cq.Solid.makeCylinder(r,length,start,axis)
        clear.append(shape.intersect(sweep).Volume()<tol)
        stopped.append(shape.isInside(cq.Vector(x,y+p.shift(p.back-.2),p.back-.2)))
        big=cq.Solid.makeCylinder(p.opening/2+.5,10,cq.Vector(x,y+p.shift(p.depth-12),p.depth-12),axis)
        oversize.append(shape.intersect(big).Volume()>tol)
        floors.append(shape.isInside(cq.Vector(x,y,.5)))
        mid=(p.rear_band+p.depth-p.front_band)/2
        half=p.opening*p.vertical_window_fraction/2
        for sign in (-1,1):
            rails.append(shape.isInside(cq.Vector(x+sign*(half+p.opening/2)/2,y+p.shift(mid)-p.projected/2-.3,mid)))
        windows.append(not shape.isInside(cq.Vector(x,y+p.shift(mid)-p.projected/2-.3,mid)))
    return dict(valid_brep=shape.isValid(),one_solid=len(shape.Solids())==1,
                fits_a1_mini=max(bb.xlen,bb.ylen,bb.zlen)<=180,
                flat_back=abs(bb.zmin)<tol and all(floors),
                slot_sweep_clear=all(clear),blind_stops=all(stopped),
                oversize_negative=all(oversize),gravity_direction=p.shift(p.depth)>0,
                support_rails=all(rails),open_windows=all(windows),**mounting_checks(shape,p))


def remove_collapsed_triangles(path):
    # OCC fillet pole facets can collapse at float32 STL precision.
    # Remove only zero-area facets with duplicate vertices, then verify mesh.
    raw=path.read_bytes()
    n=struct.unpack_from('<I',raw,80)[0]
    if len(raw)!=84+50*n:
        raise ValueError('Expected binary STL')
    triangles=[]
    for i in range(n):
        tri=raw[84+50*i:134+50*i]
        v=struct.unpack('<12fH',tri)[3:12]
        if len({tuple(v[j:j+3]) for j in (0,3,6)})==3:
            triangles.append(tri)
    path.write_bytes(raw[:80]+struct.pack('<I',len(triangles))+b''.join(triangles))
    return n-len(triangles)


def export(out,p=Rack()):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    # Non-default inputs are an explicitly unversioned sizing trial.
    # Never publish them with the canonical immutable revision's label.
    label=PART_ID if p==Rack() else 'WM01-TRIAL'
    shape=build(p,label=label); result=checks(shape,p)
    if not all(result.values()): raise RuntimeError(result)
    stl=out/(label+'.stl'); step=out/(label+'.step')
    cq.exporters.export(shape,str(stl),tolerance=.03,angularTolerance=.15)
    removed=remove_collapsed_triangles(stl)
    cq.exporters.export(shape,str(step))
    from brickcad.verify import mesh_check
    mesh=mesh_check(stl)
    report=dict(schema_version=1,kind='whiteboard_marker_rack',passed=all(result.values()) and mesh['passed'],
                version=label,parameters=asdict(p),checks=result,mesh=mesh,physical_fit_validated=False,
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                dimensions_mm=[shape.BoundingBox().xlen,shape.BoundingBox().ylen,shape.BoundingBox().zlen],magnet_center_spacing_mm=p.magnet_spacing,magnet_assembly_height_mm=p.magnet_spacing+p.magnet_diameter,collapsed_stl_triangles_removed=removed,
                solid_volume_mm3=shape.Volume(),solid_pla_mass_g=shape.Volume()*.00124,
                limitations=['Marker envelope from one user caliper measurement (single max diameter used along the slot); gravity/friction, grip and slicing unverified.',
                             'M6 hardware from equivalent-product listings and standard washer/nut sizes, unmeasured; exposed thread length, washers, nut, wrench fit, loosening, load and peel strength unvalidated. Adult-only prototype until hardware is secured/covered and physical tests pass.'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not report['passed']: raise RuntimeError(report)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    for key,value in asdict(Rack()).items():
        parser.add_argument('--'+key.replace('_','-'),type=type(value),default=value)
    args=vars(parser.parse_args());out=args.pop('out');export(out,Rack(**args))
