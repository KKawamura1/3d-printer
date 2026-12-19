"""WM02: 20-slot (5 columns x 4 rows) variant of the WM01 marker rack.

Reuses the WM01-V4 slot, window and M6 magnet-lug geometry unchanged;
only the grid width differs. 4 columns x 5 rows exceeds the A1 mini
envelope with the top/bottom lugs, so 5 x 4 is the only 20-slot grid.
"""
from dataclasses import asdict, replace
from pathlib import Path
import argparse, hashlib, json
import cadquery as cq
from parts.whiteboard_marker_rack.design import Rack, build, checks, remove_collapsed_triangles

PART_ID = 'WM02-V1'
BASE_ID = 'WM01-V4'
DEFAULT = replace(Rack(), cols=5, rows=4)


def export(out, p=DEFAULT):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    label = PART_ID if p == DEFAULT else 'WM02-TRIAL'
    shape = build(p, label=label); result = checks(shape, p)
    if not all(result.values()): raise RuntimeError(result)
    stl = out/(label+'.stl'); step = out/(label+'.step')
    cq.exporters.export(shape, str(stl), tolerance=.03, angularTolerance=.15)
    removed = remove_collapsed_triangles(stl)
    cq.exporters.export(shape, str(step))
    from brickcad.verify import mesh_check
    mesh = mesh_check(stl)
    bb = shape.BoundingBox()
    base_src = Path(__file__).parents[1]/'whiteboard_marker_rack'/'design.py'
    report = dict(schema_version=1, kind='whiteboard_marker_rack', passed=all(result.values()) and mesh['passed'],
                  version=label, base_geometry=BASE_ID, slots=p.cols*p.rows, parameters=asdict(p), checks=result, mesh=mesh,
                  physical_fit_validated=False,
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  base_source_sha256=hashlib.sha256(base_src.read_bytes()).hexdigest(),
                  dimensions_mm=[bb.xlen, bb.ylen, bb.zlen], magnet_center_spacing_mm=p.magnet_spacing,
                  magnet_assembly_height_mm=p.magnet_spacing+p.magnet_diameter, collapsed_stl_triangles_removed=removed,
                  solid_volume_mm3=shape.Volume(), solid_pla_mass_g=shape.Volume()*.00124,
                  limitations=['Slot envelope and mounting inherit WM01-V4; the 12-slot WM01-V4 first-use observations do not validate the wider 20-slot rack.',
                               'Same two M6 magnets carry ~1.7x the marker load and a 1.6x wider body; slip/peel under full load unvalidated. Exposed nut/thread uncovered; adult-supervised prototype.'])
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    if not report['passed']: raise RuntimeError(report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    for key, value in asdict(DEFAULT).items():
        parser.add_argument('--'+key.replace('_', '-'), type=type(value), default=value)
    args = vars(parser.parse_args()); out = args.pop('out'); export(out, Rack(**args))
