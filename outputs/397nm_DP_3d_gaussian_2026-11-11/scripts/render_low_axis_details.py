from pathlib import Path
import json
import numpy as np
import pyvista as pv

ROOT=Path(__file__).resolve().parents[1];CAD=ROOT/'cad_low_axis_v2'
man=json.loads((CAD/'assembly_manifest.json').read_text())
design=json.loads((CAD/'low_axis_design.json').read_text())
pv.OFF_SCREEN=True
meshes={}
for item in man['instances']:
    a=np.load(ROOT/'mesh_cache_low_axis_v2'/(item['part']+'.npz'))
    v=a['vertices'];f=a['faces'];t=np.array(item['transform_mm'])
    world=v@t[:3,:3].T+t[:3,3]
    mesh=pv.PolyData(world,np.column_stack([np.full(len(f),3),f]).ravel())
    meshes[item['name']]=mesh
plate=meshes['Baseplate / direct mounting and pockets'].clean(tolerance=1e-7)

def edges(plot,mesh):
    e=mesh.extract_feature_edges(feature_angle=30,boundary_edges=True,non_manifold_edges=False,feature_edges=True,manifold_edges=False)
    plot.add_mesh(e,color='#627582',line_width=.8)
def group(plot,ref):
    for i in man['instances']:
        if i['group']==ref:
            plot.add_mesh(meshes[i['name']],color=i['color'],opacity=i['opacity'],ambient=.3,specular=.2)

plot=pv.Plotter(off_screen=True,shape=(1,3),window_size=(2100,780),border=False)
cases=[('RET-D',566.1879751241743,245.,'Mirror mount | direct on top',0.),
       ('L-D',210.,245.,'Lens holder | recessed seat',-3.302),
       ('FIBER INPUT',296.682,345.,'FiberPort | recessed seat',-7.62)]
for k,(ref,x,y,title,floor) in enumerate(cases):
    plot.subplot(0,k);plot.set_background('#eef2f4')
    # The plate alone is sectioned at the beam row; the mounted parts remain
    # complete so that their seating relationship is visible.
    section=plate.clip_closed_surface(normal=[0,1,0],origin=[0,y,0])
    local=section.clip_box([x-30,x+30,y-30,y+30,-13,1],invert=False)
    plot.add_mesh(local,color='#bdcbd1',ambient=.3);edges(plot,local);group(plot,ref)
    plot.add_mesh(pv.Line([x-28,y,12.7],[x+28,y,12.7]),color='#7951d0',line_width=3)
    plot.add_text(title,position='upper_left',font_size=13,color='#193744')
    plot.add_text(f'Axis: 12.7 mm above plate\nSeat: {floor:.3f} mm\nNo separate height block',position='lower_left',font_size=11,color='#405763')
    plot.camera_position=[(x+65,y-85,43),(x,y,5),(0,0,1)]
    plot.enable_parallel_projection();plot.camera.parallel_scale=37
plot.screenshot(str(CAD/'direct_mount_sections.png'));plot.close()

plot=pv.Plotter(off_screen=True,window_size=(1500,1000))
plot.set_background('#f0f3f5')
local=plate.clip_box([475,550,195,315,-13,1],invert=False)
plot.add_mesh(local,color='#bdcbd1',opacity=.35,ambient=.35);edges(plot,local)
group(plot,'ELL15')
plot.add_mesh(pv.Line([478,245,12.7],[548,245,12.7]),color='#8b6cc9',line_width=2)
floor=design['ELL15_bottom_z_mm'];plane=-27.7
plot.add_mesh(pv.Line([538,218,plane],[538,218,floor]),color='#db802c',line_width=4)
plot.add_mesh(pv.Line([477,200,plane],[547,200,plane]),color='#67767e',line_width=2)
plot.add_text('ELL15 | rolled 90 degrees, supported at two upper PCB holes',position='upper_left',font_size=16,color='#193744')
plot.add_text(f'Plate shown translucent\n15 mm whole-board feet\nNominal lower clearance: {floor-plane:.2f} mm\nCable channel is a provisional reserve',position='lower_left',font_size=12,color='#405763')
plot.camera_position=[(423,155,65),(513,253,8),(0,0,1)]
plot.enable_parallel_projection();plot.camera.parallel_scale=65
plot.screenshot(str(CAD/'ELL15_low_axis_detail.png'));plot.close()

plot=pv.Plotter(off_screen=True,window_size=(1700,1150))
plot.set_background('#eff3f5');plot.add_mesh(plate,color='#c5d0d4',ambient=.25);edges(plot,plate)
plot.add_text('Direct-mount baseplate | pockets, fixing concepts and iris window',position='upper_left',font_size=18,color='#193744')
plot.add_text('Nominal integration geometry only. Tool radii, threads and manufacturing tolerances are not released.',position='lower_left',font_size=11,color='#405763')
plot.camera_position=[(900,-700,740),(300,225,-5),(0,0,1)];plot.enable_parallel_projection();plot.camera.parallel_scale=335
plot.screenshot(str(CAD/'recessed_baseplate_only.png'));plot.close()
print('Detail renders completed')
