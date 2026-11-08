"""397 nm alternative B, 2026-11-07: DPs arrayed along the 36 inch edge.

The existing v3 file is a frozen comparison, never overwritten. User now
confirmed DL pro 240 mm, same 36 x 24 inch board, 5 science + 1 WM launch.
Five DP axes run perpendicular to the long front edge (y=0). Their retro
mirrors share y=30; AOMs share y=30+2*fcat. Three EIT columns occupy the
left, D/P the right. All LF and cat-eye path lengths remain those in v2/v3.
Each return reflects LEFT at its DP PBS and folds UP, then dedicated MA/MB
feed a front-edge fiber launch. WM uses the rear service strip. Head and
mounts remain conservative 2D proxies, not final mounting-hole CAD.
"""
from __future__ import annotations
import csv
import hashlib
import importlib.util
import json
import math
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'397nm_36x24_fiber_v3'
spec=importlib.util.spec_from_file_location('compact_v3',PREV/'build_compact_layout.py')
v3=importlib.util.module_from_spec(spec);spec.loader.exec_module(v3)
v2=v3.v2;v1=v3.v1
W,H=914.4,609.6
COLS={'E1':100.,'E2':275.,'E3':450.,'D':625.,'P':800.}
F=v2.F_CAT
RETRO_Y=30.;CAT_Y=RETRO_Y+F;AOM_Y=RETRO_Y+2*F
SOURCE_HASH='e1d4ef98f9828113fedec9a27d6f60658bd030b5e63ad863ba9befa3231282c4'
SAVED_V3=PREV/'397nm_36x24_5DP_6FC_v3.json'


def build():
    parts,_=v3.build()
    def move(eid,x,y,label=None,notes=None,angle=None):
        p=list(parts[eid]);p[3]=float(x);p[4]=float(y)
        if label is not None:p[2]=label
        if notes is not None:p[6]=notes
        if angle is not None:p[5]=angle
        parts[eid]=tuple(p)
    move('laser',300,540,'397 nm DL pro / 240 mm',
         'User confirmed 240 mm DL pro. Body x=60..300,y=495..585 (240 x 90 mm); service keepout x=20..315,y=480..600 (295 x 120 mm). Rear connector allowance 40 mm, side allowance 15 mm. Generic app laser icon is not exact footprint; review drawing shows actual allowance. Beam -240 MHz, existing integrated isolator per original apparatus, no CYL optics. Set posts to actual laser output height; approximately 50 mm starting point.',0)
    move('wm_pick',350,540)
    move('group_h',465,540)
    move('group_p',530,540,notes='FIRST GROUP SPLIT. Transmission RIGHT feeds D/P bus at y=540. Reflection UP feeds EIT via M-EIT at (530,420). D/P and EIT paths are disjoint after this PBS; H-GROUP sets total group ratio.')
    move('eit_feed',530,420,notes='Turns independent EIT feed LEFT along y=420. EIT taps encountered E3, E2, E1.')
    move('dump_A',885,540)
    move('dump_B',50,420)
    chains=[['laser','wm_pick','group_h','group_p'],
            ['group_p','tap_h_D','tap_p_D','tap_h_P','tap_p_P','dump_A'],
            ['group_p','eit_feed','tap_h_E3','tap_p_E3','tap_h_E2','tap_p_E2','tap_h_E1','tap_p_E1','dump_B']]
    for k,x in COLS.items():
        dp=k in ('D','P');ypbs=460 if dp else 360;bus=540 if dp else 420
        estimate=v2.F200 if dp else v2.F100
        move(f'tap_h_{k}',x-30 if dp else x+40,bus,
             notes=f'Adjusts {k} power within its own group only. D/P bus travels right; EIT bus travels left.')
        move(f'tap_p_{k}',x,bus,notes=f'{k} group tap: reflection UP into its own DP; transmission continues along its group bus.')
        move(f'h_{k}',x,490 if dp else 390)
        move(f'pbs_{k}',x,ypbs,angle=0,
             notes='DP incident beam comes from BELOW and transmits UP. Orthogonally polarized +1/+1 return travels DOWN and reflects LEFT. Diagonal fixed explicitly for this return reflection; left output is not a first-pass split.')
        for eid,yy in [(f'focus_{k}',AOM_Y+estimate['lens_to_waist_mm']),
                       (f'aom_{k}',AOM_Y),(f'cat_{k}',CAT_Y),(f'q_{k}',CAT_Y-30),
                       (f'sel_{k}',CAT_Y-65),(f'retro_{k}',RETRO_Y)]:move(eid,x,yy)
        move(f'out_m_{k}',x-60,ypbs,notes='Folds the left-going DP return UP to the dedicated fiber walk. Not counted as a fiber steering mirror.')
        move(f'ma_{k}',x-60,190,notes='First dedicated fiber steering mirror. UP input turns RIGHT. MA-MB = 125 mm. Its vertical beam is 60 mm to the left of the DP axis.')
        move(f'mb_{k}',x+65,190,notes='Second dedicated fiber steering mirror. RIGHT input turns UP. MB to front fiber face = 100 mm.')
        move(f'qf_{k}',x+65,150)
        move(f'hf_{k}',x+65,120)
        move(f'fc_{k}',x+65,90)
        chains.append([f'tap_p_{k}',f'h_{k}',f'pbs_{k}',f'focus_{k}',f'aom_{k}',f'cat_{k}',f'q_{k}',f'sel_{k}',f'retro_{k}'])
        chains.append([f'pbs_{k}',f'out_m_{k}',f'ma_{k}',f'mb_{k}',f'qf_{k}',f'hf_{k}',f'fc_{k}'])
    move('wm_fold',350,575,notes='Turns weak wavemeter sample RIGHT into its own steering path.')
    move('ma_WM',400,575,notes='WM independent first steering mirror, 125 mm to MB.')
    move('mb_WM',400,450,notes='WM independent second steering mirror, 175 mm to fiber face.')
    move('qf_WM',345,450);move('hf_WM',290,450);move('fc_WM',225,450)
    chains.append(['wm_pick','wm_fold','ma_WM','mb_WM','qf_WM','hf_WM','fc_WM'])
    return parts,chains


def make_layout(parts,chains):
    lay=v1.make_layout(parts,chains)
    lay.table.width=W;lay.table.height=H;lay.table.apply_style('grid')
    lay.table.name='397 nm | B: long-edge array | DL pro 240 mm | 36 x 24 in | v4'
    for chain in chains:
        keys=[k for k in COLS if any(e.endswith('_'+k) for e in chain)]
        color='#2563eb' if keys and keys[0] in ('D','P') else '#059669' if keys else '#7c3aed'
        if chain[0]=='wm_pick':color='#d97706'
        for a,b in zip(chain,chain[1:]):
            eid=f'k_{a}_{b}';lay.beams[eid].color=color;lay.schematic.links[eid].color=color
    return lay


def verify(lay,scene,parts,chains):
    from optolayout.model import Layout
    from optolayout.symbols import SYMBOLS
    from tools import check_clearance as cc
    digest=hashlib.sha256(SAVED_V3.read_bytes()).hexdigest()
    assert digest==SOURCE_HASH,'v3 has changed; reconcile before comparison'
    out=HERE/'397nm_36x24_long_edge_v4.json';lay.save(out)
    assert Layout.load(out).to_dict()==lay.to_dict()
    models=Counter(c.part_number for c in lay.components.values() if c.type=='aom')
    assert models=={'Brimrose TEM-110-25-397':2,'Brimrose TEM-200-50-397':3}
    assert len([c for c in lay.components.values() if c.type=='fiber_cage'])==6
    assert not any(e in lay.schematic.elements for e in ['cyl1','cyl2'])
    assert all(lay.components[f'c_pbs_{k}'].angle==0 for k in COLS)
    adj={}
    for chain in chains:
        for a,b in zip(chain,chain[1:]):adj.setdefault(a,set()).add(b)
    def reach(x):
        seen=set();todo=[x]
        while todo:
            a=todo.pop()
            if a not in seen:seen.add(a);todo.extend(adj.get(a,()))
        return seen
    a,b=reach('tap_h_D'),reach('eit_feed')
    assert a.isdisjoint(b)
    assert {e for e in a if e.startswith('fc_')}=={'fc_D','fc_P'}
    assert {e for e in b if e.startswith('fc_')}=={'fc_E1','fc_E2','fc_E3'}
    walks={};optical={}
    def dist(a,b):
        ca,cb=lay.components['c_'+a],lay.components['c_'+b]
        return math.hypot(ca.x-cb.x,ca.y-cb.y)
    for k in list(COLS)+['WM']:
        d1,d2=dist(f'ma_{k}',f'mb_{k}'),dist(f'mb_{k}',f'fc_{k}')
        assert d1>=100 and 100<=d2<=300
        walks[k]={'MA_MB_mm':d1,'MB_FC_mm':d2}
    for k in COLS:
        c=v2.F200 if k in ('D','P') else v2.F100
        optical[k]={'LF_AOM_mm':dist(f'focus_{k}',f'aom_{k}'),'AOM_LC_mm':dist(f'aom_{k}',f'cat_{k}'),'LC_retro_mm':dist(f'cat_{k}',f'retro_{k}')}
        assert abs(optical[k]['LF_AOM_mm']-c['lens_to_waist_mm'])<1e-6
        assert all(abs(optical[k][e]-F)<1e-6 for e in ['AOM_LC_mm','LC_retro_mm'])
    rects={}
    for cid,c in lay.components.items():
        if not SYMBOLS[c.type].physical:continue
        r=SYMBOLS[c.type].bounds;fp=(r.left(),r.right(),r.top(),r.bottom())
        if cid=='c_laser':fp=(-280,15,-60,60)
        elif c.type=='aom':fp=(-25,25,-45,45)
        elif cid=='c_sel_D':fp=(-25,25,-25,25)
        elif c.type=='fiber_cage':fp=(-65,5,-22.5,22.5)
        rad=math.radians(c.angle);ux=(math.cos(rad),-math.sin(rad));uy=(-ux[1],ux[0])
        rects[cid]=(c.x,c.y,ux,uy,fp)
    envelope=[];ids=list(rects)
    for i,a in enumerate(ids):
        for b in ids[i+1:]:
            if cc.overlap(rects[a],rects[b]):envelope.append(['envelopes touch',a,b])
    for beam in lay.beams.values():
        p,q=[lay.components[c] for c in (beam.source,beam.target)]
        for cid,r in rects.items():
            if cid not in (beam.source,beam.target) and cc.seg_hits(r,(p.x,p.y),(q.x,q.y)):
                envelope.append(['beam through envelope',beam.id,cid])
    for cid,r in rects.items():
        if any(not(0<=x<=W and 0<=y<=H) for x,y in cc.corners(r)):envelope.append(['off board',cid])
    report={'date':'2026-11-07','board_mm':[W,H],'components':len(lay.components),'beam_segments':len(lay.beams),
            'source_v3_unchanged':digest==SOURCE_HASH,'source_v3_sha256':digest,
            'laser_body_mm':[240,90],'laser_service_envelope_mm':[295,120],
            'group_paths_independent':True,'cylindrical_lenses':0,'AOM_models':dict(models),'fiber_launches':6,
            'DP_columns_mm':COLS,'distance_from_front_long_edge_mm':{'retro':RETRO_Y,'cat_lens':CAT_Y,'AOM':AOM_Y},
            'fiber_walks':walks,'preserved_optical_distances':optical,'serialization_round_trip':'passed',
            'repository_clearance_issues':cc.check(parts,chains,W,H),'app_overlap_components':sorted(scene.clashes),
            'conservative_envelope_issues':envelope,
            'limitations':['2D proxies only; exact post bases, RF plugs and tool access require actual mechanical data',
                           'Laser output height/offset, local 1 mm beam assumption, polarization and fiber coupling remain to be measured',
                           'Diffraction-order separation and ELL15 rescue alignment are not ray traced']}
    (HERE/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with (HERE/'component_positions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['ID','Label','Part','x_mm','y_mm','angle_deg','Notes'])
        for c in lay.components.values():w.writerow([c.id,c.label,c.part_number,c.x,c.y,c.angle,c.notes])
    return report


def main():
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor,QBrush,QPen,QFont
    from PySide6.QtWidgets import QApplication,QGraphicsRectItem,QGraphicsTextItem
    from optolayout.scene import LayoutScene
    from optolayout.schematic import SchematicScene
    from optolayout.app import export_scene
    app=QApplication.instance() or QApplication([])
    parts,chains=build();lay=make_layout(parts,chains)
    scene=LayoutScene(lay);scene.sync_from_schematic();scene.show_coords=False;scene.show_ratsnest=False
    scene.layout_annotations();app.processEvents()
    report=verify(lay,scene,parts,chains)
    export_scene(scene,str(HERE/'397nm_long_edge_native.png'),px_per_mm=2)
    export_scene(scene,str(HERE/'397nm_long_edge_native.svg'))
    def box(x,y,w,h,fill,stroke):
        it=QGraphicsRectItem(x,y,w,h);it.setBrush(QBrush(QColor(fill)));it.setPen(QPen(QColor(stroke),.6,Qt.DashLine));it.setZValue(-.2);scene.addItem(it)
    def txt(x,y,w,s,size=9,color='#334155',bold=False):
        it=QGraphicsTextItem();f=QFont('Segoe UI');f.setPixelSize(size);f.setBold(bold);it.setFont(f)
        it.setDefaultTextColor(QColor(color));it.setTextWidth(w);it.setPlainText(s);it.setPos(x,y);it.setZValue(20);scene.addItem(it)
    box(20,480,295,120,'#f8fafc','#64748b');box(60,495,240,90,'#eef2f7','#475569')
    scene.comp_items['c_laser'].setVisible(False)
    txt(85,513,200,'DL pro / 240 x 90 mm\nLaser -240 MHz\n40 mm rear cable allowance',10,'#334155',True)
    for k,x in COLS.items():
        color='#2563eb' if k in ('D','P') else '#059669'
        txt(x-30,260,95,f'{k} / RF {115 if k=="D" else 120 if k=="P" else 180}\nLF {200 if k in ("D","P") else 100} mm',9,color,True)
    txt(430,565,435,'B: LONG-EDGE ARRAY / 36 x 24 in\n5 DPs + 6 fiber launches; no CYL optics',12,'#0f172a',True)
    txt(20,465,350,'EIT GROUP: three independent 200 MHz DPs',9,'#059669',True)
    export_scene(scene,str(HERE/'397nm_long_edge_review.png'),px_per_mm=2)
    export_scene(scene,str(HERE/'397nm_long_edge_review.svg'))
    sch=SchematicScene(scene.undo);sch.set_layout(lay)
    export_scene(sch,str(HERE/'397nm_long_edge_schematic.svg'))
    print(json.dumps(report,indent=2))
    if report['repository_clearance_issues'] or report['app_overlap_components'] or report['conservative_envelope_issues']:
        raise SystemExit('Resolve long-edge geometry')

if __name__=='__main__':main()
