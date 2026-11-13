"""Direct-mounted, fixed-coordinate concept; no universal posts or holders.

The height blocks and frame are conceptual blanks. No fastener/thread datum,
tolerance, travel or final hole pattern is certified by this study.
"""
import json,sys
import numpy as np
import build_assembly as b

b.CAD=b.ROOT/'cad_postless'
b.CAD.mkdir(exist_ok=True)
b.ASSEMBLY_LABEL='397 nm  |  Direct-mount baseplate concept'
b.SHOW_REFERENCE_GRID=False
SUPPORTS=[]

def direct_support(name,post_point,top,phi=0.):
    x,y=map(float,post_point)
    # Flat support faces stay at the same mount datum as the former post.
    # The blanks are deliberately undrilled; underside screw/anti-rotation
    # access must be resolved against the exact mount drawing first.
    width=20.;depth=20.
    key=b.box('DIRECT_BLOCK_'+name,[x-width/2,y-depth/2,0],[width,depth,top],
        'Conceptual machined height block, nominal aluminum. Replaceable or integral with base. No released fixing or anti-rotation interface.')
    b.add(key,name+' / direct height block',color='riser',group=name,
        notes='Supports the existing mount underside without changing the optical reference. Final screws, anti-rotation, shims and adjustment travel TBD.')
    SUPPORTS.append({'reference':name,'center_xy_mm':[x,y],
        'blank_size_xyz_mm':[width,depth,top],
        'mounting_status':'Concept blank; fastening and adjustment not designed'})

b.supports=direct_support
b.build()
b.WARN[:]=[w for w in b.WARN if not w.startswith('Eight support') and not w.startswith('Pedestal clamp')]
b.WARN.extend([
    'POSTLESS VARIANT: generic TR1 posts and PH1/PH082E holders are replaced by custom rectangular height-block blanks. No lower optical axis or changed optical center is implied.',
    'Suggested material is an aluminum tooling plate with replaceable blocks. Material/temper, thickness and flatness are not manufacturing specifications; steel is not assumed.',
    'AOM yaw/tip/tilt, lens axial adjustment, selector transverse adjustment, mirror tip/tilt, waveplate rotation and fiber alignment must remain accessible in the detailed design.',
    'The ELL15 frame is a non-contact clearance concept adjacent to its rear face. Exact mounting-face datum, insulation, spacer and fastener stack remain unresolved.',
    'All custom blocks, AOM adapters and selector mounting parts are conceptual blanks; no machining drawing, finished hole pattern or collision-free manufacturing release is provided.',
    'Future shorter-cat-eye mirror reserve holes are deferred to final CAD as requested; no mirror or lens center has moved.'
])

# A grounded rear frame for the motorized iris. It leaves the full central
# optical region open and stays outside the factory solid's bounding box.
e=next(x for x in b.INST if x['group']=='ELL15')
bb=e['world_bbox_mm'];x=bb[3]+.2;y=b.C['ELL15']['y_mm']
body=b.BRepPrimAPI_MakeBox(b.gp_Pnt(x,y-36,0),4,72,81).Shape()
opening=b.BRepPrimAPI_MakeBox(b.gp_Pnt(x-1,y-23,b.H-23),6,46,46).Shape()
frame=b.generated('ELL15_DIRECT_FRAME',b.BRepAlgoAPI_Cut(body,opening).Shape(),
    'Concept rear support frame. 0.2 mm clearance to factory envelope is deliberate; contact spacers and mounting holes are unresolved.')
b.add(frame,'ELL15 / direct frame concept',color='riser',group='ELL15')
foot=b.box('ELL15_DIRECT_FOOT',[x,y-36,0],[16,72,4],
    'Concept grounded foot for iris frame; no hole pattern released.')
b.add(foot,'ELL15 / frame foot concept',color='riser',group='ELL15')
sel=b.C['SEL-P'];key=b.box('SEL_P_DIRECT_BLOCK',
    [sel['x_mm']-4,sel['y_mm']-8,0],[8,16,b.H-8],
    'Pumping selector is unselected. This is only a support envelope to its provisional underside.')
b.add(key,'SEL-P / direct support concept',color='riser',group='SEL-P')

step=b.CAD/'397nm_DP_fixed_coordinates.step'
if '--skip-step' not in sys.argv or not step.exists():step=b.save_step()
b.write_manifest(step,{})
stats=b.render();b.write_manifest(step,stats)

original=json.loads((b.ROOT/'cad/assembly_manifest.json').read_text())
orig={a['name']:a for a in original['instances']}
unchanged=[]
for item in b.INST:
    if item['name'] in orig:
        assert np.allclose(item['transform_mm'],orig[item['name']]['transform_mm'],atol=1e-12)
        unchanged.append(item['name'])
assert not any(i['part'] in ['TR1','PH1','PH082E'] for i in b.INST)
out={'variant':'direct-mounted conceptual baseplate; no universal posts',
    'optical_axis_mm':b.H,'board_mm':[600,450,12.7],
    'support_count':len(SUPPORTS),'custom_support_blanks':SUPPORTS,
    'unchanged_existing_instance_transforms':unchanged,
    'all_optical_centers_preserved':True,'manufacturing_ready':False,
    'nominal_uniform_plate_mass_only_kg':{'aluminum_at_2700kg_m3':600*450*12.7*2.7e-6,
                                        'steel_at_7850kg_m3':600*450*12.7*7.85e-6},
    'mass_note':'Illustrative density assumptions, unmachined plate only; excludes blocks and all hardware.'}
(b.CAD/'direct_mount_design.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print('Postless concept completed:',len(b.INST),'instances;',len(SUPPORTS),'height blocks; existing optical transforms unchanged.',flush=True)
