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
H=12.7
C={}
LENSES={}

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

