"""Build a native Optiverse 2.0 editable planning assembly and audit its ideal relay.

No AOM diffraction model is implied. Units: mm; world y points up.
Run with Optiverse/.venv/Scripts/python.exe. Only this output directory is written.
"""
from pathlib import Path
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import json, math, uuid, html, hashlib
from dataclasses import asdict
import numpy as np
from PyQt6 import QtCore, QtGui, QtWidgets, QtSvg
from optiverse.core.models import SourceParams, ComponentParams
from optiverse.core.interface_definition import InterfaceDefinition
from optiverse.core.layer_tree_state import LayerTreeState
from optiverse.objects import SourceItem
from optiverse.objects.generic.component_item import ComponentItem
from optiverse.objects.annotations import TextNoteItem
from optiverse.objects.annotations.rectangle_item import RectangleItem
from optiverse.services.scene_file_manager import SceneFileManager
from optiverse.integration import convert_scene_to_polymorphic
from optiverse.raytracing.engine import trace_rays_polymorphic

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
WL = .000397
SOURCE_W = .35
F_FOCUS = 150.0
F_CATS = {'D': 100.0, 'P': 75.0}
# These are design EFLs at 397 nm, not specifications for an already selected lens.
# Nominal 150/100/75 mm classes retained; real part selection will update these.
SOURCE_X, SOURCE_Y = 300.0, 345.0
FOCUS_X = 210.0
YS = {'D': 245.0, 'P': 100.0}
params = {}
for k,y in YS.items():
    distance = (SOURCE_X-90)+(SOURCE_Y-y)+(FOCUS_X-90)
    q_in = distance + 1j*math.pi*SOURCE_W**2/WL
    q_after = 1/(1/q_in-1/F_FOCUS)
    z_focus = -q_after.real
    aom_x = FOCUS_X+z_focus
    params[k] = dict(source_to_lens_mm=distance,
        assumed_efl_at_397_mm=F_FOCUS, cat_efl_at_397_mm=F_CATS[k],
        focus_to_aom_mm=z_focus, aom_x_mm=aom_x,
        cat_x_mm=aom_x+F_CATS[k], retro_x_mm=aom_x+2*F_CATS[k],
        waist_diameter_um=2*math.sqrt(WL*q_after.imag/math.pi)*1000,
        rayleigh_range_mm=q_after.imag,
        lens_incident_diameter_mm=2*math.sqrt(-WL/(math.pi*(1/q_in).imag)))

app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
for font_name in ['segoeui.ttf','segoeuib.ttf','arial.ttf']:
    font_path=Path('C:/Windows/Fonts')/font_name
    if font_path.exists(): QtGui.QFontDatabase.addApplicationFont(str(font_path))
app.setFont(QtGui.QFont('Segoe UI',9))
assets=OUT/'assets';assets.mkdir(exist_ok=True)
for asset_name,aw,ah in [('aom_body',45.2,24.51),('selector',12.7,12.7)]:
    tile=QtGui.QImage(round(aw*10),round(ah*10),QtGui.QImage.Format.Format_ARGB32)
    tile.fill(QtCore.Qt.GlobalColor.transparent)
    ap=QtGui.QPainter(tile)
    ap.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    ap.setPen(QtGui.QPen(QtGui.QColor('#ad7126' if asset_name=='aom_body' else '#66788d'),5))
    ap.setBrush(QtGui.QColor('#f5d9a8' if asset_name=='aom_body' else '#e9edf3'))
    ap.drawRoundedRect(QtCore.QRectF(4,4,tile.width()-8,tile.height()-8),10,10)
    ap.end();tile.save(str(assets/(asset_name+'.png')))
scene=QtWidgets.QGraphicsScene()
scene.setSceneRect(-10,-30,620,530)
layers=LayerTreeState()
groups={name:layers.create_group(name) for name in ['Board / planning envelopes','Input and splitting','EIT link','Wavemeter','Doppler','Pumping','Notes']}
inventory=[]
svg_objects=[]

def ident(name): return str(uuid.uuid5(uuid.NAMESPACE_URL,'eit-dp-optiverse-v1/'+name))
def register(item,group):
    scene.addItem(item)
    layers.add_item(item.item_uuid,parent_uuid=groups[group])
    return item

def note(text,x,y,size=4.6,color='#26384d',owner=None,group='Notes'):
    data=dict(type='text',text=text,x=x,y=y,point_size=size,color=color,item_uuid=ident('label/'+text+f'/{x}/{y}'),z_value=100)
    if owner:
        data.update(owner_uuid=owner.item_uuid,owner_offset_x=x-owner.pos().x(),owner_offset_y=y-owner.pos().y())
    return register(TextNoteItem.from_dict(data),group)

def rect(name,x,y,w,h,group='Board / planning envelopes',locked=False):
    item=RectangleItem(w,h,ident('rect/'+name))
    item.setPos(x,y); item.display_name=name; item.setZValue(-50)
    item.set_locked(locked)
    register(item,group)
    return item

def comp(ref,kind,x,y,line='v',size=12.7,group='Input and splitting',label=None,dy=22,notes='',footprint=None,**props):
    half=size/2
    if line=='v': v=(0,half)
    elif line=='h': v=(half,0)
    elif line=='+': v=(half/math.sqrt(2),half/math.sqrt(2))
    else: v=(half/math.sqrt(2),-half/math.sqrt(2))
    interfaces=[] if kind=='placeholder' else [InterfaceDefinition(x1_mm=-v[0],y1_mm=-v[1],x2_mm=v[0],y2_mm=v[1],element_type=kind,name=ref,**props)]
    sprite=str(assets/('aom_body.png' if ref.startswith('AOM') else 'selector.png')) if kind=='placeholder' else None
    physical_height=24.51 if kind=='placeholder' and ref.startswith('AOM') else size
    obj=ComponentItem(ComponentParams(x_mm=x,y_mm=y,name=ref,object_height_mm=physical_height,image_path=sprite,
        interfaces=interfaces,notes=notes,category=group),ident(ref))
    register(obj,group)
    note(label or ref,x-10,y+dy,owner=obj,group=group)
    if footprint:
        rect(ref+' envelope',x,y,*footprint,group=group)
    inventory.append(dict(ref=ref,kind=kind,x_mm=x,y_mm=y,group=group,notes=notes,footprint_mm=footprint,
        model=props,line=line,size_mm=size))
    svg_objects.append(dict(ref=ref,kind=kind,x=x,y=y,line=line,size=size,label=label or ref,dy=dy,footprint=footprint))
    return obj

def wave(ref,x,y,phase=180,axis=0,**kw):
    return comp(ref,'polarizing_interface',x,y,polarizer_subtype='waveplate',phase_shift_deg=phase,fast_axis_deg=axis,**kw)
def mirror(ref,x,y,line,**kw): return comp(ref,'mirror',x,y,line=line,reflectivity=100,**kw)
def pbs(ref,x,y,line,**kw): return comp(ref,'beam_splitter',x,y,line=line,is_polarizing=True,pbs_transmission_axis_deg=0,**kw)
def fiber(ref,x,y,group,pm=False):
    return comp(ref,'beam_block',x,y,group=group,size=12.7,footprint=(40.6,40.6),
        label=ref,dy=-25,notes=('397 nm PM' if pm else '397 nm fiber')+'; planning port, terminates rays only; no coupling efficiency model. PAF2A-5A + CP08FP envelope candidate; actual matching lens TBD.')

rect('600 x 450 board',300,225,600,450,locked=True)
rect('DL pro physical body 240 x 90',420,345,240,90,locked=True)
rect('DL pro handling reserve 300 x 120',435,340,300,120,locked=True)
note('TOPTICA DL pro',335,368,8)
note('240 x 90 mm body / output height 49.8 mm',319,348,4.8)
note('Free-space output; actual beam ellipse and q not measured',319,332,4.3)
note('397 nm | DOPPLER + PUMPING | Optiverse draft v1',10,483,9)
note('600 x 450 mm / H = 49.8 mm / half-inch optics priority',10,468,5.3)
note('AOMs and fiber ports are placeholders: no diffraction, RF shift or coupling prediction.',10,-8,5.2)
note('Editable geometry; provisional footprints. No machining hole pattern released.',10,-21,5.2)

src=SourceItem(SourceParams(x_mm=SOURCE_X,y_mm=SOURCE_Y,angle_deg=180,name='397 nm assumed Gaussian input',
    source_type='gaussian',beam_waist_mm=SOURCE_W,n_rays=1,size_mm=.7,ray_length_mm=2500,
    wavelength_nm=397,polarization_type='horizontal',color_hex='#7548ce'),ident('source'))
register(src,'Input and splitting')
comp('WM-PICK','beam_splitter',265,345,line='-',split_T=97,split_R=3,
     label='WM pick 3%*',notes='3% is a visualization assumption, not a selected splitter or actual power requirement. Optiverse drops beams below its internal 2% splitter cutoff.')
wave('H-EIT',230,345,axis=22.5,label='H-EIT')
pbs('PBS-EIT',190,345,'-',label='PBS-EIT')
mirror('M-IN',90,345,'+')
rect('D/P beam matching reserve',140,345,70,45)
note('Matching reserve',104,380,4.5)
wave('H-DP',90,300,axis=22.5,line='h',label='H-DP',dy=20)
pbs('PBS-DP',90,YS['D'],'-',label='PBS-DP',dy=-17)
mirror('M-P-IN',90,100,'-',group='Pumping',dy=-18)

mirror('M-EIT',190,425,'-',group='EIT link',dy=-15)
wave('H-EIT-OUT',145,425,axis=45,group='EIT link',label='H',dy=-15)
wave('Q-EIT-OUT',110,425,phase=90,axis=0,group='EIT link',label='Q',dy=-15)
fiber('EIT PM OUT',60,425,'EIT link',True)
mirror('M-WM',265,425,'+',group='Wavemeter',dy=-16)
fiber('WM OUT',360,425,'Wavemeter')

for k,y in YS.items():
    group='Doppler' if k=='D' else 'Pumping'
    p=params[k]
    wave('H-'+k,120,y,axis=45 if k=='D' else 0,group=group,label='H-'+k,dy=20)
    pbs('PBS-'+k,155,y,'+',group=group,dy=20)
    comp('L-'+k,'lens',FOCUS_X,y,efl_mm=F_FOCUS,clear_aperture_mm=11.0,group=group,label='L-'+k+' 150',notes='12.7 mm optic priority. EFL=150 mm at 397 nm is an ideal planning assumption, not a selected vendor part.')
    comp('AOM-'+k,'placeholder',p['aom_x_mm'],y,group=group,size=25,footprint=(80,70),
         label=k+' TEM-110',dy=49,notes='Brimrose TEM-110-25-397. 80 x 70 mm provisional reservation includes riser, front/rear clamp concept and connector access; travel and hole pattern TBD. AOM optical axis is only a reference marker; no diffraction or frequency shift simulated.')
    note('H stack ~34.2 mm*',p['aom_x_mm']-35,y-38,4.2,group=group)
    comp('CAT-'+k,'lens',p['cat_x_mm'],y,efl_mm=F_CATS[k],clear_aperture_mm=11.0,group=group,label='CAT-'+k+' '+str(int(F_CATS[k])),notes='Ideal design EFL at 397 nm; actual half-inch lens and principal planes TBD.')
    qx=p['cat_x_mm']-40 if k=='D' else p['cat_x_mm']+25
    wave('Q-'+k,qx,y,phase=90,axis=45,group=group,label='Q-'+k,dy=-18,
         notes='D QWP moved before cat lens to free space for ELL15. It stays downstream of AOM and is traversed twice.')
    sx=p['cat_x_mm']+50
    comp('ELL15' if k=='D' else 'SEL-P','placeholder',sx,y,group=group,
         size=12.7,footprint=(50,50) if k=='D' else (16,16),label='ELL15*' if k=='D' else 'SEL-P',dy=39 if k=='D' else 22,
         notes='Order selector planning envelope only. ELL15 50 x 50 mm provisional reserve carried from v6; rescue 0/0 to same fiber unverified. No aperture/order separation simulated.')
    mirror('RET-'+k,p['retro_x_mm'],y,'v',group=group,label='RET-'+k,dy=-18)
    oy=185 if k=='D' else 40
    mirror('M-'+k+'-OUT',155,oy,'-',group=group,dy=-16)
    wave('H-'+k+'-OUT',205,oy,axis=45,group=group,label='H',dy=-16)
    wave('Q-'+k+'-OUT',245,oy,phase=90,axis=0,group=group,label='Q',dy=-16)
    fiber(k+' FIBER',305,oy,group,k=='P')
    note(group.upper()+'  /  RF '+('115' if k=='D' else '120')+' MHz*',385,oy+10,6,group=group)
    note('AOM waist '+f"{p['waist_diameter_um']:.1f}"+' um diameter (assumed input)',385,oy-5,4.4,group=group)

class Log:
    def __getattr__(self,name): return lambda *args,**kwargs: None
manager=SceneFileManager(scene,Log(),lambda:[],lambda _:None,None)
manager.set_layer_state(layers)
native=manager.serialize_scene()
native_path=OUT/'397nm_Doppler_Pumping_v1.optiverse.json'
manager.save_to_file(str(native_path))

# Reload with the application's own loader, then require all geometry, interfaces,
# notes and group membership to survive a second native save/load.
scene2=QtWidgets.QGraphicsScene(); layers2=LayerTreeState()
m2=SceneFileManager(scene2,Log(),lambda:[],lambda _:None,None)
m2.set_layer_state(layers2); m2.open_file(str(native_path))
reloaded=m2.serialize_scene()
def canonical_items(d):
    return {i['item_uuid']:i for i in d['items']}
assert canonical_items(native)==canonical_items(reloaded), 'Native component roundtrip mismatch'
assert native['layer_state']==reloaded['layer_state'], 'Group membership mismatch'
assert len(native['texts'])==len(reloaded['texts']) and len(native['rectangles'])==len(reloaded['rectangles'])
elements=convert_scene_to_polymorphic(scene2.items())
loaded_source=next(i.params for i in scene2.items() if isinstance(i,SourceItem))
paths=trace_rays_polymorphic(elements,[loaded_source],max_events=100,parallel=False)
trace=[]
for p in paths:
    trace.append(dict(points=[list(map(float,v)) for v in p.points],intensities=list(map(float,p.intensities)),
        beam_radii_mm=list(map(float,p.beam_radii)),wavelength_nm=float(p.wavelength_nm)))
targets={'EIT PM OUT':(60,425),'WM OUT':(360,425),'D FIBER':(305,185),'P FIBER':(305,40)}
hits={}
for name,point in targets.items():
    matches=[]
    for p in paths:
        if np.linalg.norm(np.array(p.points[-1])-point)<.005:
            matches.append(dict(power_fraction=float(p.intensities[-1]),
                diameter_mm=2*float(p.beam_radii[-1]) if p.beam_radii else None,
                jones_intensity_H=float(abs(p.polarization.jones_vector[0])**2),
                jones_intensity_V=float(abs(p.polarization.jones_vector[1])**2)))
    hits[name]=matches
    assert len(matches)==1, f'Expected one ideal chief ray at {name}: {matches}'
assert len(paths)==4, f'Unexpected ideal relay branches: {len(paths)}'
for k in YS:
    p=next(p for p in paths if np.linalg.norm(np.array(p.points[-1])-targets[k+' FIBER'])<.005)
    # Ensure the traced beam reaches the retro reflector then the intended return port.
    assert min(np.linalg.norm(np.array(v)-[params[k]['retro_x_mm'],YS[k]]) for v in p.points)<.005

# Envelope check is deliberately restricted to the listed planning footprints.
# It does not substitute real holder/clamp/RF geometry or a 3-D collision test.
envelopes=[('Laser handling reservation',285,280,585,400)]
for c in inventory:
    if c['footprint_mm']:
        w,h=c['footprint_mm']; x,y=c['x_mm'],c['y_mm']
        envelopes.append((c['ref'],x-w/2,y-h/2,x+w/2,y+h/2))
assert all(x0>=0 and y0>=0 and x1<=600 and y1<=450 for _,x0,y0,x1,y1 in envelopes)
overlaps=[]
for i,a in enumerate(envelopes):
    for b in envelopes[i+1:]:
        if min(a[3],b[3])>max(a[1],b[1]) and min(a[4],b[4])>max(a[2],b[2]): overlaps.append([a[0],b[0]])
assert not overlaps, overlaps

audit=dict(status='ideal_relay_passed; engineering_draft_not_released',
    native_roundtrip=True,component_count=len(native['items']),text_count=len(native['texts']),
    optical_interface_count=len(elements),trace_branches=len(paths),fiber_port_hits=hits,
    source_assumption=dict(wavelength_nm=397,waist_radius_mm=SOURCE_W,waist_diameter_mm=2*SOURCE_W,
        waist_plane_mm=[SOURCE_X,SOURCE_Y],M2=1,measured=False),
    channels=params,board_mm=[600,450],optical_axis_height_mm=49.8,
    listed_envelopes_inside_board=True,listed_envelope_overlaps=overlaps,
    limitations=['No AOM diffraction, frequency shift or efficiency model',
        'Fiber ports terminate rays; no coupling efficiency or actual output-power validation',
        '3% wavemeter and 50/50 PBS power allocations are display assumptions',
        '150/100/75 mm EFLs at 397 nm are design assumptions; half-inch vendor lens selection pending',
        'ELL15 rescue 0/0 mode unverified; selected-order spacing and beam dumps pending',
        'Actual input q, ellipticity and M2 not measured; beam shaping may require layout changes',
        '49.8 mm axis and ~34.2 mm AOM stack are provisional, contingent on actual laser installation and AOM datum',
        'Planning envelopes omit final post/clamp geometry; no full 3-D collision check or machining hole layout',
        'One steering mirror plus five-axis FiberPort per output in v1; second steering mirror can be added if required'],
    native_sha256=hashlib.sha256(native_path.read_bytes()).hexdigest())
(OUT/'verification.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
(OUT/'ray_trace.json').write_text(json.dumps(trace,indent=2),encoding='utf-8')
(OUT/'components.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')

# A scientific vector overview, derived from the same placed coordinates and engine rays.
S=2.5; OX=80; OY=170
def xy(x,y): return OX+x*S,OY+(450-y)*S
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1660" height="1515" viewBox="0 0 1660 1515">',
    '<rect width="1660" height="1515" fill="#f7f9fc"/>',
    '<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#24354b} .label{font-size:15px} .small{font-size:13px}</style>',
    '<text x="80" y="58" font-size="32" font-weight="700">397 nm | Doppler + Pumping</text>',
    '<text x="80" y="94" font-size="20">Optiverse native draft v1 · 600 × 450 mm · optical axis 49.8 mm</text>',
    '<text x="80" y="128" font-size="17" fill="#946021">Ideal coaxial relay only — AOM diffraction / rescue / fiber coupling remain unverified</text>']
def box(x,y,w,h,fill,stroke,dash=''):
    px,py=xy(x-w/2,y+h/2)
    svg.append(f'<rect x="{px}" y="{py}" width="{w*S}" height="{h*S}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.5" stroke-dasharray="{dash}"/>')
def text_at(text,x,y,size=15,anchor='middle',color='#24354b'):
    px,py=xy(x,y); svg.append(f'<text x="{px}" y="{py}" font-size="{size}" text-anchor="{anchor}" style="fill:{color}">{html.escape(text)}</text>')
box(300,225,600,450,'white','#94a3b8')
for x in range(25,600,25):
    for y in range(25,450,25):
        px,py=xy(x,y); svg.append(f'<circle cx="{px}" cy="{py}" r="1.2" fill="#d5dce6"/>')
box(435,340,300,120,'#f4f6f9','#a7b3c4','7 5')
box(420,345,240,90,'#e5ebf2','#74869c')
text_at('TOPTICA DL pro',420,355,24)
text_at('240 × 90 mm body',420,340,17)
text_at('source q / beam ellipse: to be measured',420,325,14)
box(140,345,70,45,'#f4f8ff','#9bacce','5 4')
text_at('Matching reserve',140,375,14)
for k,y in YS.items():
    p=params[k]
    box(p['aom_x_mm'],y,80,70,'#fff6e7','#c88830','6 4')
    text_at('TEM-110-25-397',p['aom_x_mm'],y+45,15)
    text_at('80 × 70 mm reserve',p['aom_x_mm'],y-46,13)
    text_at('DOPPLER' if k=='D' else 'PUMPING',425,y-65,23)
    text_at(f"RF {115 if k=='D' else 120} MHz*  |  waist Ø {p['waist_diameter_um']:.1f} µm*",425,y-80,15)
    text_at(f"L→AOM {p['focus_to_aom_mm']:.1f} mm  |  AOM→CAT→RET {F_CATS[k]:g} + {F_CATS[k]:g} mm",425,y-93,13)
for j,p in enumerate(paths):
    end=np.array(p.points[-1]); color='#8058ce'
    if np.linalg.norm(end-targets['D FIBER'])<.01:color='#137fba'
    elif np.linalg.norm(end-targets['P FIBER'])<.01:color='#c77926'
    elif np.linalg.norm(end-targets['WM OUT'])<.01:color='#8d96a2'
    pts=' '.join(f'{xy(v[0],v[1])[0]:.3f},{xy(v[0],v[1])[1]:.3f}' for v in p.points)
    svg.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" opacity=".8"/>')
for c in svg_objects:
    x,y=c['x'],c['y'];kind=c['kind'];r=6.35
    if c['footprint'] and not c['ref'].startswith('AOM'):
        box(x,y,*c['footprint'],'none','#94a3b8','4 3')
    if kind=='placeholder':
        if c['ref'].startswith('AOM'):
            box(x,y,45.2,24.51,'#f5d9a8','#ad7126')
            text_at('AOM*',x,y-2,15)
        else:
            box(x,y,12.7,12.7,'#e9edf3','#66788d')
    else:
        vv={'v':(0,r),'h':(r,0),'+':(r/2**.5,r/2**.5),'-':(r/2**.5,-r/2**.5)}[c['line']]
        a=xy(x-vv[0],y-vv[1]);b=xy(x+vv[0],y+vv[1])
        color={'lens':'#078a9b','mirror':'#286b87','beam_splitter':'#9b42a4','polarizing_interface':'#bd8b00','beam_block':'#435267'}[kind]
        svg.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{color}" stroke-width="6"/>')
    if not c['ref'].startswith('AOM'):
        text_at(c['label'],x,y+c['dy'],14 if len(c['label'])>8 else 15)
text_at('25 mm dots are a scale guide, not a released hole pattern',300,-14,14)
svg.extend(['<text x="80" y="1393" font-size="17">Verified: native save/reload · four ideal output routes · QWP return through each channel PBS</text>',
    '<text x="80" y="1424" font-size="16">* Inputs and RF are planning assumptions. Lens EFLs must be replaced by actual 397 nm values.</text>',
    '<text x="80" y="1453" font-size="16">AOM reservations include riser/clamp access. Exact feet, fasteners, cables and order dumps are still to be placed.</text>',
    '<text x="80" y="1482" font-size="16">Doppler QWP is before the cat lens to leave room for the ELL15 selector.</text>','</svg>'])
svg_text='\n'.join(svg)
(OUT/'397nm_DP_overview.svg').write_text(svg_text,encoding='utf-8')
image=QtGui.QImage(1660,1515,QtGui.QImage.Format.Format_ARGB32);image.fill(QtGui.QColor('white'))
painter=QtGui.QPainter(image);renderer=QtSvg.QSvgRenderer(svg_text.encode());renderer.render(painter);painter.end()
assert image.save(str(OUT/'397nm_DP_overview.png'))

rows=''.join(f"<tr><td>{k}</td><td>{v['focus_to_aom_mm']:.2f}</td><td>{v['cat_efl_at_397_mm']:.2f}</td><td>{v['waist_diameter_um']:.2f}</td></tr>" for k,v in params.items())
report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>D/P Optiverse 初稿 v1</title>
<style>body{{font:17px/1.7 Segoe UI,Microsoft YaHei,sans-serif;max-width:1100px;margin:40px auto;padding:0 24px;color:#26354a}}h1{{font-size:30px}}img{{width:100%}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccd5e0;padding:8px}}.note{{padding:15px;background:#fff4de}}a{{color:#086caa}}</style>
<h1>397 nm Doppler＋Pumping：Optiverse 本地初稿 v1</h1>
<p>2026-11-11。方案一：DL pro 激光头及自由空间分光位于 D/P 板；EIT 支路通过 PM 光纤连接另一块板。本版仅设计 D/P 板。</p>
<p><a href="397nm_Doppler_Pumping_v1.optiverse.json">可编辑原生文件</a> · <a href="verification.json">验证与假设</a> · <a href="components.json">元件坐标及备注</a> · <a href="397nm_DP_overview.svg">矢量总图</a></p>
<img src="397nm_DP_overview.png" alt="Doppler Pumping board draft">
<h2>布局与安装</h2><p>底板 600 × 450 mm，光轴暂取底板上方 49.8 mm。优先 1/2 英寸光学件，保留 150/100/75 mm 焦距组合。本次尚未选定具体半英寸透镜型号，因此模型将这些数值作为 397 nm 下的理想有效焦距，而不是沿用旧的一英寸透镜色散修正值。</p>
<p>两个 TEM-110-25-397 各预留 80 × 70 mm 安装区；采用前后压片夹持可移动转接底座的概念。AOM 外壳示意 45.2 × 24.51 mm，朝向及相互作用点待机械图复核。按暂读光窗中心 15.6 mm，新增垫高总厚度约 34.2 mm；孔距、移动量、夹紧位置均未定，不用于加工。</p>
<p>Doppler 的 QWP 移到 AOM 与猫眼透镜之间，仍位于 AOM 后侧，给猫眼透镜与回射镜之间的 ELL15 留出 50 × 50 mm 暂定包络。Pumping 使用固定选阶位置。实际零级光阱、衍射光间距与 rescue 同纤模式匹配尚未布置验证。</p>
<h2>输入假设与传播</h2><p>仅用于本版计算：397 nm，M²＝1，圆高斯束，在 (300,345) mm 处束腰半径 0.35 mm（直径 0.70 mm）。这是待实测的等效输入条件。上游隔离器、圆化和匹配元件未建模；若激光输出需要长望远镜/柱面镜组，必须重新调整板面预算。</p>
<table><tr><th>通道</th><th>聚焦镜→AOM (mm)</th><th>AOM→猫眼 / 猫眼→镜 (mm)</th><th>AOM 束腰直径 (µm)</th></tr>{rows}</table>
<p>原生偏振模型使用 HWP 控制分光、QWP 双程旋转偏振，由各通道 PBS 引出。按当前理想设定，WM 取 3%，剩余光 EIT/D/P 按 50%/25%/25% 分配。这些只用于显示与通路验证，不是最终功率预算；软件内部的分束器会剪掉 2% 以下支路，所以本草案没有用 1% 波长计取光。</p>
<h2>已完成的检查</h2><p>应用原生加载、保存和重读一致；{len(native['items'])} 个原生元件/光源、{len(elements)} 个光学界面；实际引擎追迹得到四条终止于预期输出端口的光路。D/P 都到达回射镜并由各自 PBS 引出。列出的 AOM、ELL15、耦合器规划包络位于板内且互不重叠。</p>
<p class="note">验证边界：AOM 是无衍射的占位件；光纤端口只是光线终点，没有效率、NA、MFD 或耦合损耗模型。激光外形和主要包络检查不能替代真实镜架、压叉、RF 电缆、工具空间和三维干涉检查。此版为可编辑光学布局草案，不是加工图或完整系统性能仿真。</p>
<h2>下一轮需要收敛的量</h2><ol><li>实测激光输出 Dₓ、Dᵧ、束腰位置/发散和可用功率；确认隔离器及最终激光底座。</li><li>选定 397 nm 半英寸透镜、波片和镜架，再更新实际焦距、主平面和安装包络。</li><li>落实 AOM 晶体轴、偏振轴、RF 接头、垫高块与前后压片尺寸；配置零级光阱和 ELL15 rescue 两种状态。</li><li>四个出口目前采用单转向镜＋五轴 FiberPort，后续按耦合调整需求增设第二面转向镜，并完成 PM 轴对准。</li></ol>
<p>桌面版官方来源：<a href="https://github.com/QPG-MIT/optiverse">QPG-MIT/optiverse</a>，v0.3.4，commit 2142eccae063594492ee176dae30b338c4e478a8。旧项目安装测试 57 项中 52 项通过、5 项失败，失败涉及过时保存格式/类型假设与颜色大小写；本原生 2.0 文件单独完成上述往返检查。</p></html>'''
(OUT/'设计说明.html').write_text(report,encoding='utf-8')
print(json.dumps(dict(files=str(OUT),channels=params,hits=hits,components=len(native['items']),interfaces=len(elements),roundtrip=True),indent=2))
