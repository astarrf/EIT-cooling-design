"""Read the exported assembly and verify new mechanical and optical routes."""
from pathlib import Path
import json,time,hashlib
import numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.collections import Sequence_TDF_Label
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
from eit_model import ROOT,ROWS,H,W,CT,run

CAD=ROOT/'cad';m=json.loads((CAD/'assembly_manifest.json').read_text());d=m['design']
byname={i['name']:i for i in m['instances']};t0=time.time()
def bbox(s):
    q=Bnd_Box();BRepBndLib.Add_s(s,q);a=q.CornerMin();z=q.CornerMax()
    return np.array([a.X(),a.Y(),a.Z(),z.X(),z.Y(),z.Z()])
def volume(s):
    g=GProp_GProps();BRepGProp.VolumeProperties_s(s,g);return abs(g.Mass())
def common(a,b):
    op=BRepAlgoAPI_Common(a,b);op.Build();assert op.IsDone();return volume(op.Shape())
def cylinder(p,q,r):
    p=np.array(p,float);v=np.array(q,float)-p;length=float(np.linalg.norm(v));u=v/length
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*p),gp_Dir(*u)),r,length).Shape()
def move(s,dx=0,dy=0):
    t=gp_Trsf();t.SetTranslation(gp_Vec(dx,dy,0));return BRepBuilderAPI_Transform(s,t,True).Shape()

print('Reading exported EIT STEP...',flush=True)
doc=TDocStd_Document(TCollection_ExtendedString('BinXCAF'));reader=STEPCAFControl_Reader();reader.SetNameMode(True)
assert reader.ReadFile(str(CAD/'397nm_EIT_low_axis_v1.step'))==IFSelect_RetDone;assert reader.Transfer(doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());roots=Sequence_TDF_Label();st.GetFreeShapes(roots);shapes={}
for k in range(1,roots.Length()+1):
    comps=Sequence_TDF_Label();st.GetComponents_s(roots.Value(k),comps,False)
    for j in range(1,comps.Length()+1):
        label=comps.Value(j);a=TDataStd_Name();assert label.FindAttribute(TDataStd_Name.GetID_s(),a)
        shapes[a.Get().ToExtString()]=st.GetShape_s(label)
assert set(shapes)==set(byname)
bounds={name:bbox(shape) for name,shape in shapes.items()}
max_box_err=max(float(np.max(np.abs(bounds[n]-byname[n]['world_bbox_mm']))) for n in shapes)
assert max_box_err<.02
plate=shapes['Baseplate / EIT direct mounting'];assert BRepCheck_Analyzer(plate).IsValid()
assert abs(volume(plate)-m['plate_volume_mm3'])<.1
assert len([i for i in m['instances'] if i['name'].endswith('/ TEM-200-50-397 envelope')])==3
assert len(m['ports'])==4
assert not any(i['part'] in ['TR1','PH1','PH082E','CP08FP'] for i in m['instances'])

connections=[]
def pair(a,b):
    v=common(shapes[a],shapes[b]);connections.append({'a':a,'b':b,'intersection_mm3':v});assert v<.01,connections[-1]
for c in ROWS:
    ref='AOM-'+c;pair(ref+' / TEM-200-50-397 envelope',ref+' / 6.5 mm carrier')
    pair(ref+' / TEM-200-50-397 envelope',ref+' / SMA reserve')
    for j in [1,2]:pair(ref+' / 6.5 mm carrier',ref+' / carrier washer '+str(j))
port_checks=[]
for k,p in enumerate(m['ports']):
    ref=p['reference'];pn=ref+' / PAF2A-5A';bn=ref+' / edge L bracket';pair(pn,bn)
    t=np.array(byname[pn]['transform_mm']);ap=(t@np.array([0,0,-12.049,1.]))[:3]
    assert np.allclose(ap,p['optical_reference_mm'])
    assert np.allclose(t[:3,:3]@np.array([0,0,1]),[1,0,0])
    checks=[]
    for x,y,z in p['factory_hole_axes_mm']:
        tool=cylinder([x-6.1,y,z],[x+3.9,y,z],.85)
        # All ports reuse the same factory shape and rotation; verify its four
        # bores once, and each distinct custom bracket bore independently.
        for name in ([pn,bn] if k==0 else [bn]):
            v=common(tool,shapes[name]);assert v<.01,(name,v);checks.append({'part':name,'intersection_mm3':v})
        local=np.linalg.inv(t)@np.array([x,y,z,1.])
        assert abs(abs(local[0])-8.3312)<1e-6 and abs(abs(local[1])-14.430062)<1e-6
    port_checks.append({'reference':ref,'axis_mm':ap.tolist(),'connector_outward':True,'factory_axes_and_bracket_pilot_checks':checks})
    print('Port checked:',ref,flush=True)

setup=[]
for c in ROWS:
    for prefix in ['LF-','LC-','SEL-']:
        ref=prefix+c
        for sign in [-1,1]:
            dx=0 if prefix=='SEL-' else 2*sign;dy=2*sign if prefix=='SEL-' else 0
            for it in m['instances']:
                if it['group']!=ref:continue
                v=common(plate,move(shapes[it['name']],dx,dy));assert v<.01,(ref,v)
                setup.append({'name':it['name'],'dx_mm':dx,'dy_mm':dy,'plate_intersection_mm3':v})

beams=[]
GLASS={'MIRROR_DISC_12p7','WAVEPLATE_DISC_12p7','PBS_397_PENDING','LA4327-A'}
def passage(name,p,q,allowed,r=1.):
    tool=cylinder(p,q,r);tb=bbox(tool);checks=[]
    for it in m['instances']:
        nm=it['name'];bb=bounds[nm]
        if it['group'] in allowed and (it['part'] in GLASS or it['part']=='PAF2A-5A' or it['group']=='BUS-DUMP'):continue
        if (np.minimum(tb[3:],bb[3:])-np.maximum(tb[:3],bb[:3])<=0).any():continue
        v=common(tool,shapes[nm]);checks.append({'part':nm,'intersection_mm3':v})
        assert v<.01,('beam obstructed',name,nm,v)
    beams.append({'name':name,'start_mm':p,'end_mm':q,'test_radius_mm':r,'checked_shapes':checks})

passage('Input',[450,415,H],[65,415,H],{'PM INPUT','M-IN'})
bus_allowed={'M-IN','BUS-DUMP'}|{'H-TAP-'+c for c in ROWS}|{'TAP-'+c for c in ROWS}
passage('Distribution bus',[65,415,H],[65,45,H],bus_allowed)
for c,y in ROWS.items():
    g=d['channels'][c];fx=g['focus_x_mm'];oy=g['output_y_mm'];r,_=run(c,d);mk=r['marks']
    passage(c+' feed',[65,y,H],[fx+CT/2,y,H],{'TAP-'+c,'H-IN-'+c,'DP-PBS-'+c,'LF-'+c})
    passage(c+' return to PBS',[fx-CT/2,y,H],[145,y,H],{'LF-'+c,'DP-PBS-'+c})
    passage(c+' output turn',[145,y,H],[145,oy,H],{'DP-PBS-'+c,'M-OUT-'+c})
    passage(c+' output fiber',[145,oy,H],[W,oy,H],{'M-OUT-'+c,'H-OUT-'+c,'Q-OUT-'+c,'PM OUT '+c})
    # Small-radius chief-ray witness includes the real modeled order aperture.
    # Finite Gaussian clipping is checked independently by aperture integration.
    passage(c+' focus to AOM',[fx+CT/2,y,H],[260,y,H],{'LF-'+c},.1)
    a=[260,y,H];qf=[g['QWP_x_mm']-1,y+mk['wave_forward_front']['ray_height_mm'],H]
    # QWP exit height from incoming slope and reduced thickness.
    qb=[g['QWP_x_mm']+1,qf[1]+.020*g['RF_MHz']/200*2/1.56,H]
    cf=[g['cat_x_mm']-CT/2,y+mk['cat_forward_front']['ray_height_mm'],H]
    cb=[g['cat_x_mm']+CT/2,y+mk['selector_forward']['ray_height_mm'],H]
    rr=[g['mirror_x_mm'],y+mk['mirror']['ray_height_mm'],H]
    for k,(p,q) in enumerate(zip([a,qf,qb,cf,cb],[qf,qb,cf,cb,rr])):
        passage(c+' core '+str(k+1),p,q,{'Q-CAT-'+c,'LC-'+c,'RET-'+c},.1)
    print('Optical passages checked:',c,flush=True)

g=json.loads((ROOT/'analysis/gaussian_results.json').read_text());numeric={}
for c in ROWS:
    r,_=run(c,d);err=max(abs(r[key]-g['nominal'][c][key]) for key in
      ['AOM_forward_diameter_um','AOM_return_diameter_um','forward_waist_minus_AOM_mm','selector_first_order_fraction'])
    assert err<1e-9;numeric[c]=err
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report={'passed':True,'STEP_components':len(shapes),'STEP_max_bbox_difference_mm':max_box_err,
 'STEP_plate_valid':True,'AOM_count':3,'same_edge_ports':4,
 'plate_intersection_checks':m['plate_intersection_checks'],'cross_group_candidates':m['cross_group_candidates'],
 'new_connection_checks':connections,'port_checks':port_checks,'proposed_setup_endpoint_checks':setup,
 'beam_passage_checks':beams,'Gaussian_recalculation_errors':numeric,
 'Gaussian_result_sha256':sha(ROOT/'analysis/gaussian_results.json'),
 'STEP_sha256':sha(CAD/'397nm_EIT_low_axis_v1.step'),'elapsed_seconds':time.time()-t0,
 'scope':'Nominal CAD fit, four interfaces, limited setup endpoints, free-space passages and narrow chief-ray traces. Finite-beam aperture loss is a separate paraxial calculation. Full threads/fasteners, actual AOM internals, tolerances, cables, stability and measured optical performance are not certified.'}
(CAD/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:report[k] for k in ['passed','STEP_components','STEP_max_bbox_difference_mm','AOM_count','same_edge_ports','Gaussian_recalculation_errors','elapsed_seconds']},indent=2))
