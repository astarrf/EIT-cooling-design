"""Independent low-axis EIT STEP assembly using manufacturer parts.

All custom geometry is nominal integration geometry, not machining release.
"""
from pathlib import Path
import json,math,sys,hashlib
import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Fuse,BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
import cad_common as b
from eit_model import choose_design,ROWS,H,W,DEPTH,LENS,run

ROOT=b.ROOT;CAD=ROOT/'cad';CAD.mkdir(exist_ok=True)
b.CAD=CAD;b.STEP_STEM='397nm_EIT_low_axis_v1'
D=choose_design();SUPPORTS=[];FEATURES=[];CUTTERS=[];PORTS=[];OPTICS={}

def box(lo,size):return b.BRepPrimAPI_MakeBox(b.gp_Pnt(*map(float,lo)),*map(float,size)).Shape()
def cylinder(p,direction,r,length):return b.BRepPrimAPI_MakeCylinder(b.gp_Ax2(b.gp_Pnt(*map(float,p)),b.gp_Dir(*direction)),r,length).Shape()
def cut(s,t):
    op=BRepAlgoAPI_Cut(s,t);op.Build();assert op.IsDone();return op.Shape()
def fuse(s,t):
    op=BRepAlgoAPI_Fuse(s,t);op.Build();assert op.IsDone();return op.Shape()
def volume(s):
    g=GProp_GProps();BRepGProp.VolumeProperties_s(s,g);return abs(g.Mass())
def worldshape(it):return b.BRepBuilderAPI_Transform(b.PARTS[it['part']]['shape'],b.trsf(it['transform_mm']),True).Shape()
def custom(key,shape,name,group,note,color='riser'):
    b.generated(key,shape,note);b.add(key,name,color=color,group=group,notes=note)
def record(ref,x,y,kind,**kwargs):OPTICS[ref]={'reference':ref,'kind':kind,'xyz_mm':[float(x),float(y),H],**kwargs}
def pocket(ref,lo,hi,note):
    CUTTERS.append(box(lo,np.array(hi)-lo));FEATURES.append({'ref':ref,'type':'pocket','lo_mm':list(lo),'hi_mm':list(hi),'note':note})
def hole(ref,x,y,z0,z1,r,note):
    CUTTERS.append(cylinder([x,y,z0],[0,0,1],r,z1-z0));FEATURES.append({'ref':ref,'type':'vertical hole','xy_mm':[float(x),float(y)],'z_mm':[z0,z1],'r_mm':r,'note':note})
def support(ref,point,seat,travel=0):SUPPORTS.append({'reference':ref,'xy_mm':list(map(float,point)),'seat_z_mm':seat,'proposed_axial_travel_mm':travel})

mirror_disc=b.cyl('MIRROR_DISC_12p7',6.35,3.,'Provisional 12.7 x 3 mm mirror substrate; actual 397 nm coating/thickness not selected')
wave_disc=b.cyl('WAVEPLATE_DISC_12p7',6.35,2.,'Provisional 397 nm waveplate substrate; 2 mm modeling assumption')
cube=b.box('PBS_397_PENDING',[-6.35]*3,[12.7]*3,'Generic cube for an unselected 397 nm PBS; PBS101 excluded because its rated band starts at 420 nm')

def mirror(ref,x,y,normal):
    p=np.array([x,y,H]);r=b.optical_frame(normal);m=b.transform(r,[.254,.254,-9.7215],p)
    b.add(b.load('POLARIS-K05S1'),ref+' / POLARIS-K05S1',m,'mount',ref,
      'Inferred front optical face; final substrate seating needs actual mirror thickness.')
    post=m@np.array([.254,-12.446,3.503,1]);support(ref,post[:2],0.)
    b.add(mirror_disc,ref+' / optic pending',b.transform(r,[0,0,-1.5],p),'assumed',ref,opacity=.8)
    record(ref,x,y,'mirror',normal=list(map(float,normal)))

def wave(ref,x,y,direction,role):
    p=np.array([x,y,H]);r=b.optical_frame(direction);m=b.transform(r,[0,0,-1.032],p)
    b.add(b.load('RSP05'),ref+' / RSP05',m,'mount',ref)
    post=m@np.array([0,-13.9753,-.635,1]);support(ref,post[:2],H-13.9753)
    b.add(wave_disc,ref+' / 397 nm optic pending',b.transform(r,[0,0,0],p),'assumed',ref,opacity=.65)
    record(ref,x,y,'waveplate',role=role)

def pbs(ref,x,y,role):
    p=np.array([x,y,H]);r=b.optical_frame([1,0,0]);m=b.transform(r,[-3.6648,27.4046,-13.2986],p)
    b.add(b.load('BSH05'),ref+' / BSH05',m,'mount',ref)
    post=m@np.array([-3.6648,14.7046,-11.0616,1]);support(ref,post[:2],0.)
    mt=np.eye(4);mt[:3,3]=p;b.add(cube,ref+' / 397 nm cube pending',mt,'assumed',ref,opacity=.5)
    record(ref,x,y,'PBS',role=role)

def lens(ref,x,y,convex_first):
    p=np.array([x,y,H]);r=b.optical_frame([1,0,0])
    b.add(b.load('LMR05'),ref+' / LMR05',b.transform(r,[0,0,-3.81],p),'mount',ref,
      'Center-thickness midpoint is the optical position; axial adjustment in baseplate slot.')
    support(ref,p[:2],H-16.002,2.)
    key=b.load('LA4327-A');bb=b.PARTS[key]['bounds'];center=(bb[:3]+bb[3:])/2
    glass_r=b.optical_frame([-1,0,0] if convex_first else [1,0,0])
    b.add(key,ref+' / LA4327-A',b.transform(glass_r,center,p),'optic',ref,
      'Factory glass solid. Convex face points upstream.' if convex_first else 'Factory glass solid. Plane face points toward AOM; convex face toward retro mirror.',.65)
    record(ref,x,y,'lens',convex_first=convex_first,part='LA4327-A')

def slot(shape,x,y,span,r,z0,z1):
    shape=cut(shape,box([x-r,y-span/2,z0],[2*r,span,z1-z0]))
    for yy in [y-span/2,y+span/2]:shape=cut(shape,cylinder([x,yy,z0],[0,0,1],r,z1-z0))
    return shape

def aom(ref,x,y):
    # The broad 30.6 mm face contains the window. Beam crosses the narrow
    # housing thickness, interpreted as 6.2 mm from the supplied perspective.
    # Window offset is referenced 15 mm from the right edge of the 42.8 base.
    zbase=H-6.2;foot=box([x-6.5,y-27.8,zbase],[13,42.8,3.2])
    body=box([x-3.1,y-21.7,zbase+3.2],[6.2,30.6,19.2])
    shell=fuse(foot,body);shell=cut(shell,cylinder([x-7,y,H],[1,0,0],1.5,14))
    for yy in [y-24.6,y+11.8]:
        shell=cut(shell,box([x-1.5,yy-1.6,zbase-.1],[3.,3.2,3.4]))
        for xx in [x-1.5,x+1.5]:shell=cut(shell,cylinder([xx,yy,zbase-.1],[0,0,1],1.6,3.4))
    custom(ref+'_TEM200',shell,ref+' / TEM-200-50-397 envelope',ref,
      'Reconstructed from supplied 397 nm drawing. Base 42.8x13x3.2; body 30.6 wide, 6.2 deep, total height22.4 assumed. Reference window height6.2 and offset15 are provisional; true crystal and acoustic datum unknown.','aom')
    sma=cylinder([x,y+2,zbase+22.4],[0,0,1],3.2,7.)
    custom(ref+'_SMA',sma,ref+' / SMA reserve',ref,
      'Illustrative upward SMA connector envelope; mating plug and cable bend not modeled.','aom')
    carrier=box([x-30,y-38,0],[60,64,zbase])
    for yy in [y-24.6,y+11.8]:carrier=cut(carrier,cylinder([x,yy,-.1],[0,0,1],1.25,zbase+.2))
    for k,xx in enumerate([x-22,x+22]):
        carrier=slot(carrier,xx,y-6.4,6.,3.5,-.1,zbase+.1)
        hole(ref,xx,y-6.4,-10,.1,1.25,'M3 blind pilot under coarse alignment slot; screw and thermal interface pending')
        washer=cylinder([xx,y-6.4,zbase],[0,0,1],6.,1.)
        washer=cut(washer,cylinder([xx,y-6.4,zbase-.1],[0,0,1],1.7,1.2))
        custom(ref+'_WASHER_'+str(k),washer,ref+' / carrier washer '+str(k+1),ref,
          'Oversized clamp washer over coarse in-plane slot; fastening details provisional.','#9da3a9')
    custom(ref+'_CARRIER',carrier,ref+' / 6.5 mm carrier',ref,
      'A 6.5 mm carrier raises the drawing reference axis6.2 to12.7 mm. Slots permit coarse alignment; final Bragg-angle mechanism and heat contact require vendor confirmation.')
    record(ref,x,y,'AOM',model='TEM-200-50-397',reference_axis_above_foot_mm=6.2,carrier_thickness_mm=zbase)

def selector(ref,x,y,dy,radius):
    center_y=y+dy
    upright=box([x-1.5,center_y-8,0],[3,16,24])
    upright=cut(upright,cylinder([x-2,center_y,H],[1,0,0],radius,4))
    foot=box([x-13,center_y-10,0],[16,20,3]);foot=slot(foot,x-8,center_y,4.,2.2,-.1,3.1)
    part=fuse(upright,foot)
    custom(ref+'_APERTURE',part,ref+' / adjustable order aperture',ref,
      'Custom nominal 1.2 mm aperture centered on the calculated +1 ray. Foot slot proposes +/-2 mm transverse alignment. Edge absorption/coating, tolerance and an actual mechanism remain unselected.','assumed')
    hole(ref,x-8,center_y,-10,.1,1.65,'M4 blind pilot beneath transverse selector slot; manual setup, not a motorized stage')
    record(ref,x,center_y,'order_selector',aperture_radius_mm=radius,zero_order_y_mm=y,proposed_transverse_setup_mm=[-2,2])

def port(ref,y):
    p=np.array([W,y,H]);r=b.optical_frame([1,0,0]);mt=b.transform(r,[0,0,-12.049],p)
    b.add(b.load('PAF2A-5A'),ref+' / PAF2A-5A',mt,'mount',ref,
      'Fiber connector faces +X, outside the right board edge. Mechanical aperture is a proxy for unknown internal principal planes.')
    face=W+1.127;back=face-6
    bracket=fuse(box([back,y-18,-8],[6,36,42]),box([W-30,y-18,0],[31.127,36,4]))
    bracket=cut(bracket,cylinder([back-.1,y,H],[1,0,0],13.5,6.2))
    holes=[]
    for dy in [-8.3312,8.3312]:
        for dz in [-14.430062,14.430062]:
            holes.append([face,y+dy,H+dz]);bracket=cut(bracket,cylinder([back-.1,y+dy,H+dz],[1,0,0],.9,6.2))
    for dy in [-12,12]:
        xx=W-21;yy=y+dy;bracket=cut(bracket,cylinder([xx,yy,-.1],[0,0,1],2.2,4.2))
        hole(ref,xx,yy,-10,.1,1.65,'M4 blind pilot under L foot; exact thread/fastener release pending')
    custom(ref+'_L',bracket,ref+' / edge L bracket',ref,
      'Custom 6 mm upright and4 mm foot,36 mm wide. PAF factory four-hole pattern reproduced; 1.8 mm nominal pilots for a proposed #2-56 mounting interface.')
    pocket(ref,[back-.5,y-18.5,-8],[W+.1,y+18.5,.1],'Open-edge clearance for low-axis L bracket and FiberPort flange')
    PORTS.append({'reference':ref,'optical_reference_mm':p.tolist(),'connector_direction':[1,0,0],'factory_hole_axes_mm':holes})
    record(ref,W,y,'fiber_port',connector_direction=[1,0,0])

mirror('M-IN',65,415,[-1,1,0])
port('PM INPUT',415)
previous_y=415.
for c,y in ROWS.items():
    geo=D['channels'][c]
    wave('H-TAP-'+c,65,(previous_y+y)/2,[0,-1,0],'branch power allocation')
    pbs('TAP-'+c,65,y,'sequential HWP/PBS tap: downstream bus continues, branch turns +X')
    wave('H-IN-'+c,105,y,[1,0,0],'double-pass input polarization')
    pbs('DP-PBS-'+c,145,y,'forward transmission; orthogonal double-pass return exits -Y')
    lens('LF-'+c,geo['focus_x_mm'],y,True)
    aom('AOM-'+c,260,y)
    wave('Q-CAT-'+c,geo['QWP_x_mm'],y,[1,0,0],'double-pass polarization rotation')
    lens('LC-'+c,geo['cat_x_mm'],y,False)
    selector('SEL-'+c,geo['selector_x_mm'],y,geo['selector_center_offset_mm'],geo['selector_radius_mm'])
    mirror('RET-'+c,geo['mirror_x_mm'],y,[1,0,0])
    oy=geo['output_y_mm'];mirror('M-OUT-'+c,145,oy,[-1,-1,0])
    wave('H-OUT-'+c,195,oy,[1,0,0],'PM-fiber axis preparation')
    wave('Q-OUT-'+c,235,oy,[1,0,0],'PM-fiber polarization preparation; not ion-side sigma/pi')
    port('PM OUT '+c,oy);previous_y=y

dump=box([55,25,0],[20,20,25])
custom('BUS_DUMP',dump,'BUS dump / absorbing envelope','BUS-DUMP',
  'Terminal residual-power dump placeholder; actual absorber and thermal rating not selected.','#303943')
hole('BUS-DUMP',65,35,-10,.1,1.65,'Provisional attachment for future selected beam dump')
record('BUS-DUMP',65,45,'beam_dump')

# Every ordinary holder seats directly on the plate or a shallow pocket.
for s in SUPPORTS:
    ref=s['reference'];floor=s['seat_z_mm'];x,y=s['xy_mm'];members=[i for i in b.INST if i['group']==ref]
    if floor<-.001:
        bb=np.array([b.bbox(worldshape(i)) for i in members]);lo=bb[:,:3].min(0);hi=bb[:,3:].max(0)
        extra=s['proposed_axial_travel_mm'];lo[:2]-=[1.5+extra,1.5];hi[:2]+=[1.5+extra,1.5]
        pocket(ref,[lo[0],lo[1],floor],[hi[0],hi[1],.1],'Direct native holder seat; lens pockets include proposed +/-2 mm setup')
    mir=any(i['part']=='POLARIS-K05S1' for i in members)
    hole(ref,x,y,-13,floor+.2,1.65 if mir else 2.2,
         'M4 pilot concept, top-access mirror fixing' if mir else 'Through clearance into native imperial bottom thread; screw length pending')
    if s['proposed_axial_travel_mm']:
        for xx in [x-2,x+2]:CUTTERS.append(cylinder([xx,y,-13],[0,0,1],2.2,floor+13.2))
        CUTTERS.append(box([x-2,y-2.2,-13],[4,4.4,floor+13.2]))

plate=box([0,0,-12.7],[W,DEPTH,12.7])
for k,t in enumerate(CUTTERS):
    plate=cut(plate,t)
    if k%20==0:print('Baseplate feature',k+1,'/',len(CUTTERS),flush=True)
assert BRepCheck_Analyzer(plate).IsValid()
custom('EIT_BASEPLATE',plate,'Baseplate / EIT direct mounting','board',
  '450x450x12.7 mm aluminum plate concept. Native holder seats, fixing holes and edge reliefs are modeled. Threads, cutter radii and tolerances not released.','board')
for k,(x,y) in enumerate([(25,25),(W-25,25),(25,DEPTH-25),(W-25,DEPTH-25)]):
    custom('BOARD_FOOT_'+str(k),cylinder([x,y,-27.7],[0,0,1],10,15),'Board foot '+str(k+1),'board_foot',
      '15 mm whole-board foot envelope; table fixing and level adjustment not selected.','#6c7e88')

for it in b.INST:it['world_bbox_mm']=b.bbox(worldshape(it)).tolist()
collisions=[];plate_checks=[]
for it in b.INST:
    if it['group'] in ['board','board_foot'] or it['world_bbox_mm'][2]>=-.005:continue
    op=BRepAlgoAPI_Common(plate,worldshape(it));op.Build();v=volume(op.Shape())
    plate_checks.append({'name':it['name'],'intersection_mm3':v})
    if v>.01:collisions.append(plate_checks[-1])
assert not collisions,collisions
candidates=[]
for k,a in enumerate(b.INST):
    if a['group']=='board':continue
    ba=np.array(a['world_bbox_mm'])
    for z in b.INST[k+1:]:
        if z['group'] in ['board',a['group']]:continue
        bb=np.array(z['world_bbox_mm']);ov=np.minimum(ba[3:],bb[3:])-np.maximum(ba[:3],bb[:3])
        if (ov>.2).all():
            op=BRepAlgoAPI_Common(worldshape(a),worldshape(z));op.Build();v=volume(op.Shape())
            candidates.append({'a':a['name'],'b':z['name'],'overlap_box_mm':ov.tolist(),'intersection_mm3':v})
            assert v<.01,candidates[-1]
for key,part in b.PARTS.items():
    cache=b.CACHE/(key+'.npz')
    if part['kind']!='manufacturer_STEP' and cache.exists():
        assert cache.resolve().parent==b.CACHE.resolve();cache.unlink()
step=b.save_step()
manifest={'assembly':'397 nm EIT independent board v1','units':'STEP mm; GLB m',
  'design':D,'optical_components':OPTICS,'ports':PORTS,'direct_mounts':SUPPORTS,'baseplate_features':FEATURES,
  'part_definitions':{key:{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in part.items() if k!='shape'} for key,part in b.PARTS.items()},
  'instances':b.INST,'plate_volume_mm3':volume(plate),'plate_intersection_checks':plate_checks,
  'cross_group_candidates':candidates,'step_bytes':step.stat().st_size,
  'manufacturing_ready':False,
  'limits':['AOM enclosure reconstructed from limited dimensioned perspective; window and interaction datums not certified.',
    'PBS, waveplates, mirror substrates, order apertures and dump remain provisional. Native manufacturer optical/mechanical seat offsets need final hardware checks.',
    'All screw threads, full fasteners, cable boots/bends, thermal contact, fine Bragg-angle adjustment, motion range and tolerances require detailed release.',
    'AOM carriers are6.5 mm nominal; this follows the unverified6.2 mm drawing optical reference height.',
    'No total optical efficiency, RF tuning efficiency, input power or ion-side polarization result is certified.']}
(CAD/'assembly_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'design_inputs.json').write_text(json.dumps(D,ensure_ascii=False,indent=2),encoding='utf-8')
print('EIT STEP complete:',len(b.INST),'instances;',len(plate_checks),'plate checks;',len(candidates),'cross-group candidates',flush=True)

# Mesh arrays are produced once and reused by rendering and geometry review.
stats={}
for key in b.PARTS:
    vertices,faces=b.mesh_part(key);stats[key]={'vertices':len(vertices),'triangles':len(faces)}
(CAD/'mesh_stats.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
