"""Sensitivity plots and independent physical checks for the EIT design."""
from pathlib import Path
import json,math
import numpy as np
from scipy.integrate import quad
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from eit_model import *

OUT=ROOT/'analysis';OUT.mkdir(exist_ok=True)
main()
d=json.loads((ROOT/'design_inputs.json').read_text())
report=json.loads((OUT/'gaussian_results.json').read_text())
sens=[]
for label,values,make_args in [
 ('input_fiber_spacing_change_um',[-3,-1,0,1,3],lambda v:{'spacing':d['input_fiber_spacing_model_mm']+v/1000}),
 ('fiber_MFD_um',[3.,3.3,3.6],lambda v:{'mfd_um':v}),
 ('collimator_focal_length_mm',[4.508,4.6,4.692],lambda v:{'collimator_f':v}),
 ('focus_lens_shift_mm',[-1,0,1],lambda v:{'focus_shift_mm':v}),
 ('cat_lens_shift_mm',[-1,0,1],lambda v:{'cat_shift_mm':v}),
 ('mirror_shift_mm',[-2,0,2],lambda v:{'mirror_shift_mm':v}),
 ('crystal_equivalent_air_reduction_mm',[0,1,2],lambda v:{'crystal_reduction_mm':v}),
 ('RF_MHz',[178,180,184],lambda v:{'rf_mhz':v})]:
    for value in values:
        for c in ROWS:
            r,_=run(c,d,**make_args(value));sens.append({'varied':label,'value':value,
                **{key:r[key] for key in ['channel','AOM_forward_diameter_um','AOM_return_diameter_um',
                'forward_waist_minus_AOM_mm','selector_first_order_fraction',
                'selector_zero_order_leakage_fraction','output_chief_offset_mm','output_chief_angle_mrad',
                'coaxial_output_overlap_after_independent_axial_refocus']}})
report['sensitivities']=sens

# Physical-surface paraxial refraction check independent of ABCD composition:
# use a small parallel ray on the sphere R at x=0 followed by a plane at CT.
# Exact vector Snell trace is evaluated at +/-1e-4 mm ray height.
def refract(direction,normal,n1,n2):
    normal=normal/np.linalg.norm(normal);direction=direction/np.linalg.norm(direction)
    if direction@normal>0:normal=-normal
    eta=n1/n2;cosi=-(normal@direction)
    return eta*direction+(eta*cosi-math.sqrt(1-eta*eta*(1-cosi*cosi)))*normal
errors=[]
for height in [-1e-4,1e-4]:
    R=LENS['R_mm'];x=R-math.sqrt(R*R-height*height)
    pos=np.array([x,height]);v=refract(np.array([1.,0.]),pos-np.array([R,0.]),1.,N)
    pos=pos+(CT-pos[0])/v[0]*v
    v=refract(v,np.array([-1.,0.]),N,1.)
    exact=np.array([pos[1],v[1]/v[0]])
    expected=lens_matrix(True)@np.array([height,0.])
    errors.append(float(np.max(np.abs(exact-expected))))
assert max(errors)<1e-10

# Check the circular stop integral against an independent x/y integration.
aperture_errors={}
for c,r in report['nominal'].items():
    w=r['selector_beam_diameter_mm']/2;a=.6;shift=r['selector_first_order_separation_mm']
    def transmission(offset):
        integrand=lambda x:math.sqrt(2/math.pi)/w*math.exp(-2*(x-offset)**2/w**2)*math.erf(math.sqrt(2)*math.sqrt(max(0,a*a-x*x))/w)
        return quad(integrand,-a,a,epsabs=1e-11,limit=200)[0]
    err=max(abs(transmission(0)-r['selector_first_order_fraction']),abs(transmission(shift)-r['selector_zero_order_leakage_fraction']))
    assert err<1e-9;aperture_errors[c]=err
report['independent_checks']={'small_ray_Snell_vs_ABCD_max_error':max(errors),
    'circular_aperture_quadrature_vs_ncx2_errors':aperture_errors,
    'scope':'Nominal geometric optics, not diffraction efficiency or real optomechanical calibration'}
(OUT/'gaussian_results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
colors={'E1':'#7051bc','E2':'#168d9b','E3':'#d2902f'}
fig,axs=plt.subplots(1,2,figsize=(12,4.6),layout='constrained')
for c,col in colors.items():
    r=report['nominal'][c];q=complex(*r['marks']['AOM_forward']['q_mm']);xx=np.linspace(-15,15,300)
    axs[0].plot(xx,[2000*radius(q+x) for x in xx],color=col,label=f'{c}: {r["AOM_forward_diameter_um"]:.2f} um')
    r,pts=run(c,d);a=np.array([row[:4] for row in pts]);axs[1].plot(a[:,0],a[:,1],color=col,label=c)
axs[0].axvline(0,color='black',lw=.7);axs[0].axhline(50,color='gray',lw=.8,ls=':')
axs[0].set(xlabel='Distance from nominal AOM interaction plane (mm)',ylabel='1/e2 diameter (um)',title='Forward waist positioned at each AOM')
axs[1].set(xlabel='Cumulative propagation coordinate (mm)',ylabel='1/e2 diameter (um)',title='Three full double-pass paths')
for ax in axs:ax.grid(alpha=.2);ax.legend(fontsize=9)
fig.savefig(OUT/'EIT_gaussian_roundtrip.png',dpi=175);fig.savefig(OUT/'EIT_gaussian_roundtrip.svg');plt.close(fig)

fig,axs=plt.subplots(1,2,figsize=(12,4.6),layout='constrained')
for c,col in colors.items():
    x=np.linspace(-5,5,81);y=[run(c,d,spacing=d['input_fiber_spacing_model_mm']+v/1000)[0]['forward_waist_minus_AOM_mm'] for v in x]
    axs[0].plot(x,y,color=col,label=c)
    vals=np.linspace(175,185,41);frac=[run(c,d,rf_mhz=f)[0]['selector_first_order_fraction']*100 for f in vals]
    axs[1].plot(vals,frac,color=col,label=c)
axs[0].axhline(0,color='black',lw=.7);axs[0].set(xlabel='Input fiber-to-lens spacing error (um)',ylabel='Waist minus AOM position (mm)',title='Sensitivity to the shared input collimator')
axs[1].set(xlabel='RF (MHz) - geometric trial, efficiency unknown',ylabel='Ideal first-order aperture transmission (%)',title='Fixed 1.2 mm aperture, aligned at 180 MHz')
for ax in axs:ax.grid(alpha=.2);ax.legend()
fig.savefig(OUT/'EIT_sensitivity_and_selector.png',dpi=175);fig.savefig(OUT/'EIT_sensitivity_and_selector.svg');plt.close(fig)
print('Independent checks and sensitivities complete:',json.dumps(report['independent_checks']))
