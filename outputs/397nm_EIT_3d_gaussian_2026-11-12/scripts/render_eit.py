from pathlib import Path
import json
import numpy as np
import pyvista as pv
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from eit_model import ROOT,ROWS,H,W,DEPTH,CT,run
from cad_common import export_offline_html,rgb

CAD=ROOT/'cad';m=json.loads((CAD/'assembly_manifest.json').read_text());d=m['design']
COL={'E1':'#7051bc','E2':'#168d9b','E3':'#d2902f'}
pv.OFF_SCREEN=True;meshes={};scene=trimesh.Scene()
for it in m['instances']:
    a=np.load(ROOT/'mesh_cache'/(it['part']+'.npz'));v=a['vertices'];f=a['faces'];t=np.array(it['transform_mm'])
    w=v@t[:3,:3].T+t[:3,3]
    meshes[it['name']]=pv.PolyData(w,np.column_stack([np.full(len(f),3),f]).ravel())
    tm=trimesh.Trimesh(vertices=w/1000,faces=f,process=False)
    tm.visual.face_colors=np.rint(np.r_[rgb(it['color']),it['opacity']]*255).astype(np.uint8)
    scene.add_geometry(tm,node_name=it['name'],geom_name=it['name'])
scene.export(str(CAD/'397nm_EIT_low_axis_v1.glb'))

def line(plot,points,color,width=.28,name=None):
    points=np.array(points,float)
    if points.shape[1]==2:points=np.column_stack([points,np.full(len(points),H)])
    plot.add_mesh(pv.lines_from_points(points).tube(radius=width),color=color,ambient=.7,name=name)

def hardware(plot):
    for it in m['instances']:
        plot.add_mesh(meshes[it['name']],color=it['color'],opacity=it['opacity'],ambient=.35,specular=.2)

plot=pv.Plotter(off_screen=True,window_size=(1900,1350),lighting='three lights')
plot.set_background('#f3f5f7');hardware(plot)
line(plot,[(450,415),(65,415),(65,45)],'#617c9c',.33,'common input bus')
for c,y in ROWS.items():
    g=d['channels'][c];col=COL[c];r,pts=run(c,d);marks=r['marks']
    line(plot,[(65,y),(g['focus_x_mm'],y),(260,y)],col,.33,c+' feed')
    ray=[(260,y),(g['QWP_x_mm']-1,y+marks['wave_forward_front']['ray_height_mm']),
         (g['cat_x_mm']-CT/2,y+marks['cat_forward_front']['ray_height_mm']),
         (g['cat_x_mm']+CT/2,y+marks['selector_forward']['ray_height_mm']),
         (g['selector_x_mm'],y+marks['selector_forward']['ray_height_mm']),
         (g['mirror_x_mm'],y+marks['mirror']['ray_height_mm'])]
    line(plot,ray,col,.3,c+' first order')
    line(plot,[(260,y),(g['selector_x_mm']-1.5,y)],'#9ba6b1',.14,c+' zero order stopped')
    oy=g['output_y_mm'];line(plot,[(g['focus_x_mm'],y),(145,y),(145,oy),(450,oy)],col,.33,c+' output')
refs=['PM INPUT',*[f'PM OUT {c}' for c in ROWS],*[f'AOM-{c}' for c in ROWS],
      *[f'LF-{c}' for c in ROWS],*[f'LC-{c}' for c in ROWS],*[f'SEL-{c}' for c in ROWS]]
coords=np.array([np.array(m['optical_components'][ref]['xyz_mm'])+[0,0,22] for ref in refs])
plot.add_point_labels(coords,refs,font_size=13,point_size=0,shape_opacity=.65,
    text_color='#243748',shape_color='white',always_visible=False)
plot.add_text('397 nm EIT | independent three-channel board',position='upper_left',font_size=20,color='#20364a')
plot.add_text('450 x 450 x 12.7 mm plate  |  Axis 12.7 mm  |  One PM input, three PM outputs\nFactory CAD: blue-gray  |  Custom / reconstructed / unselected: amber',
    position='lower_left',font_size=11,color='#4d6170')
plot.add_axes();plot.camera_position=[(800,-650,720),(225,225,15),(0,0,1)]
plot.enable_parallel_projection();plot.camera.parallel_scale=300
plot.screenshot(str(CAD/'397nm_EIT_isometric.png'))
export_offline_html(plot,CAD/'397nm_EIT_interactive_3d.html')

for c,y in ROWS.items():
    r,pts=run(c,d);a=np.array([row[:4] for row in pts]);mark=r['marks'];g=d['channels'][c]
    start=mark['focus_back']['s_mm'];turn=mark['mirror']['s_mm'];end=mark['focus_return']['s_mm']
    for leg,mask in [('forward',(a[:,0]>=start)&(a[:,0]<=turn)),('return',(a[:,0]>=turn)&(a[:,0]<=end))]:
        aa=a[mask];x=g['focus_x_mm']+CT/2+aa[:,0]-start if leg=='forward' else g['mirror_x_mm']-(aa[:,0]-turn)
        yy=y+aa[:,2];rr=aa[:,1]/2000*10;ang=np.linspace(0,2*np.pi,24,endpoint=False)
        vertices=np.array([[xx,yc+w*np.cos(t),H+w*np.sin(t)] for xx,yc,w in zip(x,yy,rr) for t in ang]);faces=[]
        for i in range(len(aa)-1):
            for j in range(24):
                k=(j+1)%24;faces.extend([3,24*i+j,24*i+k,24*(i+1)+k,3,24*i+j,24*(i+1)+k,24*(i+1)+j])
        plot.add_mesh(pv.PolyData(vertices,np.array(faces)),color=COL[c],opacity=.22,ambient=.7,name=c+' Gaussian '+leg)
plot.add_text('Gaussian 1/e2 radii x10 for visibility\nNominal paraxial calculation; not measured efficiency',position='upper_right',font_size=10,color='#645282')
plot.screenshot(str(CAD/'397nm_EIT_gaussian_3d.png'))
export_offline_html(plot,CAD/'397nm_EIT_gaussian_overlay.html');plot.close()

# Close views make the two exceptional mechanical interfaces reviewable.
plot=pv.Plotter(off_screen=True,shape=(1,2),window_size=(1900,900),border=False)
for k,ref in enumerate(['AOM-E2','PM OUT E2']):
    plot.subplot(0,k);plot.set_background('#eef2f4');x,y,z=m['optical_components'][ref]['xyz_mm']
    lo=[x-40,x+40,y-45,y+38,-13,1] if k==0 else [W-50,W+1,y-35,y+35,-13,1]
    local=meshes['Baseplate / EIT direct mounting'].clip_box(lo,invert=False)
    plot.add_mesh(local,color='#c1cdd2',ambient=.35)
    for it in m['instances']:
        if it['group']==ref:plot.add_mesh(meshes[it['name']],color=it['color'],opacity=it['opacity'],ambient=.35,specular=.2)
    line(plot,[(x-40,y),(x+20,y)],'#7951c6',.22)
    if k==0:
        plot.add_text('TEM-200 | low carrier and upward RF connector',position='upper_left',font_size=15,color='#203b4a')
        plot.add_text('Carrier: 6.5 mm\nDrawing window datum: 6.2 mm (provisional)\nNominal axis: 12.7 mm',position='lower_left',font_size=12,color='#4d6170')
        plot.camera_position=[(x-85,y-95,60),(x,y-5,10),(0,0,1)]
    else:
        plot.add_text('Edge L bracket | fiber connector faces outside',position='upper_left',font_size=15,color='#203b4a')
        plot.add_text('6 mm upright / 4 mm foot\nFour factory flange-hole axes\nFinal threads and fasteners pending',position='lower_left',font_size=12,color='#4d6170')
        plot.camera_position=[(x+85,y-90,60),(x-8,y,10),(0,0,1)]
    plot.enable_parallel_projection();plot.camera.parallel_scale=50
plot.screenshot(str(CAD/'EIT_mounting_details.png'));plot.close()

fig,ax=plt.subplots(figsize=(12,9),layout='constrained');fig.patch.set_facecolor('#f4f6f8');ax.set_facecolor('#f4f6f8')
ax.add_patch(Rectangle((0,0),W,DEPTH,facecolor='white',edgecolor='#a4b3bd',lw=1.3))
ax.plot([W,65,65],[415,415,45],color='#617c9c',lw=1.5)
for c,y in ROWS.items():
    g=d['channels'][c];oy=g['output_y_mm'];col=COL[c]
    ax.plot([65,g['mirror_x_mm']],[y,y],color=col,lw=1.4)
    ax.plot([g['focus_x_mm'],145,145,W],[y,y,oy,oy],color=col,lw=1.4)
    ax.text(250,y+28,f'{c}  |  TEM-200 double pass',ha='center',fontsize=10,color=col)
    ax.text(260,y-25,f'waist {json.loads((ROOT/"analysis/gaussian_results.json").read_text())["nominal"][c]["AOM_forward_diameter_um"]:.1f} um',ha='center',fontsize=9,color='#5a6570')
for it in m['instances']:
    if it['part'] not in ['POLARIS-K05S1','RSP05','BSH05','LMR05'] and not it['part'].endswith(('_TEM200','_APERTURE')):continue
    x0,y0,z0,x1,y1,z1=it['world_bbox_mm'];color='#d8a456' if 'AOM-' in it['group'] else '#8090a1'
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,facecolor=color,edgecolor='white',lw=.6,alpha=.82))
for p in m['ports']:
    x,y,z=p['optical_reference_mm'];ax.add_patch(Rectangle((W-30,y-18),31.127,36,facecolor='#e5c797',edgecolor='#ac8c60',lw=.7))
    ax.add_patch(Rectangle((W+1.1,y-14.3),18,28.6,facecolor='#445569',edgecolor='none'))
    ax.text(W+27,y,p['reference'],fontsize=10,va='center',color='#263c4b')
ax.add_patch(Rectangle((55,25),20,20,facecolor='#303943'));ax.text(65,15,'residual dump',ha='center',fontsize=8)
ax.set_aspect('equal');ax.set_xlim(-10,555);ax.set_ylim(-5,465);ax.spines[['top','right']].set_visible(False)
ax.set_xlabel('x (mm)');ax.set_ylabel('y (mm)');ax.set_title('397 nm EIT | three independent double passes, four ports on one edge',loc='left',fontsize=15,pad=15)
fig.savefig(CAD/'EIT_layout_plan.png',dpi=175);fig.savefig(CAD/'EIT_layout_plan.svg');plt.close(fig)
print('EIT static views, interactive HTML, Gaussian overlay and GLB exported')
