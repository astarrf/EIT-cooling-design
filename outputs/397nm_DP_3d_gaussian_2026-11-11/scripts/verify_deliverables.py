from pathlib import Path
import hashlib,json,time,sys
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parents[1]
POSTLESS='--postless' in sys.argv
CAD=ROOT/('cad_postless' if POSTLESS else 'cad')
baseline=WORK/'layouts/397nm_DP_optiverse_v1/397nm_Doppler_Pumping_v1.optiverse.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before=sha(ROOT/'sources/baseline.optiverse.json');after=sha(baseline)
assert before==after
man=json.loads((CAD/'assembly_manifest.json').read_text())
if POSTLESS:
    assert not any(x['part'] in ['TR1','PH1','PH082E'] for x in man['instances'])
    old=json.loads((ROOT/'cad/assembly_manifest.json').read_text())
    old={x['name']:x for x in old['instances']}
    for x in man['instances']:
        if x['name'] in old: assert x['transform_mm']==old[x['name']]['transform_mm']
out=[]
for item in man['instances']:
    b=item['world_bbox_mm']
    if item['group']!='board' and (b[0]<-.001 or b[1]<-.001 or b[3]>600.001 or b[4]>450.001 or b[2]<-.01):out.append(item['name'])
assert not out
factory=[]
for mfile in ['manufacturer_manifest.json','additional_manufacturer_manifest.json']:
    m=json.loads((ROOT/'sources'/mfile).read_text())
    for rec in m['records']:
        for asset in rec.get('downloads',[]):
            if 'sha256' in asset:
                target=ROOT/asset['file'];ok=sha(target)==asset['sha256'];assert ok
                factory.append({'file':asset['file'],'checksum_verified':ok})
p=CAD/'397nm_DP_fixed_coordinates.step';print('Re-reading exported STEP...',flush=True)
start=time.time();reader=STEPControl_Reader();assert reader.ReadFile(str(p))==IFSelect_RetDone
reader.TransferRoots();shape=reader.OneShape();assert not shape.IsNull()
b=Bnd_Box();BRepBndLib.Add_s(shape,b);a=b.CornerMin();z=b.CornerMax();bounds=[a.X(),a.Y(),a.Z(),z.X(),z.Y(),z.Z()]
ex=TopExp_Explorer(shape,TopAbs_SOLID);count=0
while ex.More():count+=1;ex.Next()
assert count>100
assert abs(bounds[0])<.01 and abs(bounds[3]-600)<.01
assert abs(bounds[1])<.01 and abs(bounds[4]-450)<.01
artifacts={}
for p in [*CAD.glob('*.step'),*CAD.glob('*.glb'),*CAD.glob('*.html'),*CAD.glob('*.png'),* (ROOT/'analysis').glob('*.png')]:
    assert p.stat().st_size>1000
    artifacts[str(p.relative_to(ROOT))]={'bytes':p.stat().st_size,'sha256':sha(p)}
out={'passed':True,'baseline_unchanged':before==after,'baseline_sha256':after,
  'instances':len(man['instances']),'definitions':len(man['part_definitions']),
  'factory_step_types_in_assembly':sum(v['kind']=='manufacturer_STEP' for v in man['part_definitions'].values()),
  'raw_vendor_downloads_checksum_verified':len(factory),'factory_source_files':factory,
  'modeled_instances_outside_board':[],
  'interference_AABB_candidates':json.loads((CAD/'interference_candidates.json').read_text())['candidates'],
  'STEP_roundtrip':{'solids':count,'bounds_mm':bounds,'elapsed_seconds':time.time()-start},
  'independent_optical_validation':json.loads((ROOT/'analysis/independent_snell_verification.json').read_text()),
  'artifacts':artifacts,
  'limits':'No final clamping, screws, fiber cable bend, tools or manufacturing-tolerance collision certificate. No empirical optical validation.'}
(ROOT/('verification_postless.json' if POSTLESS else 'verification.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in out.items() if k not in ['factory_source_files','artifacts','independent_optical_validation']},indent=2))
