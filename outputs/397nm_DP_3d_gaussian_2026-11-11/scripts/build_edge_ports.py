"""Low optical axis, direct mounting and recessed baseplate derivative.

This is a mechanical integration study. Factory geometry is retained; hole
and clearance features are provisional and are not manufacturing drawings.
"""
import json,sys,math,hashlib,copy
from pathlib import Path
import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Fuse,BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
import build_assembly as b
from edge_ports_config import configure,make_brackets,PORT_ROWS,MOVED_GROUPS
configure(b)

ROOT=b.ROOT
b.CAD=ROOT/'cad_edge_ports_v3';b.CAD.mkdir(exist_ok=True)
b.CACHE=ROOT/'mesh_cache_edge_ports_v3';b.CACHE.mkdir(exist_ok=True)
b.STEP_STEM='397nm_DP_edge_ports'
b.ASSEMBLY_LABEL='397 nm  |  Five fiber ports on one edge'
b.SHOW_REFERENCE_GRID=False
b.BASELINE_POSITIONS_PRESERVED=False
b.VIEW_SUBTITLE='600 x 450 mm plate  |  Axis 12.7 mm  |  Input and all outputs face +X'
b.COLORS['board']='#c7d0d4'
LOW_H=12.7;OLD_H=b.H;DZ=LOW_H-OLD_H
SUPPORTS=[];FEATURES=[];CUTTERS=[];CONTACTS=[];ADJUSTMENTS=[]

def support_record(name,point,top,phi=0.):
    SUPPORTS.append({'reference':name,'xy_mm':list(map(float,point)),
        'native_axis_height_mm':OLD_H-top,'seat_z_mm':top+DZ,
        'style':'direct_top' if abs(top+DZ)<1e-7 else 'direct_recess',
        'mounting_axis':'vertical','phi_rad':phi})

def box(lo,size):return b.BRepPrimAPI_MakeBox(b.gp_Pnt(*map(float,lo)),*map(float,size)).Shape()
def cylinder(p,direction,r,length):
    return b.BRepPrimAPI_MakeCylinder(b.gp_Ax2(b.gp_Pnt(*map(float,p)),b.gp_Dir(*direction)),r,length).Shape()
def cut(s,t):
    op=BRepAlgoAPI_Cut(s,t);op.Build();assert op.IsDone();r=op.Shape();assert not r.IsNull();return r
def fuse(a,c):
    op=BRepAlgoAPI_Fuse(a,c);op.Build();assert op.IsDone();return op.Shape()
def volume(s):
    g=GProp_GProps();BRepGProp.VolumeProperties_s(s,g);return abs(g.Mass())
def worldshape(item):
    return b.BRepBuilderAPI_Transform(b.PARTS[item['part']]['shape'],b.trsf(item['transform_mm']),True).Shape()
def refresh_bbox(item):
    # Compute exact transformed CAD bounds, not rotated-box bounds.
    item['world_bbox_mm']=b.bbox(worldshape(item)).tolist()
def custom(key,shape,name,group,note,color='riser'):
    b.generated(key,shape,note);b.add(key,name,color=color,group=group,notes=note)
def pocket(ref,lo,hi,why):
    lo=np.asarray(lo,float);hi=np.asarray(hi,float)
    assert hi[2]>lo[2]
    CUTTERS.append(box(lo,hi-lo))
    FEATURES.append({'reference':ref,'feature':'rectangular clearance pocket',
        'min_xyz_mm':lo.tolist(),'max_xyz_mm':hi.tolist(),'purpose':why,
        'status':'Provisional nominal clearance; tool radius, thread and tolerance release pending'})
def hole(ref,x,y,z0,z1,r,meaning):
    CUTTERS.append(cylinder([x,y,z0],[0,0,1],r,z1-z0))
    FEATURES.append({'reference':ref,'feature':'vertical hole concept','xy_mm':[x,y],
        'radius_mm':r,'z_mm':[z0,z1],'purpose':meaning,
        'status':'Nominal CAD feature; not released drilling dimensions'})
def slot_cut(shape,center,length,r,z0,z1,axis='y'):
    x,y=center
    if axis=='y':
        shape=cut(shape,box([x-r,y-length/2,z0],[2*r,length,z1-z0]))
        for yy in [y-length/2,y+length/2]:shape=cut(shape,cylinder([x,yy,z0],[0,0,1],r,z1-z0))
    else:
        shape=cut(shape,box([x-length/2,y-r,z0],[length,2*r,z1-z0]))
        for xx in [x-length/2,x+length/2]:shape=cut(shape,cylinder([xx,y,z0],[0,0,1],r,z1-z0))
    return shape

# Import the same physical optical components at their previous datums, then
# remove the old supports and translate the optical assembly down together.
b.supports=support_record
b.build()
b.INST[:]=[i for i in b.INST if i['group']!='board' and not
    (i['group'].startswith('AOM') and ('adapter pending' in i['name'] or 'riser pending' in i['name']))]
for item in b.INST:
    item['transform_mm'][2][3]+=DZ
    refresh_bbox(item)
b.H=LOW_H
b.C=copy.deepcopy(b.C)

# Roll the iris so its 66 mm side is vertical. The optical plane x is fixed;
# the aperture is shifted laterally to the modeled first-order ray, while the
# substrate and mirror optical reference positions retain their x/y values.
results={c:b.run(c)[0] for c in 'DP'}
selector_shift={c:results[c]['first_order_separation_at_selector_mm'] for c in 'DP'}
ell=next(i for i in b.INST if i['group']=='ELL15')
p0=np.array([b.C['ELL15']['x_mm'],b.C['ELL15']['y_mm'],LOW_H])
roll=np.array([[1.,0,0],[0,0,-1],[0,1,0]])
m=np.asarray(ell['transform_mm']);new=np.eye(4)
new[:3,:3]=roll@m[:3,:3]
new[:3,3]=p0+roll@(m[:3,3]-p0)+[0,selector_shift['D'],0]
ell['transform_mm']=new.tolist()
ell['notes']='Factory ELL15 rolled 90 degrees about its optical axis. Aperture center shifted to the calculated +1 chief ray; x-plane and optical z are retained. Upper PCB through holes used for a provisional bridge; electrical clearances need detailed review.'
b.C['ELL15']['y_mm']+=selector_shift['D'];refresh_bbox(ell)
ADJUSTMENTS.append({'reference':'ELL15','rotation_about_optical_axis_deg':90,
    'lateral_center_shift_mm':selector_shift['D'],'center_x_unchanged':True,
    'proposed_transverse_adjustment_mm':[-3,3],
    'status':'Travel is a proposed concept for alignment, not a calibrated specification'})

# P selector remains an unselected component. Make a grounded aperture-holder
# envelope instead of another generic height block. This is explicitly not a
# specified commercial iris or a performance model.
b.INST[:]=[i for i in b.INST if i['group']!='SEL-P']
cx=b.C['SEL-P']['x_mm'];cy=b.C['SEL-P']['y_mm']+selector_shift['P']
b.C['SEL-P']['y_mm']=cy
sel=box([cx-4,cy-8,0],[8,16,LOW_H+8])
sel=cut(sel,cylinder([cx-5,cy,LOW_H],[1,0,0],.5,10))
custom('P_SELECTOR_LOW_CONCEPT',sel,'SEL-P / direct aperture-holder concept','SEL-P',
    'Unselected pumping order selector. Grounded holder envelope with 1 mm illustrative aperture. No commercial mechanism or guaranteed transmission is claimed. Final aperture and actuator remain TBD.','assumed')
hole('SEL-P',cx,cy,-13,1,2.2,'Underside attachment concept for future selected aperture holder')

# Ordinary optics: actual holder sits directly on the plate or its machined
# pocket floor. No separate height block is generated.
for s in SUPPORTS:
    ref=s['reference'];x,y=s['xy_mm'];floor=s['seat_z_mm']
    group=[i for i in b.INST if i['group']==ref]
    if floor < -1e-6:
        bb=np.array([i['world_bbox_mm'] for i in group]);lo=bb[:,:3].min(0);hi=bb[:,3:].max(0)
        axial=2.0 if ref in ['L-D','L-P','CAT-D','CAT-P'] else 0.
        lo[:2]-=[1.5+axial,1.5];hi[:2]+=[1.5+axial,1.5]
        pocket(ref,[lo[0],lo[1],floor],[hi[0],hi[1],.1],
            'Full submerged envelope clearance to native seating plane; lens pocket includes proposed +/-2 mm axial setup allowance' if axial else 'Full submerged envelope clearance to native seating plane')
        s['pocket_xy_bounds_mm']=[lo[0],lo[1],hi[0],hi[1]]
    # Polaris has a top-access clearance hole; the others use the native bottom
    # tapped hole. Screw lengths and metric/imperial substitution are not set.
    is_mirror=any(i['part']=='POLARIS-K05S1' for i in group)
    hole(ref,x,y,-13,floor+.2,1.65 if is_mirror else 2.2,
        'M4 tapped-hole pilot concept for top-access mirror fixing; no thread modeled' if is_mirror else
        'Through clearance for underside screw into the existing 8-32 holder thread; screw length TBD')
    if ref in ['L-D','L-P','CAT-D','CAT-P']:
        # Allow axial setup motion in the underlying clearance hole.
        CUTTERS.append(box([x-2,y-2.2,-13],[4,4.4,floor+13.2]))
        for xx in [x-2,x+2]:CUTTERS.append(cylinder([xx,y,-13],[0,0,1],2.2,floor+13.2))
        s['proposed_axial_setup_travel_mm']=[-2,2]
    CONTACTS.append({'reference':ref,'seat_z_mm':floor,
        'native_mount_height_mm':s['native_axis_height_mm'],
        'axis_height_sum_mm':floor+s['native_axis_height_mm'],
        'style':s['style']})

# Thin AOM carriers replace the two 34.2 mm stacks. The housing's inferred
# 15.6 mm axis datum is unchanged, so 3 mm carriers seat at -5.9 mm.
for c in 'DP':
    ref='AOM-'+c;x=b.C[ref]['x_mm'];y=b.C[ref]['y_mm']
    floor=LOW_H-15.6-3
    carrier=box([x-32,y-32,floor],[64,54,3])
    for k,xx in enumerate([x-22,x+22]):
        # Oversized slots allow transverse as well as axial coarse setup.
        # A 3 mm screw has nominal +/-2 mm lateral clearance in this slot.
        carrier=slot_cut(carrier,(xx,y-5),6,3.5,floor-.1,floor+3.1)
        hole(ref,xx,y-5,-13,floor+.1,1.25,'M3 tapped pilot concept beneath slotted thin carrier; final clamping design pending')
        washer=cylinder([xx,y-5,floor+3],[0,0,1],6,1)
        washer=cut(washer,cylinder([xx,y-5,floor+2.9],[0,0,1],1.7,1.2))
        custom(ref+'_CLAMP_WASHER_'+str(k),washer,ref+' / oversized clamp washer '+str(k+1),ref,
            'Provisional 12 mm OD spreader washer over a widened adjustment slot. Actual fastener, torque, thread engagement and thermal contact are not released.','#9a9da2')
    custom(ref+'_LOW_CARRIER',carrier,ref+' / 3 mm thin carrier',ref,
        '3 mm thin carrier in a recessed seat; slots and surrounding clearance permit coarse in-plane alignment. Housing attachment, fine tilt, thermal contact and final clamp loads require Brimrose datum confirmation.')
    pocket(ref,[x-36,y-36,floor],[x+36,y+26,.1],
        'Thin AOM carrier and housing clearance; approximate +/-2 mm coarse x/y and small yaw setup reserve')
    CONTACTS.append({'reference':ref,'seat_z_mm':floor,'carrier_thickness_mm':3,
        'inferred_AOM_axis_height_mm':15.6,'axis_height_sum_mm':floor+3+15.6,
        'style':'thin_carrier_in_recess','datum_status':'AOM optical/mechanical datum remains unverified'})

# ELL15 bridge using the actual upper pair of 4.2 mm PCB through holes.
# CAD evidence: axes at native x=+/-25,z=-25, rear PCB plane y=-2.39144048.
# The bracket stays on the incoming side, leaving the downstream optics fixed.
m=np.array(ell['transform_mm'])
pcb_rear=m@np.array([0,-2.39144048,0,1])
mount_pts=[(m@np.array([xx,-2.39144048,-25.,1]))[:3] for xx in [-25,25]]
mount_pts.sort(key=lambda p:p[1]);z_h=mount_pts[0][2]
front_x=pcb_rear[0]-8.;back_x=front_x-4.
ym=[float(p[1]) for p in mount_pts]
bridge=None
for yy in ym:
    upright=box([back_x,yy-4.5,0],[4,9,z_h+5])
    upright=cut(upright,cylinder([back_x-.1,yy,z_h],[1,0,0],2.2,4.2))
    foot=box([back_x-12,yy-10,0],[16,20,3])
    foot=slot_cut(foot,(back_x-7,yy),6,2.2,-.1,3.1)
    piece=fuse(upright,foot);bridge=piece if bridge is None else fuse(bridge,piece)
    hole('ELL15 bridge',back_x-7,yy,-13,.1,1.65,'M4 fixing pilot beneath transverse bridge slot; final drive and locking scheme pending')
top=box([back_x,ym[0]-4.5,z_h+1],[4,ym[1]-ym[0]+9,4])
bridge=fuse(bridge,top)
for yy in ym:
    bridge=cut(bridge,cylinder([back_x-.1,yy,z_h],[1,0,0],2.2,4.2))
custom('ELL15_LOW_BRIDGE',bridge,'ELL15 / transverse-slotted bridge','ELL15',
    'Low bridge supported directly on the plate. Two upper factory PCB holes are used with insulating spacers; lower PCB extends through the plate. Slots provide proposed +/-3 mm transverse setup. Hand adjustment only; not a motorized stage.')
for j,p in enumerate(mount_pts):
    spacer=cylinder([front_x,p[1],p[2]],[1,0,0],3.5,8)
    spacer=cut(spacer,cylinder([front_x-.1,p[1],p[2]],[1,0,0],2.1,8.2))
    custom('ELL15_INSULATING_SPACER_'+str(j),spacer,'ELL15 / insulating spacer '+str(j+1),'ELL15',
        'Provisional 8 mm insulating spacer at a factory 4.2 mm PCB hole; final material, screw and washer stack not selected.','#b5a28a')
ell_bb=np.array(ell['world_bbox_mm'])
pocket('ELL15 through-window',[ell_bb[0]-1,ell_bb[1]-4,-13],
    [ell_bb[3]+1,ell_bb[4]+4,.1],
    'Through-window for the rolled iris, including proposed +/-3 mm transverse adjustment and 1 mm edge clearance')
# The lower rear connector ends up close to z=0 after rolling. Reserve an
# incoming-side channel as a geometric allowance, not a specified cable bend.
connector=(m@np.array([45.4999,-2.13344,12.50002,1]))[:3]
pocket('ELL15 lower connector reserve',[ell_bb[0]-26,connector[1]-8,-5],
    [ell_bb[0]+1,connector[1]+8,.1],
    'Provisional mating-plug/lead channel; includes transverse adjustment allowance. Exact connector envelope and cable bend remain unverified')

PORT_MOUNTS=make_brackets(b,box,cut,fuse,cylinder,custom,pocket,hole)

# Baseplate: real solid subtractions expose the direct-seating surfaces.
plate=box([0,0,-12.7],[600,450,12.7])
for n,tool in enumerate(CUTTERS):
    plate=cut(plate,tool)
    if n%15==0:print('Plate features',n+1,'/',len(CUTTERS),flush=True)
assert BRepCheck_Analyzer(plate).IsValid(),'Baseplate boolean result is invalid'
custom('LOW_AXIS_RECESSED_BASEPLATE',plate,'Baseplate / direct mounting and pockets','board',
    '600 x 450 x 12.7 mm aluminum plate concept. Machined holder pockets, holes and iris window are nominal clearance features only; cutter radii, flatness, threads and tolerances are not released.','board')

# These are board feet only, not supports beneath individual optical mounts.
# The rolled ELL15 extends about 7.6 mm below the plate underside.
for j,(xx,yy) in enumerate([(25,25),(575,25),(25,425),(575,425),(300,225)]):
    foot=cylinder([xx,yy,-27.7],[0,0,1],10,15)
    custom('LOW_AXIS_BOARD_FOOT_'+str(j),foot,'Board foot '+str(j+1),'board_foot',
        '15 mm whole-board foot envelope, not an optical post. Final table mounting and anti-slip fixing not specified.','#6c7e88')

# Drop unused old board, riser and selector definitions. Reuse factory meshes.
used={i['part'] for i in b.INST};b.PARTS={k:v for k,v in b.PARTS.items() if k in used}
for item in b.INST:refresh_bbox(item)
for key,part in b.PARTS.items():
    src=ROOT/'mesh_cache'/(key+'.npz');dest=b.CACHE/(key+'.npz')
    if src.exists() and part['kind']=='manufacturer_STEP' and not dest.exists():dest.write_bytes(src.read_bytes())
    elif part['kind']!='manufacturer_STEP' and dest.exists():
        assert dest.resolve().parent==b.CACHE.resolve()
        dest.unlink()  # Rebuild this script's own generated mesh cache.

b.WARN[:]=[
 'EDGE PORTS V3: all five PAF2A-5A references are at x=600 mm and z=12.7 mm; fiber connectors face outside the same board edge (+X).',
 'Five custom L brackets replace CP08FP plates. Factory flange-hole axes are used; bracket tapping pilots, foot bores and edge reliefs are nominal concepts only.',
 '29 ordinary mounts still seat directly on the plate or recessed floors; no generic optical posts or tall height blocks are added.',
 'D/P focusing lenses, AOMs, cat-eye lenses, QWPs, selectors and retro mirrors retain V2 positions. EIT output mirror is reoriented, its output waveplates relocated, and the WM mirror moves from y=425 to y=385.',
 'Input-to-focus path increases by 300 mm in both D/P channels; focus-to-output path increases by 295 mm. Gaussian results must use edge-port propagation, not the V2 table.',
 'EIT/WM nominal reference paths are rerouted. Extra reflections are not added. Polarization axes and output coupling must be aligned after assembly.',
 'PAF mechanical exit aperture remains a proxy for its unknown principal plane. MFD=3.3 um, f=4.6 mm and M2=1 remain explicit optical assumptions.',
 'AOM internal crystal and interaction datum, 397 nm waveplates/PBS and the Pumping selector remain unverified or unselected.',
 'L-bracket threads, cutter radii, tolerances, screw lengths, cable boots/bend radius, thermal stability and full adjustment access are not released for machining.',
 'Whole-board feet remain 15 mm for ELL15 underside clearance; all optical axes remain 12.7 mm above the board top.',
 'The previous V2 files and original Optiverse source remain available. This derivative has its own changed interface geometry.',
 'Gaussian overlay radii are enlarged tenfold. Mode-overlap figures exclude alignment, clipping, coating and diffraction losses.'
]

# Geometrical/optical invariants and baseplate interference checks.
old=json.loads((ROOT/'cad/assembly_manifest.json').read_text());old={i['name']:i for i in old['instances']}
preserved=[]
for i in b.INST:
    if i['name'] in old and i['group']!='ELL15' and i['group'] not in MOVED_GROUPS:
        expected=np.array(old[i['name']]['transform_mm']);expected[2,3]+=DZ
        assert np.allclose(i['transform_mm'],expected,rtol=0,atol=1e-10),i['name']
        preserved.append(i['name'])
assert not any(i['part'] in ['TR1','PH1','PH082E'] or i['part'].startswith('DIRECT_BLOCK_') for i in b.INST)
assert all(abs(r['axis_height_sum_mm']-LOW_H)<1e-8 for r in CONTACTS)
baseline=ROOT.parents[1]/'layouts/397nm_DP_optiverse_v1/397nm_Doppler_Pumping_v1.optiverse.json'
assert hashlib.sha256(baseline.read_bytes()).hexdigest()==hashlib.sha256((ROOT/'sources/baseline.optiverse.json').read_bytes()).hexdigest()

collisions=[];checked=[]
for i in b.INST:
    if i['group'] in ['board','board_foot']:continue
    if i['world_bbox_mm'][2]<-.005:
        common=BRepAlgoAPI_Common(plate,worldshape(i));common.Build();assert common.IsDone()
        vol=volume(common.Shape());checked.append({'name':i['name'],'intersection_mm3':vol})
        if vol>.01:collisions.append(checked[-1])
        print('Plate intersection',i['name'],f'{vol:.6g}',flush=True)

report={'version':'edge_ports_v3','optical_height_mm':LOW_H,'vertical_translation_mm':DZ,
    'board_dimensions_mm':[600,450,12.7],'whole_board_feet_height_mm':15,
    'ordinary_direct_mount_positions':len(SUPPORTS),
    'direct_on_main_top_count':sum(s['style']=='direct_top' for s in SUPPORTS),
    'direct_on_recessed_floor_count':sum(s['style']=='direct_recess' for s in SUPPORTS),
    'independent_optical_height_blocks':0,'thin_AOM_carriers':2,
    'supports':SUPPORTS,'features':FEATURES,'contact_height_checks':CONTACTS,
    'selectors':ADJUSTMENTS+[{'reference':'SEL-P','lateral_center_shift_mm':selector_shift['P'],'status':'unselected holder envelope'}],
    'ellipse_PCB_upper_holes_world_mm':[p.tolist() for p in mount_pts],
    'ELL15_bottom_z_mm':ell_bb[2],'nominal_ELL15_to_table_clearance_mm':ell_bb[2]+27.7,
    'unchanged_optical_instances_except_z':preserved,'unchanged_optical_instance_count':len(preserved),
    'original_optiverse_unchanged':True,'gaussian_results_changed':True,
    'port_mounts':PORT_MOUNTS,'port_rows_y_mm':PORT_ROWS,'input_path_change_mm':300.,'D_P_output_path_change_mm':295.,
    'moved_groups':sorted(MOVED_GROUPS),
    'plate_solid_valid':True,'plate_volume_mm3':volume(plate),
    'plate_intersection_checks':checked,'plate_collision_candidates':collisions,
    'manufacturing_ready':False,'limitations':b.WARN}
(b.CAD/'edge_ports_design.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
if collisions:
    print('PLATE COLLISIONS',json.dumps(collisions),flush=True)
    raise RuntimeError('Resolve recorded plate collisions before export')
step=b.CAD/(b.STEP_STEM+'.step')
if '--skip-step' not in sys.argv or not step.exists():step=b.save_step()
b.write_manifest(step,{})
stats=b.render();b.write_manifest(step,stats)
print('EDGE PORTS COMPLETE',json.dumps({k:report[k] for k in ['ordinary_direct_mount_positions','direct_on_main_top_count','direct_on_recessed_floor_count','independent_optical_height_blocks','nominal_ELL15_to_table_clearance_mm']}),flush=True)
