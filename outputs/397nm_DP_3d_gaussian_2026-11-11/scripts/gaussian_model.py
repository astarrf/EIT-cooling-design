"""Reproducible 397 nm, fixed-coordinate, surface-based paraxial calculation.

Coordinates are mm; reduced rays are (height, n*angle), Q=q/n. Circular M2=1.
Factory STEP files describe mechanics, not optical prescriptions. This model
uses the independently documented lens prescriptions and explicit assumptions.
"""
from pathlib import Path
import json, math, hashlib
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import erf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'analysis'; DATA.mkdir(exist_ok=True)
LAM=0.000397
H=49.8
C={x['ref']:x for x in json.loads((ROOT/'sources/baseline_components.json').read_text())}

def silica(wavelength_um=.397):
    l2=wavelength_um**2
    return math.sqrt(1+sum(b*l2/(l2-c*c) for b,c in zip(
        [.6961663,.4079426,.8974794],[.0684043,.1162414,9.896161])))

N=silica()
LENSES={
 'focus':dict(part='Edmund 11-675',R_mm=68.85,t_mm=1.50,n=N,diameter_mm=12.7,clear_mm=11.43,convex_first=True,
     provenance='Reconstruction from official product specification; no vendor STEP acquired'),
 'D':dict(part='Thorlabs LA4600-A',R_mm=1/.021734405564007825,t_mm=2.24,n=N,diameter_mm=12.7,clear_mm=11.43,convex_first=False,
     provenance='Factory Zemax ctn017531-s03.zmx, lens reversed: plane toward AOM'),
 'P':dict(part='Thorlabs LA4327-A',R_mm=1/.028977108084613158,t_mm=2.39,n=N,diameter_mm=12.7,clear_mm=11.43,convex_first=False,
     provenance='Factory Zemax prescription, lens reversed: plane toward AOM'),
}
for l in LENSES.values(): l['efl_397_mm']=l['R_mm']/(l['n']-1)

def T(d): return np.array([[1.,d],[0.,1.]])
def S(power): return np.array([[1.,0.],[-power,1.]])
def apply(q,m): return (m[0,0]*q+m[0,1])/(m[1,0]*q+m[1,1])
def radius(q): return math.sqrt(-LAM/(math.pi*(1/q).imag))
def overlap(q1,q2): return float(4*q1.imag*q2.imag/abs(q1-q2.conjugate())**2)
def source(f=4.6,mfd_um=3.3,spacing=None):
    z=math.pi*(mfd_um/2000)**2/LAM
    s=f if spacing is None else spacing
    return apply(s+1j*z,S(1/f))
def lens_matrix(l,reverse=False):
    surf=S((l['n']-1)/l['R_mm']); trans=T(l['t_mm']/l['n'])
    convex_first=l['convex_first'] != reverse
    return trans@surf if convex_first else surf@trans

class Propagator:
    def __init__(self,q,ray=None):
        self.q=q; self.ray=np.array([0.,0.]) if ray is None else np.array(ray,dtype=float)
        self.s=0.;self.points=[];self.marks={};self.matrix=np.eye(2)
    def transform(self,m):
        self.q=apply(self.q,m);self.ray=m@self.ray;self.matrix=m@self.matrix
    def mark(self,name):
        self.marks[name]={'s_mm':self.s,'q_real_mm':self.q.real,'q_imag_mm':self.q.imag,
          'diameter_um':2e3*radius(self.q),'ray_height_mm':self.ray[0],'ray_angle_mrad':1e3*self.ray[1]}
    def travel(self,d,n=1.,label='air'):
        if d < -1e-8: raise ValueError(('negative physical propagation',d,label))
        d=max(d,0.)
        for v in np.linspace(0,d,max(2,int(d/1.2)+1)):
            q=self.q+v/n; ray=T(v/n)@self.ray
            self.points.append([self.s+v,2e3*radius(q),float(ray[0]),float(ray[1]*1e3),label])
        self.transform(T(d/n));self.s+=d
    def lens(self,l,reverse=False):
        surf=S((l['n']-1)/l['R_mm'])
        if l['convex_first'] != reverse: self.transform(surf)
        self.travel(l['t_mm'],l['n'],l['part'])
        if not (l['convex_first'] != reverse): self.transform(surf)

def run(channel, f=4.6,mfd_um=3.3,spacing=None,pbs_mm=12.7,pbs_n=1.530,
        wave_mm=2.,wave_n=1.56,crystal_reduction_mm=0.,order=1,mirror_tilt_mrad=0.,
        input_extra_mm=0.,output_extra_mm=0.):
    # A positive crystal_reduction removes that much equivalent air length per
    # pass, split symmetrically about the unknown acoustic interaction plane.
    # The physical AOM center and package remain fixed. It is a sensitivity,
    # not a claim about the undocumented Brimrose crystal.
    p=Propagator(source(f,mfd_um,spacing))
    path=(430. if channel=='D' else 575.)+input_extra_mm
    foc=LENSES['focus'];cat=LENSES[channel]
    # Three 12.7 mm cubes and three 2 mm waveplates before the focusing lens.
    # WM pick-off is an ideal zero-thickness plane until its optic is selected.
    equivalent=path-foc['t_mm']/2-3*pbs_mm*(1-1/pbs_n)-3*wave_mm*(1-1/wave_n)
    p.travel(equivalent,label='equivalent upstream path')
    p.mark('focus_front');p.lens(foc);p.mark('focus_back')
    a=C['AOM-'+channel]['x_mm'];catx=C['CAT-'+channel]['x_mm'];ret=C['RET-'+channel]['x_mm']
    qx=C['Q-'+channel]['x_mm'];sel=C['ELL15' if channel=='D' else 'SEL-P']['x_mm']
    # Local core x and physical path are tracked separately; removed glass
    # propagation is never interpreted as a mechanical displacement.
    p.travel(a-(210+foc['t_mm']/2)-crystal_reduction_mm/2)
    p.mark('AOM_forward');q_a=p.q
    alpha=0.012*({'D':115,'P':120}[channel]/110)*order
    p.ray[1]+=alpha
    events=[('cat',catx,cat['t_mm']),('wave',qx,wave_mm),('selector',sel,0)]
    x=a
    for typ,center,t in sorted(events,key=lambda e:e[1]):
        d=center-t/2-x
        if x==a: d-=crystal_reduction_mm/2
        p.travel(d);p.mark(typ+'_forward_front')
        if typ=='cat': p.lens(cat)
        elif typ=='wave': p.travel(t,wave_n,'QWP assumed substrate')
        else: p.mark('selector_forward')
        x=center+t/2
    p.travel(ret-x);p.mark('mirror')
    p.ray[1]-=2*mirror_tilt_mrad/1000
    for typ,center,t in sorted(events,key=lambda e:-e[1]):
        p.travel(ret-(center+t/2));p.mark(typ+'_return_front')
        if typ=='cat': p.lens(cat,True)
        elif typ=='wave': p.travel(t,wave_n,'QWP assumed substrate return')
        else: p.mark('selector_return')
        ret=center-t/2
    p.travel(ret-a-crystal_reduction_mm/2);p.mark('AOM_return_before_kick')
    p.ray[1]+=alpha;p.mark('AOM_return')
    p.travel(a-(210+foc['t_mm']/2)-crystal_reduction_mm/2)
    p.lens(foc,True);p.mark('focus_return')
    # Focusing front -> PBS at 155 -> output mirror 60 mm -> output fiber 150 mm.
    d=(210-foc['t_mm']/2-155)+60+150+output_extra_mm-pbs_mm*(1-1/pbs_n)-2*wave_mm*(1-1/wave_n)
    p.travel(d,label='equivalent output path');p.mark('fiber_input')
    target=-source(f,mfd_um,spacing).conjugate()
    q_after=apply(p.q,S(1/f))
    fiber_z=math.pi*(mfd_um/2000)**2/LAM
    best_z=-q_after.real
    s=f if spacing is None else spacing
    result={'channel':channel,'source_f_mm':f,'fiber_MFD_um':mfd_um,'fiber_to_collimator_H1_mm':s,
      'input_path_change_mm':input_extra_mm,'output_path_change_mm':output_extra_mm,
      'source_q_mm':[source(f,mfd_um,spacing).real,source(f,mfd_um,spacing).imag],
      'AOM_forward_diameter_um':2e3*radius(q_a),
      'waist_diameter_um':2e3*math.sqrt(LAM*q_a.imag/math.pi),
      'waist_minus_AOM_mm':-q_a.real,'waist_x_mm':a-q_a.real,
      'AOM_return_diameter_um':p.marks['AOM_return']['diameter_um'],
      'forward_aperture_0p3mm_strip_fraction':float(erf(math.sqrt(2)*.15/radius(q_a))),
      'coaxial_mode_overlap_at_fiber_lens':overlap(p.q,target),
      'coaxial_overlap_fiber_fixed_f_distance':overlap(q_after+f,1j*fiber_z),
      'coaxial_overlap_after_independent_axial_refocus':overlap(q_after+best_z,1j*fiber_z),
      'best_output_fiber_distance_from_H2_mm':best_z,
      'output_fiber_waist_diameter_um':2e3*math.sqrt(LAM*q_after.imag/math.pi),
      'output_chief_offset_mm':float(p.ray[0]),'output_chief_angle_mrad':float(1000*p.ray[1]),
      'first_order_separation_at_selector_mm':p.marks['selector_forward']['ray_height_mm'],
      'mirror_spot_offset_mm':p.marks['mirror']['ray_height_mm'],
      'RF_MHz':{'D':115,'P':120}[channel],
      'frequency_offset_from_resonance_MHz':-240+2*{'D':115,'P':120}[channel]*order,
      'marks':p.marks,'ABCD_determinant':float(np.linalg.det(p.matrix))}
    return result,p.points

def main():
    nominal={c:run(c)[0] for c in 'DP'}
    opt=minimize_scalar(lambda s:sum(run(c,spacing=s)[0]['waist_minus_AOM_mm']**2 for c in 'DP'),
                        bounds=(4.56,4.64),method='bounded',options={'xatol':1e-12})
    optimized={c:run(c,spacing=float(opt.x))[0] for c in 'DP'}
    cases=[]
    for key,vals in [('fiber_MFD_um',[3.,3.3,3.6]),('collimator_EFL_mm',[4.508,4.6,4.692]),
                     ('AOM_equivalent_air_reduction_mm',[0.,2.,5.,10.]),('waveplate_thickness_mm',[0.,2.,4.]),
                     ('PBS_side_mm',[10.,12.7])]:
        for v in vals:
            args={'fiber_MFD_um':{'mfd_um':v},'collimator_EFL_mm':{'f':v},
                  'AOM_equivalent_air_reduction_mm':{'crystal_reduction_mm':v},
                  'waveplate_thickness_mm':{'wave_mm':v},'PBS_side_mm':{'pbs_mm':v}}[key]
            for c in 'DP':
                r,_=run(c,**args);cases.append({'varied':key,'value':v,**{k:r[k] for k in
                    ['channel','AOM_forward_diameter_um','waist_minus_AOM_mm','AOM_return_diameter_um','coaxial_overlap_after_independent_axial_refocus']}})
    # Meaningful invariants: diffraction-limited collimator closed form,
    # reciprocity of lens power, overlap conservation through lossless optics.
    q0=source(); closed=4.6**2/(math.pi*(.0033/2)**2/LAM)
    check={'source_q_closed_form_error_mm':abs(q0-(-4.6+1j*closed)),
           'lens_determinants':{k:float(np.linalg.det(lens_matrix(l))) for k,l in LENSES.items()},
           'overlap_invariance_error':abs(overlap(10+30j,20+40j)-overlap(apply(10+30j,lens_matrix(LENSES['focus'])),apply(20+40j,lens_matrix(LENSES['focus'])))),
           'max_chain_determinant_error':max(abs(v['ABCD_determinant']-1) for v in nominal.values()),
           'baseline_sha256':hashlib.sha256((ROOT/'sources/baseline.optiverse.json').read_bytes()).hexdigest()}
    assert check['source_q_closed_form_error_mm']<1e-7
    assert check['overlap_invariance_error']<1e-12
    assert check['max_chain_determinant_error']<1e-9
    report={'model':'Surface-based paraxial Gaussian + affine chief rays, fixed component coordinates',
      'wavelength_nm':397,'M_squared':1,'coordinate_height_mm':H,'diameter_convention':'intensity 1/e^2',
      'lens_prescriptions':LENSES,'nominal':nominal,'common_input_axial_focus_trial':{
       'fiber_to_collimator_H1_mm':float(opt.x),'change_from_nominal_um':float((opt.x-4.6)*1000),
       'status':'Optical trial only; unknown FiberPort internal principal planes prevent a screw-position prescription',
       'channels':optimized},'sensitivities':cases,'verification':check,
      'assumptions':[
       'Common input fiber MFD=3.3 um is user-reported; wavelength-specific cable specification unverified.',
       'PAF2A-5A uses its 4.6 mm catalog EFL as a black box at 397 nm; internal H-LAK54 prescription and principal planes unavailable. +/-2% is a sensitivity, not a vendor tolerance.',
       'Input collimator optical reference remains at (300,345,49.8) mm; laser and launch coupler are upstream/outside this board in this derivative.',
       'PBS are assumed 12.7 mm, n=1.530 and waveplate substrates 2 mm, n=1.56. Exact 397 nm parts are not selected. No extinction or throughput claim.',
       'WM sampler is zero-thickness; its oblique-plate astigmatism is omitted pending selection.',
       'No Brimrose internal crystal prescription; nominal AOM is a zero-thickness angular/frequency plane. 0-10 mm equivalent air-path reduction is an explicit sensitivity.',
       'AOM deflection scales the supplied 12 mrad at 110 MHz linearly to 115/120 MHz. No diffraction efficiency calculation or guaranteed RF tuning range.',
       'Flat mirrors keep their baseline reference surfaces; their tilt is zero in the nominal trace. Mirror rotations can be aligned later without changing their centers.',
       'Forward focus lens convex face faces input. Cat lens plane face faces AOM; lens center-thickness midpoints equal baseline positions.',
       'Output MFD is provisionally also 3.3 um; overlap numbers are coaxial mode-overlap ceilings, excluding chief-ray misalignment, polarization, clipping and losses.',
       'ABCD is paraxial and circular; STEP meshes are not used as a finite-element electromagnetic model. Aberration, M2, thermal lensing, coherence, acoustic field, coating phase and manufacturing errors omitted.'
      ]}
    (DATA/'gaussian_results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(2,2,figsize=(13,8.2),layout='constrained')
    for i,c in enumerate('DP'):
        for label,kwargs,style in [('Catalog collimation',{},'-'),('Input axial-focus trial',{'spacing':float(opt.x)},'--')]:
            r,pts=run(c,**kwargs);a=np.array([p[:4] for p in pts],float)
            axes[i,0].plot(a[:,0],a[:,1],style,lw=1.6,label=label)
            for name,col in [('AOM_forward','#e26832'),('mirror','#777'),('AOM_return','#e26832')]:
                s=r['marks'][name]['s_mm']; axes[i,0].axvline(s,color=col,lw=.7,alpha=.45)
        axes[i,0].set(title=f'{c}: forward + return Gaussian envelope',xlabel='Cumulative reduced-path coordinate (mm)',ylabel='1/e2 diameter (um)')
        axes[i,0].legend(loc='upper left',fontsize=8);axes[i,0].grid(alpha=.2)
        for order,col,label in [(0,'#929aa5','0/0 rescue'),(1,'#6756cb','+1/+1 cooling')]:
            r,pts=run(c,order=order);a=np.array([p[:4] for p in pts],float)
            axes[i,1].plot(a[:,0],a[:,2],color=col,label=label)
        axes[i,1].set(title=f'{c}: chief ray with baseline mirror orientation',xlabel='Cumulative reduced-path coordinate (mm)',ylabel='Transverse offset (mm)')
        axes[i,1].legend(fontsize=8);axes[i,1].grid(alpha=.2)
    fig.suptitle('397 nm | Fixed D/P coordinates | Real lens surfaces + stated material assumptions',fontsize=14)
    fig.savefig(DATA/'gaussian_roundtrip.png',dpi=175);fig.savefig(DATA/'gaussian_roundtrip.svg');plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(11.5,4.2),layout='constrained')
    for c,col in [('D','#6554c0'),('P','#1b9c91')]:
        r,_=run(c);mark=r['marks']['AOM_forward'];q=mark['q_real_mm']+1j*mark['q_imag_mm'];x=np.linspace(-35,35,400)
        diam=[2e3*radius(q+v) for v in x]
        axs[0].plot(x,diam,color=col,label=f'{c}: catalog collimation')
        rr,_=run(c,spacing=float(opt.x));mm=rr['marks']['AOM_forward'];qq=mm['q_real_mm']+1j*mm['q_imag_mm']
        axs[0].plot(x,[2e3*radius(qq+v) for v in x],color=col,ls='--',label=f'{c}: axial-focus trial')
        vals=np.linspace(-35,35,150);ys=[run(c,spacing=4.6+v/1000)[0]['waist_minus_AOM_mm'] for v in vals]
        axs[1].plot(vals,ys,color=col,label=c)
    axs[0].axvline(0,color='black',lw=.8);axs[0].axhline(100,color='gray',lw=.7,ls=':')
    axs[0].set(xlabel='Position relative to AOM center (mm)',ylabel='1/e2 diameter (um)',title='Forward waist near the 0.3 mm active aperture')
    axs[1].axhline(0,color='black',lw=.8);axs[1].axvline((opt.x-4.6)*1000,color='gray',ls='--',lw=.8)
    axs[1].set(xlabel='Fiber-to-collimator spacing change (um)',ylabel='Waist position minus AOM (mm)',title='One common adjustable input collimator')
    for ax in axs: ax.legend(fontsize=8);ax.grid(alpha=.2)
    fig.savefig(DATA/'aom_waist_and_input_adjustment.png',dpi=175);fig.savefig(DATA/'aom_waist_and_input_adjustment.svg');plt.close(fig)
    for c in 'DP':
        r,pts=run(c);(DATA/f'{c}_sampled_propagation.json').write_text(json.dumps({'columns':['reduced_s_mm','diameter_um','height_mm','angle_mrad','segment'],'samples':pts},indent=1))
    print(json.dumps({'lenses':LENSES,'nominal':{c:{k:v for k,v in nominal[c].items() if k!='marks'} for c in 'DP'},'axial_trial_um':(opt.x-4.6)*1000,'trial':{c:{k:v for k,v in optimized[c].items() if k in ['AOM_forward_diameter_um','waist_minus_AOM_mm','AOM_return_diameter_um']} for c in 'DP'},'checks':check},indent=2))

if __name__=='__main__':main()
