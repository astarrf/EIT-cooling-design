"""Three-channel EIT board: surface-based Gaussian and affine-ray design.

All lengths are mm, lambda=397 nm, Q=q/n and rays=(height,n*angle).
The black-box FiberPort principal planes and AOM crystal remain assumptions.
"""
from pathlib import Path
import json,math,copy
import numpy as np
from scipy.optimize import brentq,minimize_scalar
from scipy.special import erf
from scipy.stats import ncx2

ROOT=Path(__file__).resolve().parents[1]
LAM=.000397;H=12.7;W=450.;DEPTH=450.;AOM_X=260.
ROWS={'E1':335.,'E2':220.,'E3':105.}
RF={c:180. for c in ROWS}
INPUT=(W,415.);BUS_X=65.;DP_X=145.
N=math.sqrt(1+sum(b*.397**2/(.397**2-a*a) for b,a in
     [(.6961663,.0684043),(.4079426,.1162414),(.8974794,9.896161)]))
LENS={'part':'LA4327-A','R_mm':1/.028977108084613158,'t_mm':2.39,'n':N,
      'diameter_mm':12.7,'clear_aperture_mm':11.43,
      'source':'sources/LA4327-A/ctn017529-s03.zmx',
      'CAD_source':'sources/LA4327-A/ctn017529-e0w.step'}
LENS['efl_397_mm']=LENS['R_mm']/(N-1)
F=LENS['efl_397_mm'];CT=LENS['t_mm']
PBS_D=12.7;PBS_N=1.530;WP_T=2.;WP_N=1.56
WP_REDUCTION=WP_T*(1-1/WP_N)

def T(d):return np.array([[1.,float(d)],[0.,1.]])
def S(p):return np.array([[1.,0.],[-float(p),1.]])
def apply(q,m):return (m[0,0]*q+m[0,1])/(m[1,0]*q+m[1,1])
def radius(q):return math.sqrt(-LAM/(math.pi*(1/q).imag))
def overlap(a,b):return float(4*a.imag*b.imag/abs(a-b.conjugate())**2)
def source(spacing=4.6,mfd_um=3.3,f=4.6):
    return apply(spacing+1j*math.pi*(mfd_um/2000)**2/LAM,S(1/f))
def lens_matrix(convex_first=True):
    glass=T(CT/N);power=S(1/F)
    return glass@power if convex_first else power@glass

def upstream(channel,focus_x):
    order=list(ROWS).index(channel)+1
    geometric=(INPUT[0]-BUS_X)+(INPUT[1]-ROWS[channel])+(focus_x-BUS_X)
    cubes=order+1;waves=order+1
    equivalent=geometric-CT/2-cubes*PBS_D*(1-1/PBS_N)-waves*WP_REDUCTION
    return {'geometric_to_lens_center_mm':geometric,'equivalent_to_lens_front_mm':equivalent,
            'PBS_count':cubes,'HWP_count':waves}

def q_aom(channel,focus_x,spacing=4.6,mfd_um=3.3,f=4.6):
    q=source(spacing,mfd_um,f)+upstream(channel,focus_x)['equivalent_to_lens_front_mm']
    return apply(q,lens_matrix(True))+(AOM_X-focus_x-CT/2)

def solve_focus(channel,spacing):
    return float(brentq(lambda x:q_aom(channel,x,spacing).real,AOM_X-95,AOM_X-55,xtol=1e-11))

def choose_design():
    def error(s):
        return max(abs(2000*radius(q_aom(c,solve_focus(c,s),s))/50-1) for c in ROWS)
    grid=np.linspace(4.57,4.63,181);k=int(np.argmin([error(s) for s in grid]))
    lo=grid[max(0,k-2)];hi=grid[min(len(grid)-1,k+2)]
    opt=minimize_scalar(error,bounds=(lo,hi),method='bounded',options={'xatol':1e-13})
    spacing=float(opt.x)
    # With QWP before the cat lens, the AOM is at the effective front focus.
    # Place the plane mirror at the emergent Gaussian waist behind the lens.
    cat=AOM_X+F-CT/N+CT/2+WP_REDUCTION
    mirror=cat+CT/2+F
    channels={}
    for c,y in ROWS.items():
        fx=solve_focus(c,spacing)
        channels[c]={'channel':c,'y_mm':y,'output_y_mm':y-60,'RF_MHz':RF[c],
          'focus_x_mm':fx,'AOM_x_mm':AOM_X,'QWP_x_mm':AOM_X+40,
          'cat_x_mm':cat,'selector_x_mm':cat+CT/2+30,'mirror_x_mm':mirror,
          'selector_radius_mm':.6,'selector_center_offset_mm':.020*RF[c]/200*F,
          'source_path':upstream(c,fx)}
    return {'version':'EIT independent board v1','board_dimensions_mm':[W,DEPTH,12.7],
       'optical_height_mm':H,'whole_board_feet_height_mm':15.,
       'input_from':'D/P V3 EIT PM OUT via a separate PM fiber',
       'input_reference_mm':[W,415.,H],'input_fiber_MFD_um':3.3,'input_collimator_EFL_mm':4.6,
       'input_fiber_spacing_model_mm':spacing,'input_spacing_change_um':(spacing-4.6)*1000,
       'max_waist_diameter_relative_error':float(error(spacing)),
       'channels':channels,'lens_prescription':LENS,
       'RF_status':'180 MHz geometric baseline in each arm; final transition and Zeeman calibration pending',
       'polarization_status':'E1/E2/E3 independent PM outputs; ion-side sigma/pi preparation is downstream and not established by the cat-eye QWPs',
       'power_split':'Three sequential adjustable HWP+PBS taps; ratios and power budget not specified',
       'manufacturing_ready':False}

class Prop:
    def __init__(self,q):self.q=q;self.ray=np.zeros(2);self.s=0.;self.points=[];self.marks={};self.matrix=np.eye(2)
    def transform(self,m):self.q=apply(self.q,m);self.ray=m@self.ray;self.matrix=m@self.matrix
    def travel(self,d,n=1.,label='air'):
        assert d>=-1e-8,(d,label)
        d=max(0.,d)
        for v in np.linspace(0,d,max(2,int(d/1.2)+1)):
            q=self.q+v/n;r=T(v/n)@self.ray
            self.points.append([self.s+v,2000*radius(q),float(r[0]),1000*float(r[1]),label])
        self.transform(T(d/n));self.s+=d
    def mark(self,key):
        self.marks[key]={'s_mm':self.s,'q_mm':[self.q.real,self.q.imag],
          'diameter_um':2000*radius(self.q),'ray_height_mm':float(self.ray[0]),
          'ray_angle_mrad':1000*float(self.ray[1])}
    def lens(self,convex_first):
        if convex_first:self.transform(S(1/F))
        self.travel(CT,N,'LA4327-A glass')
        if not convex_first:self.transform(S(1/F))

def run(channel,design=None,spacing=None,mfd_um=3.3,collimator_f=4.6,
        focus_shift_mm=0.,cat_shift_mm=0.,mirror_shift_mm=0.,crystal_reduction_mm=0.,rf_mhz=None,order=1):
    d=choose_design() if design is None else design;c=d['channels'][channel]
    if spacing is None:spacing=d['input_fiber_spacing_model_mm']
    fx=c['focus_x_mm']+focus_shift_mm;ax=c['AOM_x_mm'];cat=c['cat_x_mm']+cat_shift_mm
    qx=c['QWP_x_mm'];sel=c['selector_x_mm'];mirror=c['mirror_x_mm']+mirror_shift_mm
    rf=c['RF_MHz'] if rf_mhz is None else rf_mhz;alpha=.020*rf/200*order
    p=Prop(source(spacing,mfd_um,collimator_f))
    p.travel(upstream(channel,fx)['equivalent_to_lens_front_mm'],label='equivalent upstream path')
    p.mark('focus_front');p.lens(True);p.mark('focus_back')
    p.travel(ax-fx-CT/2-crystal_reduction_mm/2);p.mark('AOM_forward');qa=p.q
    p.ray[1]+=alpha;p.mark('AOM_after_kick');core_start=p.matrix.copy()
    events=[('wave',qx,WP_T),('cat',cat,CT),('selector',sel,0.)]
    x=ax
    for typ,center,t in sorted(events,key=lambda x:x[1]):
        travel=center-t/2-x-(crystal_reduction_mm/2 if x==ax else 0)
        p.travel(travel);p.mark(typ+'_forward_front')
        if typ=='wave':p.travel(t,WP_N,'QWP substrate')
        elif typ=='cat':p.lens(False)
        else:p.mark('selector_forward')
        x=center+t/2
    p.travel(mirror-x);p.mark('mirror');x=mirror
    for typ,center,t in sorted(events,key=lambda x:-x[1]):
        p.travel(x-center-t/2);p.mark(typ+'_return_front')
        if typ=='wave':p.travel(t,WP_N,'QWP return')
        elif typ=='cat':p.lens(True)
        else:p.mark('selector_return')
        x=center-t/2
    p.travel(x-ax-crystal_reduction_mm/2);p.mark('AOM_return_before_kick')
    core_matrix=p.matrix@np.linalg.inv(core_start)
    p.ray[1]+=alpha;p.mark('AOM_return');qreturn=p.q
    p.travel(ax-fx-CT/2-crystal_reduction_mm/2);p.lens(False);p.mark('focus_return')
    physical=(fx-CT/2-DP_X)+60+(W-DP_X)
    p.travel(physical-PBS_D*(1-1/PBS_N)-2*WP_REDUCTION,label='equivalent output path')
    p.mark('output_collimator');qout=p.q
    qfiber=apply(qout,S(1/collimator_f));zf=math.pi*(mfd_um/2000)**2/LAM;best=-qfiber.real
    m=p.marks['selector_forward'];ws=m['diameter_um']/2000
    center=c['selector_center_offset_mm'];d1=abs(m['ray_height_mm']-center)
    r=c['selector_radius_mm']
    t1=float(ncx2.cdf(4*r*r/ws**2,2,4*d1*d1/ws**2))
    t0=float(ncx2.cdf(4*r*r/ws**2,2,4*center**2/ws**2))
    result={'channel':channel,'RF_MHz':rf,'output_offset_MHz':-240+2*rf*order,
      'AOM_forward_diameter_um':2000*radius(qa),'AOM_return_diameter_um':2000*radius(qreturn),
      'forward_waist_minus_AOM_mm':-qa.real,'forward_waist_diameter_um':2000*math.sqrt(LAM*qa.imag/math.pi),
      'active_aperture_0p1mm_strip_transmission':float(erf(math.sqrt(2)*.05/radius(qa))),
      'selector_first_order_separation_mm':m['ray_height_mm'],'selector_beam_diameter_mm':2*ws,
      'selector_aperture_diameter_mm':2*r,'selector_first_order_fraction':t1,'selector_zero_order_leakage_fraction':t0,
      'coaxial_output_overlap_nominal_fiber_spacing':overlap(qfiber+collimator_f,1j*zf),
      'coaxial_output_overlap_after_independent_axial_refocus':overlap(qfiber+best,1j*zf),
      'best_output_fiber_spacing_mm':best,'output_beam_diameter_mm':2*radius(qout),
      'output_chief_offset_mm':float(p.ray[0]),'output_chief_angle_mrad':1000*float(p.ray[1]),
      'roundtrip_core_ABCD':core_matrix.tolist(),'ABCD_determinant':float(np.linalg.det(p.matrix)),
      'marks':p.marks}
    return result,p.points

def main():
    d=choose_design();results={c:run(c,d)[0] for c in ROWS}
    (ROOT/'design_inputs.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    report={'model':'397 nm thick-lens paraxial Gaussian and affine-ray design','design':d,
      'nominal':results,'assumptions':[
        'M2=1 and MFD=3.3 um for the new input PM fiber and modeled output fibers; wavelength-specific actual cable MFD is not verified.',
        'FiberPort EFL=4.6 mm black box at 397 nm. Principal planes, internal prescription and mechanical knob calibration unknown.',
        'LA4327-A prescription is from manufacturer Zemax: silica, actual curvature and thickness. Focus convex face points upstream; cat lens plane face points to AOM.',
        'PBS:12.7 mm,n=1.530; waveplates:2 mm,n=1.56; exact 397 nm parts not selected.',
        'AOM model is a zero-thickness angular/frequency plane; internal crystal and true interaction datum unknown. 20 mrad separation at 200 MHz is scaled linearly for geometry only.',
        '50 um waist target interprets the vendor beam diameter as intensity 1/e2 diameter; vendor definition is not specified.',
        'Input axial setting and lens positions are model design choices. Exact zero waist offset and ideal retracing are imposed nominal conditions, not measured performance.',
        'Mode overlaps are coaxial lossless ceilings. Aperture transmission excludes AOM diffraction, polarization, coating, aberration, wavefront and alignment losses.',
        'Three labels E1/E2/E3 retain independent RF and PM outputs; ion-side polarization and final RF values are pending.'
      ]}
    checks={}
    for c,r in results.items():
        assert abs(r['forward_waist_minus_AOM_mm'])<1e-7
        err=float(np.max(np.abs(np.array(r['roundtrip_core_ABCD'])+np.eye(2))))
        assert err<1e-8
        assert abs(r['output_chief_offset_mm'])<1e-8
        assert abs(r['output_chief_angle_mrad'])<1e-8
        checks[c]={'waist_at_reference_error_mm':abs(r['forward_waist_minus_AOM_mm']),
                   'cat_eye_minus_identity_matrix_error':err,
                   'roundtrip_diameter_error_um':abs(r['AOM_return_diameter_um']-r['AOM_forward_diameter_um'])}
    report['verification']=checks
    (ROOT/'analysis/gaussian_results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'spacing_change_um':d['input_spacing_change_um'],'lens_397_efl':F,
      'channels':{c:{'geometry':d['channels'][c],**{k:r[k] for k in ['AOM_forward_diameter_um',
       'forward_waist_minus_AOM_mm','selector_first_order_separation_mm','selector_first_order_fraction',
       'selector_zero_order_leakage_fraction','coaxial_output_overlap_after_independent_axial_refocus']}} for c,r in results.items()},'checks':checks},indent=2))

if __name__=='__main__':main()
