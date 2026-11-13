"""Recompute all relocated interfaces without altering the archived V2 results."""
import json,math
from pathlib import Path
import numpy as np
from scipy.optimize import minimize_scalar
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import gaussian_model as g
from edge_ports_config import run,PORT_ROWS

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'analysis_edge_ports_v3';OUT.mkdir(exist_ok=True)

def output_metrics(q):
    f=4.6;zf=math.pi*(.0033/2)**2/g.LAM
    qf=g.apply(q,g.S(1/f));s=-qf.real
    return {'q_at_coupler_mm':[q.real,q.imag],
      'beam_diameter_at_coupler_mm':2*g.radius(q),
      'coaxial_mode_overlap_nominal_fiber_spacing':g.overlap(qf+f,1j*zf),
      'coaxial_mode_overlap_after_axial_refocus':g.overlap(qf+s,1j*zf),
      'best_output_fiber_spacing_mm':s,
      'best_spacing_change_um':1000*(s-f)}

old=json.loads((ROOT/'analysis/gaussian_results.json').read_text())
nominal={c:run(c)[0] for c in 'DP'}
comparison={c:{k:{'V2':old['nominal'][c][k],'V3':nominal[c][k]}
    for k in ['AOM_forward_diameter_um','waist_minus_AOM_mm','AOM_return_diameter_um',
              'coaxial_overlap_fiber_fixed_f_distance','coaxial_overlap_after_independent_axial_refocus']}
    for c in 'DP'}

# These lengths are sums between optical reference points. The same material
# assumptions remove the corresponding amount of equivalent air propagation.
routes={
 'input_to_D_focus':{'V2_mm':430.,'V3_mm':730.},
 'input_to_P_focus':{'V2_mm':575.,'V3_mm':875.},
 'D_focus_to_output':{'V2_mm':265.,'V3_mm':560.},
 'P_focus_to_output':{'V2_mm':265.,'V3_mm':560.},
 'input_to_EIT_output':{'V2_mm':320.,'V3_mm':900.},
 'input_to_WM_output':{'V2_mm':210.,'V3_mm':710.}}
for v in routes.values():v['change_mm']=v['V3_mm']-v['V2_mm']
eit_equiv=900-12.7*(1-1/1.530)-3*2.*(1-1/1.56)
links={'EIT':{'physical_reference_length_mm':900.,'equivalent_air_length_mm':eit_equiv,
              **output_metrics(g.source()+eit_equiv)},
       'WM':{'physical_reference_length_mm':710.,'equivalent_air_length_mm':710.,
             **output_metrics(g.source()+710.)}}

# Independently recompute q at the focusing lens/AOM from a matrix chain,
# then verify the relocation is exactly the added input free-space distance.
checks={}
for c in 'DP':
    l=g.LENSES['focus'];distance=routes['input_to_'+c+'_focus']['V3_mm']
    pre=distance-l['t_mm']/2-3*12.7*(1-1/1.530)-3*2*(1-1/1.56)
    after=g.C['AOM-'+c]['x_mm']-(210+l['t_mm']/2)
    q=g.apply(g.source(),g.T(after)@g.lens_matrix(l)@g.T(pre))
    m=nominal[c]['marks']['AOM_forward'];saved=complex(m['q_real_mm'],m['q_imag_mm'])
    e=abs(q-saved);assert e<1e-9
    baseline=g.run(c)[0]
    baseline_error=max(abs(baseline[k]-old['nominal'][c][k]) for k in
        ['AOM_forward_diameter_um','AOM_return_diameter_um','waist_minus_AOM_mm'])
    assert baseline_error<1e-9
    checks[c]={'independent_forward_ABCD_q_error_mm':e,
               'archived_V2_default_result_error':baseline_error,
               'roundtrip_ABCD_determinant_error':abs(nominal[c]['ABCD_determinant']-1)}

report={'version':'edge_ports_v3','wavelength_nm':397,'axis_above_plate_mm':12.7,
 'source':{'fiber_MFD_um':3.3,'collimator_EFL_mm':4.6,'fiber_spacing_mm':4.6,'M_squared':1},
 'coordinate_policy':'Reference positions and optics from V2, with five ports and EIT/WM routing changed as listed.',
 'path_lengths':routes,'nominal':nominal,'comparison_to_V2':comparison,
 'EIT_WM_outputs':links,'checks':checks,
 'limits':[
  'Paraxial surface-based calculation. Factory mechanical aperture is a proxy for the unreported FiberPort principal plane.',
  'AOM crystal path and interaction plane, exact PBS/waveplate materials, output fiber MFD and sampler astigmatism remain uncertain.',
  'Mode overlap is a coaxial, lossless upper bound, not total transmission or measured coupling efficiency. Chief-ray errors still require alignment.',
  'Independent output axial refocus values are optical trials, not calibrated FiberPort knob or screw settings.',
  'All V3 values use the relocated path lengths. The saved V2 calculation remains unchanged.'
 ]}
(OUT/'gaussian_results_edge_ports.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(1,2,figsize=(12,4.5),layout='constrained')
for c,col in [('D','#7051bc'),('P','#139b90')]:
    for revision,fn,style in [('V2',g.run,'--'),('V3',run,'-')]:
        r,_=fn(c);m=r['marks']['AOM_forward'];q=complex(m['q_real_mm'],m['q_imag_mm'])
        x=np.linspace(-30,30,350)
        axs[0].plot(x,[2000*g.radius(q+t) for t in x],style,color=col,label=f'{c}: {revision}')
    r,pts=run(c);a=np.array([row[:4] for row in pts]);axs[1].plot(a[:,0],a[:,1],color=col,label=c)
axs[0].axvline(0,color='black',lw=.8);axs[0].set(title='AOM forward beam: V2 vs relocated ports',
    xlabel='Position relative to AOM reference (mm)',ylabel='1/e2 diameter (um)')
axs[1].set(title='V3 full D/P round trip',xlabel='Cumulative propagation coordinate (mm)',ylabel='1/e2 diameter (um)')
for ax in axs:ax.grid(alpha=.2);ax.legend()
fig.savefig(OUT/'edge_ports_gaussian_comparison.png',dpi=175)
fig.savefig(OUT/'edge_ports_gaussian_comparison.svg');plt.close(fig)
print(json.dumps({'checks':checks,'paths':routes,'D_P':{c:{k:nominal[c][k] for k in
 ['AOM_forward_diameter_um','waist_minus_AOM_mm','AOM_return_diameter_um']} for c in 'DP'},'EIT_WM':links},indent=2))
