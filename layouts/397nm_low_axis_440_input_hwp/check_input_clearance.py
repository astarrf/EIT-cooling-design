"""Read exact H-TAP-E1 distances and deck geometry in both released STEP files."""
import json
import sys
from pathlib import Path

import numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT
from OCP.gp import gp_Pnt

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "397nm_low_axis_440_e1_row"
sys.path.insert(0, str(OLD))
import build_row as cad

HWP = "H-TAP-E1"
PBS = "SHARED-E1"
FOLD = "M-IN"
WAVE = HWP + " / WPHSM05-400"
GUIDE = PBS + " / sliding carrier"
TRAVEL = 2.


def nearest(left, right, boxes):
    candidates = sorted((cad.v.box_gap(boxes[i],boxes[j]),i,j) for i in left for j in right)
    best = None
    for lower,i,j in candidates:
        if best is not None and lower > best["distance_mm"]+1e-5:
            break
        distance = float(cad.c.t.dd(left[i],right[j]))
        if best is None or distance < best["distance_mm"]:
            best = {"distance_mm":distance,"components":[i,j]}
    return best


def check(folder):
    pack = cad.n.read(folder/"cad_manifest.json")
    plan = cad.n.read(folder/"station_plan.json")
    path = folder/pack["step_readback"]["file"]
    digest = cad.n.checksum(path)
    assert digest==pack["step_readback"]["sha256"]
    shapes = cad.c.v.read_named(path)
    groups = {row["name"]:row["group"] for row in pack["instances"]}
    boxes = {k:np.array(row["world_bbox_mm"]) for row in pack["instances"] for k in (row["name"],)}
    slab = next(shape for k,shape in shapes.items() if groups[k]=="board")
    def group(id):
        return {k:v for k,v in shapes.items() if groups[k]==id}
    hwp,pbs,fold = group(HWP),group(PBS),group(FOLD)
    wave = boxes[WAVE]
    x,y = plan["stations"][HWP]["xy"]
    optical_z = plan["deck"]["axis_above_deck_mm"]
    radius = 8.8902
    guard = cad.c.g.cyl([x,wave[1]-.0001,optical_z],radius,wave[4]-wave[1]+.0002,[0.,1.,0.])
    residual = cad.c.g.volume(cad.c.g.cut(shapes[WAVE],guard))
    assert residual<.0001
    guards = {k:s for k,s in hwp.items() if k!=WAVE}
    guardname = HWP + " / rotating cell envelope"
    guards[guardname] = guard
    boxes[guardname] = np.array(cad.c.g.exact_box(guard))
    # The PBS cube, BSH05, underside screw and carrier move together. The
    # four clamp washers/screws are anchored to the plate.
    moving = [k for k in pbs if not any(n in k for n in ("clamp washer","lock screw"))]
    worst_bounds = dict(boxes)
    for k in moving:
        worst_bounds[k] = boxes[k]+np.array([-TRAVEL,-TRAVEL,0.,TRAVEL,TRAVEL,0.])
    swept_lower = min(cad.v.box_gap(worst_bounds[a],worst_bounds[b]) for a in guards for b in pbs)
    near_all = {k:s for k,s in shapes.items() if groups[k] not in (HWP,"board","EIT-DUMP")}
    pocket = next(f for f in pack["baseplate_features"] if f.get("ref")==HWP and f.get("type")=="pocket")
    hole = next(f for f in pack["baseplate_features"] if f.get("ref")==HWP and f.get("type")=="vertical hole")
    pbs_pocket = next(f for f in pack["baseplate_features"] if f.get("reference")==PBS and f.get("feature")=="sliding pocket")
    pbs_north = pbs_pocket["max_xyz_mm"][1]
    ygap = pocket["lo_mm"][1] - pbs_north
    assert ygap>0
    classifier = BRepClass3d_SolidClassifier(slab)
    for xx in np.linspace(x-10,x+10,5):
        for yy in np.linspace(pbs_north+ygap*.1,pbs_north+ygap*.9,5):
            for zz in [-1.,-.2]:
                classifier.Perform(gp_Pnt(float(xx),float(yy),zz),1e-7)
                assert classifier.State()==TopAbs_IN
    for xx,yy,zz in [(x,(pocket['lo_mm'][1]+pocket['hi_mm'][1])/2,-.4),(*hole["xy_mm"],-7)]:
        classifier.Perform(gp_Pnt(xx,yy,zz),1e-7)
        assert classifier.State()==TopAbs_OUT
    xy_gaps = {}
    for ch in ("E1","E2","E3"):
        a,b = group("H-TAP-"+ch), group("SHARED-"+ch)
        xy_gaps[ch]=float(min(boxes[k][1] for k in a)-max(boxes[k][4] for k in b))
    screen = []
    for dy in (0,4,6,8,10,12,15):
        screen.append(dict(shift_toward_input_mm=dy,nominal_Y_gap_to_PBS_mm=float(wave[1]+dy-boxes[GUIDE][4]),
             minimum_Y_gap_at_2mm_PBS_travel_mm=float(wave[1]+dy-boxes[GUIDE][4]-TRAVEL),
             minimum_Y_gap_to_input_fold_mm=float(min(boxes[k][1] for k in fold)-max(boxes[k][4] for k in hwp)-dy)))
    summary = dict(step_file=path.name,step_sha256=digest,optical_label_xy_mm=[x,y],
        downstream_Y_gap_between_tap_HWP_and_PBS_assembly_mm=xy_gaps,
        HWP_to_PBS_assembly=nearest(hwp,pbs,boxes), HWP_to_input_fold_assembly=nearest(hwp,fold,boxes),
        rotating_HWP_group_to_PBS_assembly=nearest(guards,pbs,boxes),
        rotating_HWP_group_to_input_fold_assembly=nearest(guards,fold,boxes),
        HWP_group_to_nearest_other_assembly=nearest(hwp,near_all,boxes),
        rotating_HWP_and_PBS_full_setup_3D_clearance_lower_bound_mm=float(swept_lower),
        minimum_Y_gap_at_full_2mm_PBS_travel_mm=float(wave[1]-boxes[GUIDE][4]-TRAVEL),
        available_pocket_space_north_of_nominal_carrier_mm=float(pbs_north-boxes[GUIDE][4]),
        waveplate_to_PBS_cube=nearest({WAVE:shapes[WAVE]}, {k:s for k,s in pbs.items() if "nominal cube" in k},boxes),
        seat_edge_to_PBS_pocket_web_mm=ygap, web_sample_points=50,
        seat_Y_interval_mm=[pocket["lo_mm"][1],pocket["hi_mm"][1]],mount_hole_xy_mm=hole["xy_mm"],
        residual_plate_volume_outside_360degree_rotation_guard_mm3=residual)
    if folder==OLD:
        summary["projected_spacing_sweep"]=screen
    return summary


if __name__=="__main__":
    before,after = check(OLD),check(HERE)
    assert np.allclose(np.array(after['optical_label_xy_mm'])-before['optical_label_xy_mm'],[0.,8.])
    assert after['minimum_Y_gap_at_full_2mm_PBS_travel_mm']>3.8
    assert after['rotating_HWP_group_to_input_fold_assembly']['distance_mm']>10.
    report={"scope":"H-TAP-E1 between M-IN and SHARED-E1; all distances in mm. Negative Y clearance means overlap only in plan view.",
      "PBS_motion":"The existing PBS carrier has a nominal +/-2 mm design setup travel in X and Y. An expanded bounding box encloses the moving members over the entire continuous travel. The unexpanded lock screws and washers are fixed.",
      "HWP_motion":"A cylinder encloses the complete mounted WPHSM05-400 cell at every rotation around the Y beam axis. The stationary RSP05 is included at its actual position. The separate distances marked HWP_to... use the nominal physical solids.",
      "before":before,"after":after}
    (HERE/"input_hwp_clearance.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    for phase, row in [("before",before),("after",after)]:
        print(phase,row["HWP_to_PBS_assembly"],row["HWP_to_input_fold_assembly"],
              row["rotating_HWP_and_PBS_full_setup_3D_clearance_lower_bound_mm"],flush=True)
