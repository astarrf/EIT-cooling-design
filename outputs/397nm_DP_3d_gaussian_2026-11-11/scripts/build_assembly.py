"""Named STEP assembly and local interactive 3D review from factory CAD.

This is a fixed-coordinate integration study, not fabrication-ready CAD.
All transforms and unresolved datums are written to assembly_manifest.json.
"""
from pathlib import Path
import json,math,sys,hashlib,io,zipfile
import numpy as np
from OCP.STEPControl import STEPControl_Reader,STEPControl_AsIs
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.IFSelect import IFSelect_RetDone
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.XCAFDoc import XCAFDoc_DocumentTool,XCAFDoc_ColorGen
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS,TopoDS_Compound
from OCP.BRep import BRep_Builder,BRep_Tool
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeSphere
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.TopAbs import TopAbs_FACE,TopAbs_REVERSED,TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.Quantity import Quantity_Color,Quantity_TOC_RGB
from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Trsf
import pyvista as pv
import trimesh
from gaussian_model import LENSES,C,H,run

ROOT=Path(__file__).resolve().parents[1]
CAD=ROOT/'cad';CAD.mkdir(exist_ok=True)
CACHE=ROOT/'mesh_cache';CACHE.mkdir(exist_ok=True)
SRC=ROOT/'sources'
sys.stdout.reconfigure(encoding='utf-8')
PARTS={};INST=[];WARN=[]
COLORS={'mount':'#445569','post':'#b3bdc7','holder':'#364352','optic':'#71c6d4',
        'assumed':'#e5ac4a','aom':'#c99941','riser':'#b5a28a','board':'#d8dde1','iris':'#80534f'}
ASSEMBLY_LABEL='397 nm  |  Doppler + Pumping'
SHOW_REFERENCE_GRID=True
STEP_STEM='397nm_DP_fixed_coordinates'
BASELINE_POSITIONS_PRESERVED=True
VIEW_SUBTITLE='600 x 450 mm board  |  Optical axis 49.8 mm  |  Fixed reference coordinates'
INPUT_POSITION=(300.,345.)
INPUT_EMIT=(-1,0,0)
MIRROR_DIR_OVERRIDES={}
FIBER_EMIT_OVERRIDES={}
WAVE_DIRECTION_OVERRIDES={}

def bbox(shape):
    b=Bnd_Box();BRepBndLib.Add_s(shape,b);p=b.CornerMin();q=b.CornerMax()
    return np.array([p.X(),p.Y(),p.Z(),q.X(),q.Y(),q.Z()])
def trsf(m):
    t=gp_Trsf();t.SetValues(*np.asarray(m)[:3,:].ravel().tolist());return t
def transform(r,datum,target):
    m=np.eye(4);m[:3,:3]=r;m[:3,3]=np.array(target)-r@np.array(datum)
    assert abs(np.linalg.det(r)-1)<1e-7
    return m
def optical_frame(normal):
    z=np.asarray(normal,dtype=float);z/=np.linalg.norm(z);y=np.array([0.,0.,1.]);x=np.cross(y,z)
    return np.column_stack([x,y,z])
def post_frame(phi=0.):
    c,s=math.cos(phi),math.sin(phi)
    return np.array([[c,0,s],[s,0,-c],[0,1,0.]])
def rgb(color):return [int(color[i:i+2],16)/255 for i in (1,3,5)]
def load(name):
    if name in PARTS:return name
    p=next((SRC/name).glob('*.step'))
    reader=STEPControl_Reader();assert reader.ReadFile(str(p))==IFSelect_RetDone
    reader.TransferRoots();s=reader.OneShape();assert not s.IsNull()
    PARTS[name]={'shape':s,'source':str(p.relative_to(ROOT)),'kind':'manufacturer_STEP','bounds':bbox(s)}
    print('Imported',name,flush=True);return name
def generated(name,shape,description):
    PARTS[name]={'shape':shape,'source':description,'kind':'reconstructed_or_provisional','bounds':bbox(shape)}
    return name
def box(name,lo,size,desc):
    return generated(name,BRepPrimAPI_MakeBox(gp_Pnt(*lo),*size).Shape(),desc)
def cyl(name,r,t,desc):
    return generated(name,BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0,0,-t/2),gp_Dir(0,0,1)),r,t).Shape(),desc)
def add(key,name,m=None,color='mount',group=None,notes='',opacity=1.):
    if m is None:m=np.eye(4)
    corners=np.array([[x,y,z,1.] for x in [PARTS[key]['bounds'][0],PARTS[key]['bounds'][3]]
        for y in [PARTS[key]['bounds'][1],PARTS[key]['bounds'][4]] for z in [PARTS[key]['bounds'][2],PARTS[key]['bounds'][5]]])
    world=(m@corners.T).T[:,:3]
    INST.append({'part':key,'name':name,'transform_mm':m.tolist(),'color':COLORS.get(color,color),
      'group':group or name,'notes':notes,'opacity':opacity,'world_bbox_mm':np.r_[world.min(0),world.max(0)].tolist()})
def supports(name,post_point,top,phi=0.):
    r=post_frame(phi);x,y=post_point
    if name in ['WM-PICK','H-EIT','PBS-DP','H-D','CAT-P','Q-P','M-EIT','M-WM']:
        r=post_frame(0)
        add(load('PH1'),name+' / PH1 compact candidate',transform(r,[0,-12.7,0],[x,y,0]),'holder',name,
          '25 mm diameter compact holder candidate replaces interfering 31.75 mm pedestal without moving optic/post center. Requires final underside fixing holes; 18.5 mm post bore depth checked.')
        assert top-25.4>=25.4-18.5-1e-6
    else:
        add(load('PH082E'),name+' / PH082E',transform(r,[-12.9617,-16.4705,7.6062],[x,y,0]),'holder',name,
          'Factory imperial geometry; base is seated on board. Clamp/fixing screw and metric substitution not finalized.')
    add(load('TR1'),name+' / TR1',transform(r,[0,25.4,0],[x,y,top]),'post',name,
      '25.4 mm post body; stud shown by factory CAD. Thread adaptation and locking screw require final BOM review.')
def point(c):return np.array([c['x_mm'],c['y_mm'],H])

def build():
    board=box('BOARD_600x450',[0,0,-12.7],[600,450,12.7],
      '600 x 450 mm baseline plan; 12.7 mm thickness is provisional. No machining holes released.')
    add(board,'Board / undrilled study plate',color='board',group='board')
    # STEP convention: plate y increases as in the saved two-dimensional layout.
    # Mirror native front -Z, mechanical side base Y=-12.446, optic center .254.
    mirror_dirs={'M-IN':[-1,1,0],'M-P-IN':[-1,-1,0],'M-EIT':[1,1,0],
      'M-WM':[-1,1,0],'M-D-OUT':[-1,-1,0],'M-P-OUT':[-1,-1,0],
      'RET-D':[1,0,0],'RET-P':[1,0,0],'WM-PICK':[-1,-1,0]}
    mirror_dirs.update(MIRROR_DIR_OVERRIDES)
    mirror_optic=cyl('MIRROR_DISC_12p7',6.35,3.0,'Provisional 12.7 x 3 mm mirror substrate; 397 nm coating and actual thickness TBD')
    wave_optic=cyl('WAVEPLATE_DISC_12p7',6.35,2.,'Unselected 397 nm waveplate; 2 mm substrate is a simulation assumption, not vendor CAD')
    pbs=box('PBS_397_PENDING',[-6.35,-6.35,-6.35],[12.7]*3,
      'Generic 12.7 mm cube. PBS101 is excluded because its 420-680 nm band does not include 397 nm; exact 397 nm PBS TBD.')
    # Curved focus lens solid from published R1/CT. Convex face upstream (-X).
    foc=LENSES['focus'];R=foc['R_mm'];t=foc['t_mm'];r=6.35
    sphere=BRepPrimAPI_MakeSphere(gp_Pnt(0,0,R-t/2),R).Shape()
    cylinder=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0,0,-t/2),gp_Dir(0,0,1)),r,t).Shape()
    focus=generated('EO_11_675_reconstructed',BRepAlgoAPI_Common(sphere,cylinder).Shape(),
       'Edmund 11-675 official R=68.85 mm, CT=1.50 mm, diameter 12.7 mm. Analytic reconstruction; no manufacturer STEP.')
    for ref,c in C.items():
        p=point(c);group=ref
        if ref in mirror_dirs:
            n=np.asarray(mirror_dirs[ref],float);n/=np.linalg.norm(n);rmat=optical_frame(n)
            m=transform(rmat,[.254,.254,-9.7215],p)
            add(load('POLARIS-K05S1'),ref+' / POLARIS-K05S1',m,'mount',group,
                'Optical reference on inferred front face at native Z=-9.7215; mirror seating offset remains to be measured.')
            post=(m@np.array([.254,-12.446,3.503,1]))[:3]
            supports(group,post[:2],H-12.7,math.atan2(n[1],n[0]))
            add(mirror_optic,ref+' / optic pending',transform(rmat,[0,0,-1.5],p),'assumed',group,
                'WM-PICK uses this disc as a geometric sampler envelope only.' if ref=='WM-PICK' else '',.75)
        elif c['kind']=='polarizing_interface':
            d=WAVE_DIRECTION_OVERRIDES.get(ref,[0,-1,0] if ref=='H-DP' else ([-1,0,0] if 'EIT' in ref else [1,0,0]))
            rmat=optical_frame(d)
            m=transform(rmat,[0,0,-1.032],p)
            add(load('RSP05'),ref+' / RSP05',m,'mount',group,
              '2 mm modeled optic centered 1 mm above native seat at Z=-2.032; substrate thickness TBD.')
            post=(m@np.array([0,-13.9753,-.635,1]))[:3]
            supports(group,post[:2],H-13.9753,math.atan2(d[1],d[0]))
            add(wave_optic,ref+' / 397 nm optic pending',transform(rmat,[0,0,0],p),'assumed',group,opacity=.65)
        elif ref.startswith('PBS'):
            rmat=optical_frame([1,0,0]);m=transform(rmat,[-3.6648,27.4046,-13.2986],p)
            add(load('BSH05'),ref+' / BSH05',m,'mount',group,
              'Cube center inferred from factory 12.7 mm seat; exact cube and seating datum pending.')
            post=(m@np.array([-3.6648,14.7046,-11.0616,1]))[:3]
            supports(group,post[:2],H-12.7,math.pi)
            mt=np.eye(4);mt[:3,3]=p;add(pbs,ref+' / 397 nm cube pending',mt,'assumed',group,opacity=.5)
        elif c['kind']=='lens':
            rmat=optical_frame([1,0,0]);m=transform(rmat,[0,0,-3.81],p)
            add(load('LMR05'),ref+' / LMR05',m,'mount',group,
              'Lens center-thickness midpoint at baseline coordinate; retaining-ring seat offset not yet finalized.')
            supports(group,p[:2],H-16.002,math.pi)
            if ref.startswith('L-'):add(focus,ref+' / EO 11-675',transform(rmat,[0,0,0],p),'optic',group,opacity=.6)
            else:
                name='LA4600-A' if ref.endswith('D') else 'LA4327-A';key=load(name)
                b=PARTS[key]['bounds'];center=(b[:3]+b[3:])/2
                add(key,ref+' / '+name,transform(rmat,center,p),'optic',group,
                   'Factory glass STEP; native +Z convex face points toward retro mirror. Center-thickness midpoint is the baseline reference.',.6)
        elif ref.startswith('AOM'):
            # The 45.2 mm dimension lies across the face containing the window;
            # the beam traverses the 24.51 mm package dimension.
            name='TEM110_housing_reconstructed'
            if name not in PARTS:
                body=BRepPrimAPI_MakeBox(gp_Pnt(-12.255,-28.4,-15.6),24.51,45.2,22.4).Shape()
                window=BRepPrimAPI_MakeBox(gp_Pnt(-13,-1,-1),26,2,2).Shape()
                generated(name,BRepAlgoAPI_Cut(body,window).Shape(),
                  'Envelope from user supplied Brimrose drawing. Window height 15.6 and transverse datum 28.4 are inferred. Crystal and true internal cavity unknown.')
            mt=np.eye(4);mt[:3,3]=p;add(name,ref+' / Brimrose envelope',mt,'aom',group)
            for suffix,lo,size in [('adapter',[-40,-35,-H],[80,70,6]),('riser',[-24,-32,-H+6],[48,54,H-15.6-6])]:
                key=box(ref+'_'+suffix,lo,size,'Provisional unmachined adapter/riser envelope; clamp holes and travel unspecified')
                add(key,ref+' / '+suffix+' pending',mt,'riser',group)
            sma=cyl(ref+'_SMA_envelope',3.2,8,'Approximate connector clearance only; not manufacturer geometry')
            target=p+np.array([0,-32.4,-4]);add(sma,ref+' / SMA reserve',transform(optical_frame([0,1,0]),[0,0,0],target),'aom',group)
        elif ref=='ELL15':
            rmat=np.array([[0,1,0],[0,0,-1],[-1,0,0.]])
            add(load('ELL15'),'ELL15 / factory motorized iris',transform(rmat,[.0009,3.1966,-.0001],p),'iris',group,
             'Aperture axial plane inferred from internal ring; vertical orientation puts PCB bottom about 1.3 mm above board. Mount bracket and cable bend not finalized.')
            WARN.append('ELL15 actual envelope is 66 x 82.5 x 19.1 mm. Its centered aperture at the saved reference cannot pass offset +1 while rejecting on-axis zero order; lateral alignment is required for that mode.')
        elif ref=='SEL-P':
            name=box('P_SELECTOR_ENVELOPE',[-4,-8,-8],[8,16,16],'Pumping order selector not selected; envelope only')
            mt=np.eye(4);mt[:3,3]=p;add(name,ref+' / selection pending',mt,'assumed',group)
        elif c['kind']=='beam_block':
            # Incoming beams point right except EIT, which points left.
            emit=FIBER_EMIT_OVERRIDES.get(ref,[1,0,0] if ref=='EIT PM OUT' else [-1,0,0])
            fiberport(ref,p,emit)
    fiberport('FIBER INPUT',np.array([*INPUT_POSITION,H]),INPUT_EMIT)
    WARN.extend([
     'Only existing optical reference coordinates are frozen. Manufacturer mounting interfaces are placed with explicitly recorded provisional optical-to-mechanical datums.',
     'Laser and launch coupler are outside this board as requested. Fiber and connector seating/PM key compatibility remain to be confirmed.',
     'Pedestal clamp forks, fastening screws, final plate holes, ELL15 bracket and cable service clearances are not finalized. Raw CF125C and BA1S CAD are included in the source library, not claimed installed.',
     'AOM envelope is reconstructed, not a vendor solid model. Optical interaction point, internal crystal and housing/window offset need factory confirmation.',
     'EO 11-675 is a non-Thorlabs 1/2-inch 150 mm nominal lens candidate. Final BOM substitution was not committed.',
     'Eight support positions use PH1 25 mm diameter candidates to avoid the larger pedestal flange and keep edge supports within the board. CAT-P/Q-P holder radial clearance is only about 0.4 mm nominal; machining tolerances and final attachment still require review.',
     '3D rays are at optical-axis height. Gaussian beam radii in the 3D review are enlarged for visibility; numerical plots use true radii.'
    ])

def fiberport(ref,p,emit):
    n=-np.array(emit,dtype=float);rmat=optical_frame(n)
    add(load('PAF2A-5A'),ref+' / PAF2A-5A',transform(rmat,[0,0,-12.049],p),'mount',ref,
        'Mechanical exit aperture is used as an optical reference proxy. Actual H1/H2 offset unavailable; simulation EFL black box is explicitly separate.')
    cp_center=p+rmat@np.array([0,0,-15.367+12.049])
    add(load('CP08FP'),ref+' / CP08FP',transform(rmat,[0,0,0],cp_center),'mount',ref,
        'Mount plane provisionally matches PAF flange native Z=-10.922 to CP08FP front face +4.445. Thread engagement needs assembly review.')
    supports(ref,cp_center[:2],H-20.32,math.atan2(n[1],n[0]))

def mesh_part(key):
    cache=CACHE/(key+'.npz')
    if cache.exists():
        d=np.load(cache);return d['vertices'],d['faces']
    shape=PARTS[key]['shape'];BRepMesh_IncrementalMesh(shape,.15,False,.4,True).Perform()
    vs=[];fs=[];offset=0;ex=TopExp_Explorer(shape,TopAbs_FACE)
    while ex.More():
        face=TopoDS.Face(ex.Current());loc=TopLoc_Location();tri=BRep_Tool.Triangulation_s(face,loc)
        if tri is not None:
            trans=loc.Transformation();nn=tri.NbNodes()
            for j in range(1,nn+1):
                p=tri.Node(j).Transformed(trans);vs.append([p.X(),p.Y(),p.Z()])
            for j in range(1,tri.NbTriangles()+1):
                a,b,c=tri.Triangle(j).Get()
                if face.Orientation()==TopAbs_REVERSED:b,c=c,b
                fs.append([a-1+offset,b-1+offset,c-1+offset])
            offset+=nn
        ex.Next()
    v=np.asarray(vs);f=np.asarray(fs,dtype=np.int32);assert len(v)>0 and len(f)>0
    np.savez_compressed(cache,vertices=v,faces=f);print('Meshed',key,len(f),'triangles',flush=True)
    return v,f

def save_step():
    doc=TDocStd_Document(TCollection_ExtendedString('BinXCAF'))
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    compound=TopoDS_Compound();builder=BRep_Builder();builder.MakeCompound(compound)
    root=st.AddShape(compound,True);TDataStd_Name.Set_s(root,TCollection_ExtendedString(STEP_STEM+'_fiber_input'))
    defs={}
    for key,part in PARTS.items():
        lbl=st.AddShape(part['shape'],False);TDataStd_Name.Set_s(lbl,TCollection_ExtendedString(key));defs[key]=lbl
    for item in INST:
        lab=st.AddComponent(root,defs[item['part']],TopLoc_Location(trsf(np.array(item['transform_mm']))))
        TDataStd_Name.Set_s(lab,TCollection_ExtendedString(item['name']))
        ct.SetColor(lab,Quantity_Color(*rgb(item['color']),Quantity_TOC_RGB),XCAFDoc_ColorGen)
    st.UpdateAssemblies()
    wr=STEPCAFControl_Writer();wr.SetNameMode(True);wr.SetColorMode(True);assert wr.Transfer(doc,STEPControl_AsIs)
    out=CAD/(STEP_STEM+'.step');assert wr.Write(str(out))==IFSelect_RetDone
    print('STEP exported',out.stat().st_size,flush=True)
    return out

def beam_segments():
    # Nominal reference routes; true affine AOM chief-ray offsets appear on the
    # independent analysis plots and as local first-order traces below.
    paths=[('Input','#7051bc',[(300,345),(265,345),(190,345),(90,345),(90,245)]),
       ('P feed','#1b9c91',[(90,245),(90,100),(155,100),(210,100)]),
       ('D feed','#7051bc',[(90,245),(155,245),(210,245)]),
       ('EIT link','#397cb9',[(190,345),(190,425),(60,425)]),
       ('Wavemeter','#ad6992',[(265,345),(265,425),(360,425)]),
       ('D return output','#7051bc',[(210,245),(155,245),(155,185),(305,185)]),
       ('P return output','#1b9c91',[(210,100),(155,100),(155,40),(305,40)])]
    for name,color,path in paths:
        yield name,color,np.array([[x,y,H] for x,y in path]),.35
    for c,col in [('D','#7051bc'),('P','#1b9c91')]:
        y=C['AOM-'+c]['y_mm'];r,pts=run(c);marks=r['marks']
        keys=['focus_back','AOM_forward','cat_forward_front','mirror','cat_return_front','AOM_return']
        xy=[(210+LENSES['focus']['t_mm']/2,y), (C['AOM-'+c]['x_mm'],y),
            (C['CAT-'+c]['x_mm']-LENSES[c]['t_mm']/2,y+marks['cat_forward_front']['ray_height_mm']),
            (C['RET-'+c]['x_mm'],y+marks['mirror']['ray_height_mm']),
            (C['CAT-'+c]['x_mm']+LENSES[c]['t_mm']/2,y+marks['cat_return_front']['ray_height_mm']),
            (C['AOM-'+c]['x_mm'],y+marks['AOM_return']['ray_height_mm']), (210,y)]
        yield c+' +1 chief ray',col,np.array([[x,v,H] for x,v in xy]),.30

def render():
    pv.OFF_SCREEN=True;plot=pv.Plotter(off_screen=True,window_size=(1900,1350),lighting='three lights')
    plot.set_background('#f3f5f7');scene=trimesh.Scene();meshes={}
    for key in PARTS:
        v,f=mesh_part(key);meshes[key]=(v,f)
    for item in INST:
        v,f=meshes[item['part']];m=np.array(item['transform_mm']);world=v@m[:3,:3].T+m[:3,3]
        mesh=pv.PolyData(world,np.column_stack([np.full(len(f),3),f]).ravel())
        plot.add_mesh(mesh,color=item['color'],opacity=item['opacity'],smooth_shading=False,
          specular=.22,specular_power=20,ambient=.35,name=item['name'])
        # GLB stores meters, STEP stores mm.
        rgba=np.rint(np.r_[rgb(item['color']),item['opacity']]*255).astype(np.uint8)
        tm=trimesh.Trimesh(vertices=world/1000,faces=f,process=False);tm.visual.face_colors=rgba
        scene.add_geometry(tm,node_name=item['name'],geom_name=item['name'])
    # Scale grid is rendered only. No implied drilled holes in the STEP.
    dots=np.array([[x,y,.15] for x in range(25,600,25) for y in range(25,450,25)])
    if SHOW_REFERENCE_GRID:
        plot.add_points(dots,color='#8e9da8',point_size=3,render_points_as_spheres=True)
    for name,col,p,rad in beam_segments():
        line=pv.lines_from_points(p);plot.add_mesh(line.tube(radius=rad),color=col,ambient=.65,name=name)
    refs=['FIBER INPUT','PBS-EIT','PBS-DP','L-D','AOM-D','CAT-D','ELL15','RET-D',
          'L-P','AOM-P','CAT-P','RET-P','D FIBER','P FIBER','EIT PM OUT','WM OUT']
    coords=[]
    for ref in refs:
        pp=np.array([*INPUT_POSITION,H]) if ref=='FIBER INPUT' else point(C[ref])
        pp=pp+np.array([0,0,21]);coords.append(pp)
    plot.add_point_labels(np.array(coords),refs,font_size=14,point_size=0,shape_opacity=.65,
       text_color='#243648',shape_color='white',always_visible=False)
    plot.add_text(ASSEMBLY_LABEL,position='upper_left',font_size=20,color='#1e3045')
    plot.add_text('Factory CAD: blue-gray  |  Reconstructed / pending: amber\n'+VIEW_SUBTITLE,
       position='lower_left',font_size=11,color='#46576c')
    plot.add_axes()
    plot.camera_position=[(920,-770,800),(300,225,20),(0,0,1)]
    plot.enable_parallel_projection();plot.camera.parallel_scale=345
    plot.screenshot(str(CAD/'397nm_DP_3d_isometric.png'))
    export_offline_html(plot,CAD/'397nm_DP_interactive_3d.html')
    plot.camera_position=[(300,225,1200),(300,225,0),(0,1,0)];plot.camera.parallel_scale=280
    plot.render()
    plot.screenshot(str(CAD/'397nm_DP_3d_top.png'))
    for c,col in [('D','#7d68d8'),('P','#30b9a9')]:
        result,pts=run(c);mark=result['marks'];a=np.array([p[:4] for p in pts],float)
        start=mark['focus_back']['s_mm'];end=mark['focus_return']['s_mm'];turn=mark['mirror']['s_mm']
        for leg,mask in [('forward',(a[:,0]>=start)&(a[:,0]<=turn)),('return',(a[:,0]>=turn)&(a[:,0]<=end))]:
            b=a[mask];x=(210+LENSES['focus']['t_mm']/2+b[:,0]-start) if leg=='forward' else C['RET-'+c]['x_mm']-(b[:,0]-turn)
            center_y=C['AOM-'+c]['y_mm']+b[:,2];w=b[:,1]/2000*10
            angles=np.linspace(0,2*np.pi,24,endpoint=False)
            verts=np.array([[xx,yy+ww*np.cos(t),H+ww*np.sin(t)] for xx,yy,ww in zip(x,center_y,w) for t in angles])
            faces=[]
            for i in range(len(b)-1):
                for j in range(24):
                    k=(j+1)%24;faces.extend([3,24*i+j,24*i+k,24*(i+1)+k,3,24*i+j,24*(i+1)+k,24*(i+1)+j])
            plot.add_mesh(pv.PolyData(verts,np.array(faces)),color=col,opacity=.20,ambient=.7,name=c+' Gaussian '+leg)
    plot.add_text('Gaussian 1/e2 radii x10 for visibility\nTrue beam sizes: see numerical plots',
        position='upper_right',font_size=11,color='#5a4286')
    plot.camera_position=[(850,-500,550),(375,200,35),(0,0,1)];plot.camera.parallel_scale=260
    plot.render();plot.screenshot(str(CAD/'397nm_DP_gaussian_3d.png'))
    export_offline_html(plot,CAD/'397nm_DP_gaussian_overlay.html')
    plot.close()
    scene.export(str(CAD/(STEP_STEM+'.glb')))
    print('Rendered and exported HTML/GLB',flush=True)
    return {k:{'vertices':len(v),'triangles':len(f)} for k,(v,f) in meshes.items()}

def export_offline_html(plot,path):
    # Same official vtk.js scene serializer used by trame's exporter. Direct
    # serialization avoids starting an unnecessary notebook websocket server.
    from trame_vtk.modules.vtk.serializers import (
        SynchronizationContext,initialize_serializers,serialize,reference_id,extract_array_hash)
    from trame_vtk.tools.vtksz2html import write_html
    initialize_serializers();context=SynchronizationContext();context.set_ignore_last_dependencies(True)
    rw=plot.render_window;camera=rw.GetRenderers().GetFirstRenderer().GetActiveCamera()
    state=serialize(None,rw,'1',context,1)
    state['extra']={'vtkRefId':reference_id(rw),'centerOfRotation':camera.GetFocalPoint(),'camera':reference_id(camera)}
    state['behaviors']={'autoOrientation':1}
    hashes={}
    for entry in extract_array_hash(state):
        h=entry['hash'];hashes[h]={**entry,'content':context.get_cached_data_array(h,False)}
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('index.json',json.dumps({'hashes':hashes,'scene':state}))
    with path.open('w',encoding='utf-8') as out:write_html(buf.getvalue(),out)
    print('Offline HTML exported',path.stat().st_size,flush=True)

def write_manifest(stepfile,meshstats):
    manifest={'assembly':'397 nm Doppler + Pumping; optical input from external laser via fiber',
      'units':'mm; GLB uses meters','coordinate_convention':f'Baseline layout x/y unless recorded otherwise; board top z=0, optics z={H:g} mm',
      'source_layout_sha256':hashlib.sha256((SRC/'baseline.optiverse.json').read_bytes()).hexdigest(),
      'baseline_optical_positions_preserved':BASELINE_POSITIONS_PRESERVED,'part_definitions':{k:{kk:(vv.tolist() if isinstance(vv,np.ndarray) else vv)
        for kk,vv in v.items() if kk!='shape'} for k,v in PARTS.items()},'instances':INST,
      'mesh_stats':meshstats,'limitations':WARN,'step_bytes':stepfile.stat().st_size}
    (CAD/'assembly_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    # Broad-phase interference candidates only: AABBs overestimate rotated
    # cylinders. Final manufacturing checks need real clamps, cables and tools.
    candidates=[]
    for i,a in enumerate(INST):
        if a['group']=='board':continue
        ba=np.array(a['world_bbox_mm'])
        for b in INST[i+1:]:
            if b['group'] in ['board',a['group']]:continue
            bb=np.array(b['world_bbox_mm']);ov=np.minimum(ba[3:],bb[3:])-np.maximum(ba[:3],bb[:3])
            if (ov>.5).all():candidates.append({'a':a['name'],'b':b['name'],'AABB_overlap_mm':ov.tolist()})
    (CAD/'interference_candidates.json').write_text(json.dumps({'status':'AABB screening only, not a collision-free certificate','candidates':candidates},indent=2))
    print('Instances',len(INST),'definitions',len(PARTS),'broad-phase candidates',len(candidates),flush=True)

if __name__=='__main__':
    build()
    stepfile=CAD/'397nm_DP_fixed_coordinates.step'
    if '--skip-step' not in sys.argv or not stepfile.exists():stepfile=save_step()
    write_manifest(stepfile,{})
    stats=render();write_manifest(stepfile,stats)
