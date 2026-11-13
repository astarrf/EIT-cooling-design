"""Read exported named STEP and verify actual fit, travel and optical invariants."""
from pathlib import Path
import sys,json,hashlib,time,itertools
import numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.collections import Sequence_TDF_Label as TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.gp import gp_Trsf,gp_Vec,gp_Ax2,gp_Pnt,gp_Dir
from gaussian_model import run

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parents[1];CAD=ROOT/'cad_low_axis_v2'
design=json.loads((CAD/'low_axis_design.json').read_text())
manifest=json.loads((CAD/'assembly_manifest.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def volume(shape):
    g=GProp_GProps();BRepGProp.VolumeProperties_s(shape,g);return abs(g.Mass())
def bbox(shape):
    q=Bnd_Box();BRepBndLib.Add_s(shape,q);a=q.CornerMin();z=q.CornerMax()
    return np.array([a.X(),a.Y(),a.Z(),z.X(),z.Y(),z.Z()])
def common_volume(a,b):
    op=BRepAlgoAPI_Common(a,b);op.Build();assert op.IsDone();return volume(op.Shape())
def shifted(shape,dx=0,dy=0,dz=0):
    t=gp_Trsf();t.SetTranslation(gp_Vec(dx,dy,dz));return BRepBuilderAPI_Transform(shape,t,True).Shape()

print('Reading low-axis named STEP assembly...',flush=True)
t0=time.time();doc=TDocStd_Document(TCollection_ExtendedString('BinXCAF'))
r=STEPCAFControl_Reader();r.SetNameMode(True)
assert r.ReadFile(str(CAD/'397nm_DP_low_axis.step'))==IFSelect_RetDone
assert r.Transfer(doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());roots=TDF_LabelSequence();st.GetFreeShapes(roots)
shapes={}
for k in range(1,roots.Length()+1):
    components=TDF_LabelSequence();st.GetComponents_s(roots.Value(k),components,False)
    for j in range(1,components.Length()+1):
        label=components.Value(j);attr=TDataStd_Name()
        assert label.FindAttribute(TDataStd_Name.GetID_s(),attr)
        name=attr.Get().ToExtString();shapes[name]=st.GetShape_s(label)
assert set(shapes)=={x['name'] for x in manifest['instances']},(len(shapes),len(manifest['instances']))
errors=[]
for item in manifest['instances']:
    err=float(np.max(np.abs(bbox(shapes[item['name']])-item['world_bbox_mm'])))
    errors.append(err)
assert max(errors)<.02, max(errors)
plate=shapes['Baseplate / direct mounting and pockets']
assert BRepCheck_Analyzer(plate).IsValid()
assert abs(volume(plate)-design['plate_volume_mm3'])<.1

# Exact interference checks on the newly designed connections within groups,
# which are deliberately excluded from the broad-phase cross-group screen.
checks=[]
def pair(a,b,label=None):
    vol=common_volume(shapes[a],shapes[b]);checks.append({'a':a,'b':b,'intersection_mm3':vol,'purpose':label or 'non-penetration'})
    assert vol<.01,checks[-1]
iris='ELL15 / factory motorized iris';bridge='ELL15 / transverse-slotted bridge'
pair(iris,bridge)
for j in [1,2]:
    spacer=f'ELL15 / insulating spacer {j}'
    pair(iris,spacer);pair(bridge,spacer)
for c in 'DP':
    pair(f'AOM-{c} / Brimrose envelope',f'AOM-{c} / 3 mm thin carrier')
    for j in [1,2]:pair(f'AOM-{c} / 3 mm thin carrier',f'AOM-{c} / oversized clamp washer {j}')

# Witness cylinders verify that the bridge and spacers leave an unobstructed
# M4 shank route at the two manufacturer PCB mounting holes.
witness=[]
for p in design['ellipse_PCB_upper_holes_world_mm']:
    x,y,z=p;tool=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x-12.1,y,z),gp_Dir(1,0,0)),2.,14.6).Shape()
    for name in [bridge,iris,'ELL15 / insulating spacer 1','ELL15 / insulating spacer 2']:
        vol=common_volume(tool,shapes[name]);witness.append({'target':name,'yz_mm':[y,z],'intersection_mm3':vol})
        assert vol<.01,witness[-1]

# Confirm the proposed mechanical setup endpoints stay clear of the plate.
# This is a geometric setup-space check, not optical performance at endpoints.
travel=[]
for ref,offsets in [('L-D',[(-2,0),(2,0)]),('L-P',[(-2,0),(2,0)]),
                    ('CAT-D',[(-2,0),(2,0)]),('CAT-P',[(-2,0),(2,0)]),
                    ('ELL15',[(0,-3),(0,3)])]:
    members=[i for i in manifest['instances'] if i['group']==ref]
    for dx,dy in offsets:
        for item in members:
            moved=shifted(shapes[item['name']],dx,dy)
            vol=common_volume(plate,moved)
            travel.append({'reference':ref,'name':item['name'],'dx_mm':dx,'dy_mm':dy,'plate_intersection_mm3':vol})
            assert vol<.01,travel[-1]
    print('Setup-space check',ref,'passed',flush=True)

# All actual refracting/reflecting optics retain their orientation and their
# relative placement; z alone changes by -37.1 mm. Selector pose changes are
# recorded separately because they are apertures, not focusing surfaces.
old=json.loads((ROOT/'cad/assembly_manifest.json').read_text());old={i['name']:i for i in old['instances']}
optical_invariants=[]
for item in manifest['instances']:
    if item['name'] in old and item['group']!='ELL15':
        expected=np.array(old[item['name']]['transform_mm']);expected[2,3]-=37.1
        err=float(np.max(np.abs(expected-item['transform_mm'])))
        assert err<1e-9
        optical_invariants.append({'name':item['name'],'max_transform_error':err})
baseline=ROOT.parents[1]/'layouts/397nm_DP_optiverse_v1/397nm_Doppler_Pumping_v1.optiverse.json'
assert sha(baseline)==sha(ROOT/'sources/baseline.optiverse.json')
oldg=json.loads((ROOT/'analysis/gaussian_results.json').read_text())
gchecks={}
for c in 'DP':
    new,_=run(c);keys=['AOM_forward_diameter_um','AOM_return_diameter_um','waist_minus_AOM_mm','output_chief_angle_mrad']
    gchecks[c]={k:abs(new[k]-oldg['nominal'][c][k]) for k in keys}
    assert max(gchecks[c].values())<1e-9

report={'passed':True,'exported_STEP_components':len(shapes),
    'STEP_reimport_max_bbox_difference_mm':max(errors),'STEP_board_valid':True,
    'same_group_connection_checks':checks,'ELL15_fastener_route_checks':witness,
    'proposed_setup_space_checks':travel,'optical_placement_invariants':optical_invariants,
    'original_optiverse_unchanged':True,'gaussian_numerical_differences':gchecks,
    'source_gaussian_json_sha256':sha(ROOT/'analysis/gaussian_results.json'),
    'plate_instance_collision_check_count':len(design['plate_intersection_checks']),
    'plate_instance_collisions':design['plate_collision_candidates'],
    'cross_group_AABB_candidates':json.loads((CAD/'interference_candidates.json').read_text())['candidates'],
    'elapsed_seconds':time.time()-t0,
    'scope':'Nominal solid geometry and limited setup endpoints. Final fasteners, thread fits, cable bend, moving optic ranges, stiffness and thermal effects are not certified.'}
(CAD/'verification_low_axis.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ['same_group_connection_checks','ELL15_fastener_route_checks','proposed_setup_space_checks','optical_placement_invariants']},indent=2))
