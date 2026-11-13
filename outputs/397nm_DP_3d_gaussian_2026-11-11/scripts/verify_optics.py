"""Independent exact Snell-ray check of the paraxial lens surface model."""
import json,math
from pathlib import Path
import numpy as np
from gaussian_model import LENSES,lens_matrix,DATA

def refract(v,normal,n1,n2):
    normal=normal/np.linalg.norm(normal)
    tangent=(n1/n2)*(v-np.dot(v,normal)*normal)
    return tangent+math.sqrt(1-np.dot(tangent,tangent))*normal

def sphere_hit(p,v,center,R):
    a=p-center;b=np.dot(a,v);disc=b*b-np.dot(a,a)+R*R
    roots=[-b-math.sqrt(disc),-b+math.sqrt(disc)]
    t=min(x for x in roots if x>-1e-8)
    return p+t*v

def exact(l,y,theta,reverse=False):
    n=l['n'];R=l['R_mm'];t=l['t_mm'];first=l['convex_first']!=reverse
    v=np.array([math.sin(theta),math.cos(theta)])
    # Begin one mm before the first surface vertex so all physical
    # intersections have positive distance, including flipped lenses.
    p=np.array([y-math.tan(theta),-1.])
    if first:
        center=np.array([0.,R]);p=sphere_hit(p,v,center,R)
        v=refract(v,center-p,1.,n)
        p=p+(t-p[1])/v[1]*v;v=refract(v,np.array([0.,1.]),n,1.)
    else:
        p=p+(0-p[1])/v[1]*v;v=refract(v,np.array([0.,1.]),1.,n)
        center=np.array([0.,t-R]);p=sphere_hit(p,v,center,R)
        v=refract(v,p-center,n,1.)
        # Report at the same exit-vertex plane as the ABCD matrix.
        p=p+(t-p[1])/v[1]*v
    return np.array([p[0],math.atan2(v[0],v[1])])

rows=[]
for key,l in LENSES.items():
    for reverse in [False,True]:
        errors=[]
        for y,th in [(1e-3,0),(0,1e-5),(1e-3,1e-5)]:
            e=exact(l,y,th,reverse)-lens_matrix(l,reverse)@np.array([y,th]);errors.append(e)
        errors=np.array(errors)
        finite=[]
        for y in np.linspace(-1.8,1.8,9):
            for th in [-.014,0,.014]:
                e=exact(l,y,th,reverse)-lens_matrix(l,reverse)@np.array([y,th]);finite.append(e)
        finite=np.array(finite)
        rows.append({'lens':key,'reverse':reverse,
          'near_axis_max_height_error_nm':float(max(abs(errors[:,0]))*1e6),
          'near_axis_max_angle_error_nrad':float(max(abs(errors[:,1]))*1e9),
          'sampled_field_max_height_error_um':float(max(abs(finite[:,0]))*1000),
          'sampled_field_max_angle_error_mrad':float(max(abs(finite[:,1]))*1000)})
        assert max(abs(errors[:,0]))<1e-7
        assert max(abs(errors[:,1]))<1e-8
out={'method':'Independent vector Snell refraction with exact spherical intersections, compared with ABCD at matching vertex planes',
     'finite_sample_domain':'ray heights -1.8..1.8 mm, incoming angles -14,0,+14 mrad; diagnostic, not a full aberration wave-optics calculation','results':rows,'passed':True}
(DATA/'independent_snell_verification.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
