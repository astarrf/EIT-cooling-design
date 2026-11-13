"""Five FiberPorts on the x=600 edge, with outward-facing fiber connectors.

Positions are nominal mechanical aperture references, not certified internal
principal planes. The physical optical core remains at the V2 positions.
"""
import copy
import numpy as np
from gaussian_model import run as base_run

PORT_ROWS={'P FIBER':40.,'D FIBER':185.,'FIBER INPUT':345.,'WM OUT':385.,'EIT PM OUT':425.}
MOVED_GROUPS=set(PORT_ROWS)|{'M-EIT','H-EIT-OUT','Q-EIT-OUT','M-WM'}
INPUT_EXTRA=300.
OUTPUT_EXTRA=295.

def run(channel,**kwargs):
    return base_run(channel,input_extra_mm=INPUT_EXTRA,output_extra_mm=OUTPUT_EXTRA,**kwargs)

def configure(b):
    b.C=copy.deepcopy(b.C)
    for ref,y in PORT_ROWS.items():
        if ref in b.C:b.C[ref].update(x_mm=600.,y_mm=y)
    b.C['M-WM'].update(y_mm=385.)
    b.C['H-EIT-OUT'].update(x_mm=235.)
    b.C['Q-EIT-OUT'].update(x_mm=280.)
    b.INPUT_POSITION=(600.,345.)
    b.INPUT_EMIT=(-1,0,0)
    b.FIBER_EMIT_OVERRIDES={name:[-1,0,0] for name in PORT_ROWS}
    b.MIRROR_DIR_OVERRIDES={'M-EIT':[-1,1,0]}
    b.WAVE_DIRECTION_OVERRIDES={'H-EIT-OUT':[1,0,0],'Q-EIT-OUT':[1,0,0]}
    b.run=run

    def fiberport(ref,p,emit):
        r=b.optical_frame([1,0,0])
        b.add(b.load('PAF2A-5A'),ref+' / PAF2A-5A',
              b.transform(r,[0,0,-12.049],p),'mount',ref,
              'Fiber connector faces +X, outside the x=600 board edge. '
              'Mounting flange bolts directly to a custom L bracket. '
              'Mechanical exit aperture is an optical reference proxy; H1/H2 remain unknown.')
    b.fiberport=fiberport

    old_beams=b.beam_segments
    def beams():
        paths=[('Input','#7051bc',[(600,345),(265,345),(190,345),(90,345),(90,245)]),
          ('P feed','#1b9c91',[(90,245),(90,100),(155,100),(210,100)]),
          ('D feed','#7051bc',[(90,245),(155,245),(210,245)]),
          ('EIT link','#397cb9',[(190,345),(190,425),(235,425),(280,425),(600,425)]),
          ('Wavemeter','#ad6992',[(265,345),(265,385),(600,385)]),
          ('D return output','#7051bc',[(210,245),(155,245),(155,185),(600,185)]),
          ('P return output','#1b9c91',[(210,100),(155,100),(155,40),(600,40)])]
        for name,col,path in paths:
            yield name,col,np.array([[x,y,b.H] for x,y in path]),.35
        for item in old_beams():
            if '+1 chief ray' in item[0]:yield item
    b.beam_segments=beams

def make_brackets(b,box,cut,fuse,cylinder,custom,pocket,hole):
    records=[]
    for ref,y in PORT_ROWS.items():
        # Native PAF mounting plane: Z=-10.922; aperture proxy Z=-12.049.
        # Four axes extracted from the manufacturer's STEP (matches drawing).
        face=601.127;back=face-6
        upright=box([back,y-18,-8],[6,36,42])
        foot=box([570,y-18,0],[face-570,36,4])
        bracket=fuse(upright,foot)
        bracket=cut(bracket,cylinder([back-.1,y,12.7],[1,0,0],13.5,6.2))
        mount_points=[]
        for dy in [-8.3312,8.3312]:
            for dz in [-14.430062,14.430062]:
                p=[face,y+dy,12.7+dz];mount_points.append(p)
                bracket=cut(bracket,cylinder([back-.1,p[1],p[2]],[1,0,0],.9,6.2))
        foot_points=[]
        for dy in [-12,12]:
            xx=579.;yy=y+dy;foot_points.append([xx,yy])
            bracket=cut(bracket,cylinder([xx,yy,-.1],[0,0,1],2.2,4.2))
            hole(ref+' L foot',xx,yy,-10,.1,1.65,
                 'M4 blind tapping-pilot concept below L-bracket foot; thread and engagement pending')
        custom('EDGE_L_'+ref.replace(' ','_'),bracket,ref+' / edge L bracket',ref,
          'Custom L bracket: 6 mm upright, 4 mm foot, 36 mm width. '
          'Four factory flange-hole axes reproduced; 1.8 mm pilot bores imply '
          'a proposed #2-56 interface, not finished threads. 27 mm central relief. '
          'Machining radii, clamping, torque and thermal stability not released.')
        pocket(ref+' edge relief',[back-.5,y-18.5,-8],[600.1,y+18.5,.1],
            'Open-edge relief for the low-axis vertical bracket and FiberPort lower flange')
        records.append({'reference':ref,'optical_reference_xyz_mm':[600.,y,12.7],
          'fiber_connector_direction':[1,0,0],'free_space_side':'toward board interior (-X)',
          'flange_face_x_mm':face,'bracket_upright_mm':[6,36,42],
          'bracket_foot_thickness_mm':4,'lower_z_mm':-8,
          'factory_mount_hole_axes_xyz_mm':mount_points,'base_fixing_xy_mm':foot_points,
          'mount_hole_evidence':'PAF2A-5A factory STEP cylinders: X=+/-8.3312, Y=+/-14.430062, bore radius 1.1811 mm',
          'status':'nominal geometric mounting concept, not manufacturing release'})
    return records
