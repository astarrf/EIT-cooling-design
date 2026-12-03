"""Move the first input HWP and its two machining features on the E1 board."""
from pathlib import Path
import sys
import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.TDF import TDF_Label
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "397nm_low_axis_440_e1_row"
sys.path.insert(0, str(BASE.parent / "397nm_low_axis_440_aligned_wavemeter"))
import build_aligned as source
n, c, v = source.n, source.c, source.v

def translations(plan):
    assert plan["stations"]["H-TAP-E1"]["xy"] == [326, 387]
    return {"H-TAP-E1": np.array([0.0, 8.0])}


def build():
    plan = n.read(BASE/"station_plan.json")
    man = n.read(BASE/"cad_manifest.json")
    original = BASE/man["step_readback"]["file"]
    assert n.checksum(original) == man["step_readback"]["sha256"]
    moved = translations(plan)
    for name,delta in moved.items():
        source.move_point(plan["stations"][name], "xy", delta)
    n.write(HERE/"station_plan.json",plan)
    doc,tree,root,labels = n.open_assembly(original)
    changes = []
    for row in man["instances"]:
        key, group = row["name"], row["group"]
        if group not in moved:
            continue
        lab=labels[key]
        pose=c.pose(*moved[group])
        tr=gp_Trsf(); tr.SetValues(*pose[:3].ravel().tolist())
        previous=n.matrix(tree,lab)
        assert tree.SetLocation(lab,TopLoc_Location(tr),TDF_Label())
        assert np.allclose(n.matrix(tree,lab),pose@previous,atol=1e-9,rtol=0)
        row["transform_mm"]=(pose@np.array(row["transform_mm"])).tolist()
        row["world_bbox_mm"]=n.bounds(tree.GetShape_s(lab))
        changes.append(key)
    shifted = []
    stock=c.g.box([0,8,-12.7],[450,440,12.7])
    args = c.v.List_TopoDS_Shape(); args.Append(stock)
    cutters = c.v.List_TopoDS_Shape()
    for feature in man["baseplate_features"]:
        ref=feature.get("ref",feature.get("reference"))
        group=next((g for g in moved if ref==g or ref.startswith(g+" ")),None)
        if group:
            for key in ("xy_mm","min_xyz_mm","max_xyz_mm","lo_mm","hi_mm"):
                source.move_point(feature,key,moved[group])
            shifted.append(ref)
        cutters.Append(c.v.prior.feature_tool(feature))
    assert sorted(shifted) == ["H-TAP-E1", "H-TAP-E1"]
    assert set(changes) == {"H-TAP-E1 / WPHSM05-400", "H-TAP-E1 / RSP05"}
    cut=BRepAlgoAPI_Cut();cut.SetArguments(args);cut.SetTools(cutters);cut.Build()
    assert cut.IsDone() and c.v.BRepCheck_Analyzer(cut.Shape()).IsValid()
    deck=next(row for row in man["instances"] if row["group"]=="board")
    tree.SetShape(n.definition(tree,labels[deck["name"]]),cut.Shape())
    deck["world_bbox_mm"]=n.bounds(cut.Shape())
    path=HERE/"input_hwp.step"
    TDataStd_Name.Set_s(root,TCollection_ExtendedString(path.stem))
    tree.UpdateAssemblies()
    writer=STEPCAFControl_Writer()
    writer.SetColorMode(True);writer.SetNameMode(True)
    assert writer.Transfer(doc) and writer.Write(str(path))==n.IFSelect_RetDone
    doc2,tree2,root2,labs2=n.open_assembly(path)
    assert set(labels)==set(labs2)
    residual=max(np.max(np.abs(n.matrix(tree2,labs2[k])-n.matrix(tree,labels[k]))) for k in labels)
    box_error=max(np.max(np.abs(np.array(row["world_bbox_mm"])-n.bounds(tree2.GetShape_s(labs2[row["name"]])))) for row in man["instances"])
    assert residual<1e-6 and box_error<.001
    man.update(base_assembly={"path":"../"+BASE.name+"/"+original.name,"sha256":n.checksum(original)},
        station_plan_sha256=n.checksum(HERE/"station_plan.json"),moved_groups_xy_mm={k:d.tolist() for k,d in moved.items()},
        moved_machining=shifted,step_readback={"file":path.name,"sha256":n.checksum(path),"components":len(labels),
        "bytes":path.stat().st_size,"maximum_bbox_difference_mm":float(box_error),"maximum_placement_matrix_residual":float(residual),
        "moved_occurrences":changes,"unchanged_nonplate_occurrences":len(labels)-1-len(changes)})
    n.write(HERE/"cad_manifest.json",man)
    print("Reopened",len(labels),"STEP components;",len(changes),"moved;",len(shifted),"translated machining features.",flush=True)

if __name__=="__main__":
    build()
