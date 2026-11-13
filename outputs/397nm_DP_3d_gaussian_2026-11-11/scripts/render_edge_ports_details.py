from pathlib import Path
import json
import numpy as np
import pyvista as pv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from edge_ports_config import PORT_ROWS

ROOT=Path(__file__).resolve().parents[1];CAD=ROOT/'cad_edge_ports_v3'
man=json.loads((CAD/'assembly_manifest.json').read_text())
pv.OFF_SCREEN=True;meshes={}
for it in man['instances']:
    a=np.load(ROOT/'mesh_cache_edge_ports_v3'/(it['part']+'.npz'))
    v=a['vertices'];f=a['faces'];t=np.array(it['transform_mm'])
    world=v@t[:3,:3].T+t[:3,3]
    meshes[it['name']]=pv.PolyData(world,np.column_stack([np.full(len(f),3),f]).ravel())
plate=meshes['Baseplate / direct mounting and pockets']

plot=pv.Plotter(off_screen=True,shape=(1,2),window_size=(1900,900),border=False)
for k,view in enumerate(['inside','outside']):
    plot.subplot(0,k);plot.set_background('#eef2f4')
    local=plate.clip_box([548,602,150,220,-13,1],invert=False)
    plot.add_mesh(local,color='#c1cdd2',ambient=.35)
    for it in man['instances']:
        if it['group']=='D FIBER':plot.add_mesh(meshes[it['name']],color=it['color'],ambient=.35,specular=.2)
    plot.add_mesh(pv.Line([548,185,12.7],[600,185,12.7]),color='#7650bd',line_width=3)
    plot.add_text('L bracket | '+('view from board interior' if k==0 else 'fiber connector faces outside'),
                  position='upper_left',font_size=17,color='#1f3644')
    plot.add_text('6 mm upright + 4 mm foot\nFactory 4-hole mounting pattern\nOptical axis: 12.7 mm above plate',
                  position='lower_left',font_size=13,color='#425866')
    if k==0:plot.camera_position=[(510,115,60),(585,185,10),(0,0,1)]
    else:plot.camera_position=[(680,120,50),(590,185,10),(0,0,1)]
    plot.enable_parallel_projection();plot.camera.parallel_scale=48
plot.screenshot(str(CAD/'edge_L_bracket_detail.png'));plot.close()

# A legible plan view with the exact new port rows and selected component
# envelopes; the full factory geometry remains in the STEP and 3D previews.
fig,ax=plt.subplots(figsize=(12.5,8),layout='constrained')
fig.patch.set_facecolor('#f3f5f7');ax.set_facecolor('#f3f5f7')
ax.add_patch(Rectangle((0,0),600,450,facecolor='white',edgecolor='#acb9c2',lw=1.4))
routes=[('#7051bc',[(600,345),(265,345),(190,345),(90,345),(90,245),(210,245)]),
 ('#1b9c91',[(90,245),(90,100),(210,100)]),
 ('#397cb9',[(190,345),(190,425),(600,425)]),
 ('#ad6992',[(265,345),(265,385),(600,385)]),
 ('#7051bc',[(210,245),(155,245),(155,185),(600,185)]),
 ('#1b9c91',[(210,100),(155,100),(155,40),(600,40)])]
for col,points in routes:
    a=np.array(points);ax.plot(a[:,0],a[:,1],color=col,lw=1.5,zorder=2)
for it in man['instances']:
    if it['group'] in ['board','board_foot'] or it['group'] in PORT_ROWS:continue
    if it['part'] not in ['POLARIS-K05S1','RSP05','BSH05','LMR05','TEM110_housing_reconstructed','ELL15','P_SELECTOR_LOW_CONCEPT']:continue
    x0,y0,z0,x1,y1,z1=it['world_bbox_mm']
    color='#d7a556' if it['group'].startswith('AOM') else '#738396'
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,facecolor=color,edgecolor='white',lw=.5,alpha=.8,zorder=3))
for y,last,c in [(245,566.187975,'#7051bc'),(100,518.535442,'#1b9c91')]:
    ax.plot([210,last],[y,y],color=c,lw=1.5)
    ax.text(345,y+24,'Doppler double pass' if y==245 else 'Pumping double pass',fontsize=11,color='#243847')
labels={'P FIBER':'Pumping OUT','D FIBER':'Doppler OUT','FIBER INPUT':'Fiber IN','WM OUT':'Wavemeter OUT','EIT PM OUT':'EIT PM OUT'}
for ref,y in PORT_ROWS.items():
    ax.add_patch(Rectangle((570,y-18),31.127,36,facecolor='#e5c797',edgecolor='#a18050',lw=.9,zorder=4))
    ax.add_patch(Rectangle((601.1,y-14.3),18,28.6,facecolor='#445569',edgecolor='none',zorder=5))
    ax.text(632,y,labels[ref],va='center',fontsize=10,color='#243847')
ax.annotate('All fiber connectors face outward',xy=(618,318),xytext=(445,297),
            fontsize=10,color='#5b6470',arrowprops={'arrowstyle':'->','color':'#7f8d95'})
ax.set_aspect('equal');ax.set_xlim(-15,755);ax.set_ylim(-15,470)
ax.set_title('397 nm D/P board | all five fiber interfaces on the same edge',loc='left',fontsize=16,pad=15)
ax.set_xlabel('x (mm)');ax.set_ylabel('y (mm)');ax.spines[['top','right']].set_visible(False)
fig.savefig(CAD/'edge_ports_plan.png',dpi=175);fig.savefig(CAD/'edge_ports_plan.svg');plt.close(fig)
print('L bracket and port-plan views rendered')
