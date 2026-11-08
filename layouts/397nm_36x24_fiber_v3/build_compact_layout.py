"""397 nm v3: 36 x 24 inch honeycomb breadboard, 2026-11-07.

User confirmed: 300 x 90 mm DL pro head allowance, 5 science fiber launches
plus one wavemeter launch; remote trap-side collimators stay off this board.
Remove CYL1/CYL2 from baseline. Retain separate D/P and EIT groups, five DPs,
-240 MHz laser, RF 115/120/~180 MHz, original D/P ion targets and ELL15 rescue.
Conventional posts, half-inch compact mirror mounts, 1 inch board grid.
Each launch has two dedicated steering mirrors >=100 mm apart and a QWP/HWP
pair before the fiber. A preceding output fold does not count as a walk.
Retain v2 LF/cat-eye optical distances; stack D/P above EIT to save width.
No optical mode-matching or as-built mount-base guarantee is implied.
Real laser/cable and larger AOM/ELL15/fiber envelopes checked separately.
"""
from __future__ import annotations
import hashlib
import csv
import importlib.util
import json
import math
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'397nm_EIT_grouped_v2'
spec=importlib.util.spec_from_file_location('grouped_v2',PREV/'build_grouped_layout.py')
v2=importlib.util.module_from_spec(spec);spec.loader.exec_module(v2)
v1=v2.v1
W,H=36*25.4,24*25.4
ROWS={'D':180.,'P':272.,'E1':364.,'E2':456.,'E3':532.}
COL={'D':675.,'P':710.,'E1':675.,'E2':710.,'E3':675.}
FC_X=830.
SCI_COLOR={'D':'#2563eb','P':'#2563eb','E1':'#059669','E2':'#059669','E3':'#059669'}


def build():
    parts,_=v2.build()
    for eid in ['cyl1','cyl2','wm_m','wm_out']+[f'out_{k}' for k in ROWS]:
        parts.pop(eid)
    def update(eid,x,y,label=None,notes=None):
        p=list(parts[eid]);p[3]=float(x);p[4]=float(y)
        if label is not None:p[2]=label
        if notes is not None:p[6]=notes
        parts[eid]=tuple(p)
    def add(eid,kind,typ,label,x,y,notes,pn):
        parts[eid]=(kind,typ,label,float(x),float(y),0.,notes)
        v1.PART_NUMBERS[eid]=pn
    def mirror(eid,label,x,y,notes):
        add(eid,'mirror',v1.PM,label,x,y,notes,'397 nm mirror / POLARIS-K05S1-size mount')
    update('laser',350,70,'397 nm DL pro',
           'Bare laser -240 MHz; existing integrated isolator per original apparatus. User confirmed conservative 300 x 90 mm head. Physical head x=50..350, y=25..115; service keepout x=10..365, y=10..130. App laser symbol is generic and undersized; use review-image outline. Output lateral offset and height require actual head drawing; conventional posts set to actual beam height, approximately 50 mm starting point. Cylindrical correction omitted, not assumed optically unnecessary.')
    update('wm_pick',400,70)
    update('group_h',500,70)
    update('group_p',590,70,notes='Master HWP/PBS split: reflection down to D/P only; transmission right to independent EIT bus. No CYL1/CYL2 in baseline. Group ratio determined from measured power budget.')
    update('eit_feed',630,70)
    update('dump_A',590,334)
    update('dump_B',630,560)
    chains=[['laser','wm_pick','group_h','group_p'],['group_p','eit_feed'],
            ['group_p','tap_h_D','tap_p_D','tap_h_P','tap_p_P','dump_A'],
            ['eit_feed','tap_h_E1','tap_p_E1','tap_h_E2','tap_p_E2','tap_h_E3','tap_p_E3','dump_B']]
    for k,y in ROWS.items():
        dp=k in ('D','P');bus=590 if dp else 630
        pbs=500 if dp else 540;hw=545 if dp else 585;lf=450 if dp else (420 if k=='E3' else 480)
        c=v2.F200 if dp else v2.F100
        xa=lf-c['lens_to_waist_mm'];xc=xa-v2.F_CAT;xr=xc-v2.F_CAT
        for eid,x,yy in [(f'tap_h_{k}',bus,y-(20 if k=='E3' else 30)),(f'tap_p_{k}',bus,y),
                         (f'h_{k}',hw,y),(f'pbs_{k}',pbs,y),(f'focus_{k}',lf,y),
                         (f'aom_{k}',xa,y),(f'cat_{k}',xc,y),(f'q_{k}',xc-30,y),
                         (f'sel_{k}',xc-65,y),(f'retro_{k}',xr,y),
                         (f'out_m_{k}',pbs,y+40)]:update(eid,x,yy)
        update(f'out_m_{k}',pbs,y+40,f'F-{k}',
               'Return-output fold from DP PBS to dedicated fiber walk. Not counted as one of the two fiber steering mirrors.')
        ma,mb=f'ma_{k}',f'mb_{k}';yf=y-80
        mirror(ma,f'MA-{k}',COL[k],y+40,'First independent fiber steering mirror; vertical separation to MB 120 mm.')
        mirror(mb,f'MB-{k}',COL[k],yf,'Second independent fiber steering mirror; 120 or 155 mm to coupler front.')
        for pre,kind,typ,x in [('qf','qwp',v1.QWP,760),('hf','hwp',v1.HWP,795)]:
            add(f'{pre}_{k}',kind,typ,f'{pre.upper()}-{k}',x,yf,
                '397 nm polarization trim before fiber. For PM fiber align linear polarization with a principal axis; set circular/sigma/pi at remote delivery optics, not by assuming fiber preserves circular light.',
                '397 nm zero-order waveplate; model TBD')
        ch=next(ch for ch in v1.CHANNELS if ch['key']==k)
        fiber='non-PM single-mode' if k=='D' else 'PM single-mode (EIT choice provisional)' if k.startswith('E') else 'PM single-mode'
        add(f'fc_{k}','fiber','fiber_cage',f'FC-{k}',FC_X,yf,
            f'{fiber} launch for {ch["name"]}. 397 nm-compatible fiber and AR coating required. Generic cage symbol reserves 65 x 45 mm mount/connector envelope behind front, plus straight pigtail to board edge. Candidate adjustable FiberPort/aspheric assembly; final focal length follows measured returned beam q and actual fiber MFD. No coupling efficiency asserted. {ch["target"]}',
            '397 nm adjustable fiber launch; asphere/fiber TBD')
        chains.append([f'tap_p_{k}',f'h_{k}',f'pbs_{k}',f'focus_{k}',f'aom_{k}',f'cat_{k}',f'q_{k}',f'sel_{k}',f'retro_{k}'])
        chains.append([f'pbs_{k}',f'out_m_{k}',ma,mb,f'qf_{k}',f'hf_{k}',f'fc_{k}'])
    mirror('wm_fold','F-WM',400,130,'Fold from weak fused-silica pickoff into dedicated wavemeter walk.')
    mirror('ma_WM','MA-WM',710,130,'First dedicated wavemeter steering mirror; 100 mm to MB-WM.')
    mirror('mb_WM','MB-WM',710,30,'Second dedicated wavemeter steering mirror; 120 mm to coupler front.')
    for pre,kind,typ,x in [('qf','qwp',v1.QWP,760),('hf','hwp',v1.HWP,795)]:
        add(f'{pre}_WM',kind,typ,f'{pre.upper()}-WM',x,30,'Polarization-trim allowance at wavemeter launch; optional if actual wavemeter/fiber is polarization insensitive.','397 nm waveplate allowance')
    add('fc_WM','fiber','fiber_cage','FC-WM',830,30,
        'Sixth on-board launch: weak unshifted sample to wavemeter, no extra science channel. Fiber/coupler matched to actual wavemeter input; hardware proxy 65 x 45 mm.',
        '397 nm wavemeter fiber launch; model TBD')
    chains.append(['wm_pick','wm_fold','ma_WM','mb_WM','qf_WM','hf_WM','fc_WM'])
    return parts,chains


def make_layout(parts,chains):
    lay=v1.make_layout(parts,chains)
    lay.table.width=W;lay.table.height=H;lay.table.apply_style('grid')
    lay.table.name='397 nm | 36 x 24 in | grouped 5 DP + 6 fiber launches | v3'
    for ch in chains:
        key=next((k for k in ROWS if any(e.endswith('_'+k) for e in ch)),None)
        color=SCI_COLOR.get(key,'#7c3aed')
        if ch[0] in ('wm_pick',):color='#d97706'
        for a,b in zip(ch,ch[1:]):
            eid=f'k_{a}_{b}';lay.beams[eid].color=color;lay.schematic.links[eid].color=color
    return lay


def verify(lay,scene,parts,chains):
    from optolayout.model import Layout
    from optolayout.symbols import SYMBOLS
    from tools import check_clearance as cc
    output=HERE/'397nm_36x24_5DP_6FC_v3.json';lay.save(output)
    with (HERE/'component_positions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['ID','Label','Part','x_mm','y_mm','angle_deg','Notes'])
        for c in lay.components.values():writer.writerow([c.id,c.label,c.part_number,c.x,c.y,c.angle,c.notes])
    assert Layout.load(output).to_dict()==lay.to_dict()
    assert len([c for c in lay.components.values() if c.type=='fiber_cage'])==6
    assert not any(e in lay.schematic.elements for e in ['cyl1','cyl2'])
    assert all(lay.components[f'c_pbs_{k}'].angle==90 for k in ROWS)
    adj={}
    for ch in chains:
        for a,b in zip(ch,ch[1:]):adj.setdefault(a,set()).add(b)
    def reach(x):
        seen=set();todo=[x]
        while todo:
            a=todo.pop()
            if a not in seen:seen.add(a);todo.extend(adj.get(a,()))
        return seen
    a,b=reach('tap_h_D'),reach('eit_feed')
    assert a.isdisjoint(b)
    assert {x for x in a if x.startswith('fc_')}=={'fc_D','fc_P'}
    assert {x for x in b if x.startswith('fc_')}=={'fc_E1','fc_E2','fc_E3'}
    walks={}
    for k in list(ROWS)+['WM']:
        p=[lay.components[f'c_{e}_{k}'] for e in ['ma','mb','fc']]
        d1=math.hypot(p[1].x-p[0].x,p[1].y-p[0].y)
        d2=math.hypot(p[2].x-p[1].x,p[2].y-p[1].y)
        assert d1>=100-1e-6 and 100-1e-6<=d2<=300
        walks[k]={'MA_to_MB_mm':d1,'MB_to_FC_mm':d2}
    rects={}
    for cid,c in lay.components.items():
        if not SYMBOLS[c.type].physical:continue
        rad=math.radians(c.angle);ux=(math.cos(rad),-math.sin(rad));uy=(-ux[1],ux[0])
        r=SYMBOLS[c.type].bounds;fp=(r.left(),r.right(),r.top(),r.bottom())
        if cid=='c_laser':fp=(-340,15,-60,60)
        elif c.type=='aom':fp=(-25,25,-45,45)
        elif cid=='c_sel_D':fp=(-25,25,-25,25)
        elif c.type=='fiber_cage':fp=(-65,5,-22.5,22.5)
        rects[cid]=(c.x,c.y,ux,uy,fp)
    envelope=[];ids=list(rects)
    for i,a in enumerate(ids):
        for b in ids[i+1:]:
            if cc.overlap(rects[a],rects[b]):envelope.append(['envelopes touch',a,b])
    for beam in lay.beams.values():
        p,q=[lay.components[e] for e in (beam.source,beam.target)]
        for cid,r in rects.items():
            if cid not in (beam.source,beam.target) and cc.seg_hits(r,(p.x,p.y),(q.x,q.y)):
                envelope.append(['beam through envelope',beam.id,cid])
    for cid,r in rects.items():
        if any(not(0<=x<=W and 0<=y<=H) for x,y in cc.corners(r)):envelope.append(['off board',cid])
    report={'date':'2026-11-07','board_in':[36,24],'board_mm':[W,H],
            'components':len(lay.components),'beam_segments':len(lay.beams),
            'AOM_models':dict(Counter(c.part_number for c in lay.components.values() if c.type=='aom')),
            'science_fibers':5,'wavemeter_fibers':1,'cylindrical_lenses':0,
            'laser_physical_body_mm':[300,90],'laser_service_envelope_mm':[355,120],
            'fiber_walks':walks,'independent_group_paths':'passed','serialization_round_trip':'passed',
            'repository_clearance_issues':cc.check(parts,chains,W,H),
            'app_overlap_components':sorted(scene.clashes),'conservative_envelope_issues':envelope,
            'previous_v2_sha256':hashlib.sha256((PREV/'397nm_grouped_5DP_v2.json').read_bytes()).hexdigest(),
            'limitations':['2D placement only: exact bases, adjustment access, RF connectors and cable bends need actual CAD',
                           'Input/returned beam ellipticity and Gaussian q are unmeasured; no coupling efficiency guarantee',
                           'The 1 mm local beam assumption must be rechecked after removing CYL optics',
                           'Diffraction order offsets are not rendered; ELL15 rescue and +1/+1 fiber coupling require measurement',
                           'Remote collimators and RF/controller electronics are outside this optical board']}
    (HERE/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


def main():
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor,QFont,QBrush,QPen
    from PySide6.QtWidgets import QApplication,QGraphicsRectItem,QGraphicsTextItem
    from optolayout.scene import LayoutScene
    from optolayout.schematic import SchematicScene
    from optolayout.app import export_scene
    app=QApplication.instance() or QApplication([])
    parts,chains=build();lay=make_layout(parts,chains)
    scene=LayoutScene(lay);scene.sync_from_schematic();scene.show_coords=False;scene.show_ratsnest=False
    scene.layout_annotations();app.processEvents()
    report=verify(lay,scene,parts,chains)
    export_scene(scene,str(HERE/'397nm_compact_native.png'),px_per_mm=2)
    export_scene(scene,str(HERE/'397nm_compact_native.svg'))
    def box(x,y,w,h,fill,stroke):
        it=QGraphicsRectItem(x,y,w,h);it.setBrush(QBrush(QColor(fill)));it.setPen(QPen(QColor(stroke),.6,Qt.DashLine));it.setZValue(-.2);scene.addItem(it)
    def txt(x,y,w,s,size=8,color='#334155',bold=False):
        it=QGraphicsTextItem();f=QFont('Segoe UI');f.setPixelSize(size);f.setBold(bold)
        it.setFont(f);it.setDefaultTextColor(QColor(color));it.setTextWidth(w);it.setPlainText(s);it.setPos(x,y);it.setZValue(20);scene.addItem(it)
    box(10,10,355,120,'#f8fafc','#64748b')
    box(50,25,300,90,'#eef2f7','#475569')
    scene.comp_items['c_laser'].setVisible(False)
    txt(105,40,225,'397 nm DL pro\n300 x 90 mm head allowance\nCable / access strip at left',11,'#334155',True)
    txt(18,140,355,'GROUP A / DOPPLER + PUMPING',12,'#1d4ed8',True)
    txt(18,325,350,'GROUP B / EIT',12,'#047857',True)
    for k,y in ROWS.items():
        txt(20,y+22,400,f'{k}: RF {115 if k=="D" else 120 if k=="P" else 180} MHz | LF {200 if k in ("D","P") else 100} mm | LC 100 mm',8,SCI_COLOR[k])
    txt(420,20,245,'36 x 24 in / 914.4 x 609.6 mm',11,'#0f172a',True)
    txt(420,40,230,'-240 MHz laser | grouped supply',9)
    txt(35,590,520,'No CYL optics. Five science launches + one WM launch. CAD / coupling verification pending.',8)
    export_scene(scene,str(HERE/'397nm_compact_review.png'),px_per_mm=2)
    export_scene(scene,str(HERE/'397nm_compact_review.svg'))
    sch=SchematicScene(scene.undo);sch.set_layout(lay)
    export_scene(sch,str(HERE/'397nm_compact_schematic.svg'))
    print(json.dumps(report,indent=2))
    if report['repository_clearance_issues'] or report['app_overlap_components'] or report['conservative_envelope_issues']:
        raise SystemExit('Resolve compact layout clearance issues')

if __name__=='__main__':main()
