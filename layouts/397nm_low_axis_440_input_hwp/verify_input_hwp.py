"""Repeat the full board checks and test the new and abandoned machining in the saved solid."""
import sys

import numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT
from OCP.gp import gp_Pnt

import build_input_hwp as build

sys.path.insert(0, str(build.BASE))
import verify_row as previous


def verify():
    here, base, n, c = build.HERE, build.BASE, build.n, build.c
    previous.H, previous.B = here, base
    previous.run()
    output = n.read(here / "verification.json")
    manifest = n.read(here / "cad_manifest.json")
    old = n.read(base / "cad_manifest.json")
    assert output["step_sha256"] == manifest["step_readback"]["sha256"]
    parts = c.v.read_named(here / manifest["step_readback"]["file"])
    group = "H-TAP-E1"
    old_by_name = {row["name"]:row for row in old["instances"]}
    for row in manifest["instances"]:
        expected = np.asarray(old_by_name[row["name"]]["transform_mm"])
        if row["group"] == group:
            expected = c.pose(0,8) @ expected
        assert np.allclose(row["transform_mm"], expected, rtol=0, atol=1e-9)
    board = parts[next(row["name"] for row in manifest["instances"] if row["group"]=="board")]
    probe = BRepClass3d_SolidClassifier(board)
    features = {f["type"]:f for f in manifest["baseplate_features"] if f.get("ref")==group}
    old_features = {f["type"]:f for f in old["baseplate_features"] if f.get("ref")==group}
    new_hole = features["vertical hole"]["xy_mm"]
    old_hole = old_features["vertical hole"]["xy_mm"]
    for x,y,state in [(*new_hole,TopAbs_OUT),(*old_hole,TopAbs_IN)]:
        for z in (-2.,-5.,-9.,-12.):
            probe.Perform(gp_Pnt(x,y,z),1e-7)
            assert probe.State()==state
    for x in (316.,321.,331.,336.):
        for y,state in ((old_features["pocket"]["lo_mm"][1]+.5,TopAbs_IN),
                        (features["pocket"]["hi_mm"][1]-.5,TopAbs_OUT)):
            probe.Perform(gp_Pnt(x,y,-.55),1e-7)
            assert probe.State()==state
    entries = manifest["instances"]
    moved = [row for row in entries if row["group"]==group]
    outsiders = {row["name"]:parts[row["name"]] for row in entries if row["group"] not in (group,"board","EIT-DUMP")}
    boxes = {k:np.asarray(c.g.exact_box(s)) for k,s in outsiders.items()}
    gaps = [(previous.v.closest(parts[row["name"]], outsiders, boxes),row["name"]) for row in moved]
    closest, who = min(gaps,key=lambda item:item[0]["gap_mm"])
    output["closest_moved_pair"] = {"components":[who,closest["component"]],"gap_mm":closest["gap_mm"]}
    output["input_HWP_machining"] = {"old_hole_center_mm":old_hole, "new_hole_center_mm":new_hole,
                                      "clearance_diameter_mm":2*features["vertical hole"]["r_mm"],
                                      "old_hole_and_old_only_pocket_strip_solid":True,
                                      "old_and_new_hole_probes":8, "old_and_new_pocket_probes":8,
                                      "translated_station":group, "translation_mm":[0,8,0]}
    n.write(here/"verification.json",output)
    print("Checked both hole axes, pocket edges and all component poses.",flush=True)


if __name__=="__main__":
    verify()
