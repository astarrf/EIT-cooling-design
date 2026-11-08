"""Scheme B mechanical review, 2026-11-07.

Start from the user's saved v4, NOT the old v4 generator coordinates.
The native layout remains an optical editor file; the separate mechanical
drawing shows catalog-based bounds and explicitly labelled planning allowances.
No component/cable procurement or optical-efficiency guarantee is implied.
"""
from __future__ import annotations
import copy, hashlib, html, importlib.util, json, math, os, random, sys
from pathlib import Path
from collections import Counter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'Optical-Layout-Designer'))
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QT_QPA_FONTDIR','C:/Windows/Fonts')
from optolayout.model import Layout,kind_of_type
from tools import check_clearance as cc
cc.FP['lens_lmr1']=(-6,6,-15.25,15.25)
spec=importlib.util.spec_from_file_location('v4',HERE.parent/'397nm_long_edge_v4/build_long_edge_layout.py')
v4=importlib.util.module_from_spec(spec);spec.loader.exec_module(v4)
W,H=914.4,609.6
SOURCE=HERE/'saved_user_v4/397nm_36x24_long_edge_v4.json'
SOURCE_HASH='fa2bdedcdf0590c343ac70c7f7528fb2f4d780a32405f2df8d154a43dab89b03'
OUT=HERE/'397nm_schemeB_Thorlabs_v5.json'
COLS=v4.COLS

SOURCES={
 'FiberPort':('PAF2A-5A product','https://www.thorlabs.com/item/PAF2A-5A'),
 'FiberPort_drawing':('Thorlabs drawing TTN210977-E0W, Rev A, 2020; distributor mirror','https://www.oxxius.ru/upload/iblock/5a1/ikov2bxhgnok5d011gcsl5bqz2wa2544/TTN210977_E0W.pdf'),
 'CP08FP':('Thorlabs CP08FP Rev B drawing; distributor mirror','https://www.oxxius.ru/upload/iblock/5d9/hd0sjmu3j9kyr71112jcvox7m321q4vv/22264_E0W.pdf'),
 'Polaris':('Thorlabs POLARIS-K05S1 specification, Rev C, 2017; distributor mirror','https://lenlasers.ru/upload/iblock/f76/POLARIS_K05S1_SpecSheet.pdf'),
 'RSP05':('Thorlabs SM05 rotation mounts','https://www.thorlabs.us/newgrouppage9.cfm?objectgroup_id=4107'),
 'LMR1':('Thorlabs fixed lens mounts','https://www.thorlabs.de/newgrouppage9.cfm?objectgroup_id=1433&pn=LMR1'),
 'PH082E':('Thorlabs pedestal post holders','https://www.thorlabs.de/newgrouppage9.cfm?objectgroup_id=1268&pn=PH50E%2FM'),
 'CF125C':('Thorlabs CF125C drawing TTN026560-E0W; distributor mirror','https://www.oxxius.ru/upload/iblock/d8a/k5gnrv8qgbw94e4qc4fs4ycg48nmd2ri/TTN026560_E0W.pdf'),
 'forks':('Thorlabs clamping forks and captive screws','https://www.thorlabs.us/newgrouppage9.cfm?objectgroup_id=887&pn=CF175'),
 'BA1S':('Thorlabs slotted bases','https://www.thorlabs.us/newgrouppage9.cfm?objectgroup_id=47'),
 'DLpro':('TOPTICA DL pro standard technical drawing','https://www.toptica.com/downloads/technical-drawings/technical_drawing_TOPTICA_DL-pro_en.pdf'),
 'SM_fiber':('Thorlabs FC/APC cable catalog snapshot; P3-305A-FC-1 candidate, stock not verified','https://www.thorlabs.com/catalogpages/Obsolete/2022/P3-2000-FC-2.pdf'),
 'PM_discontinued':('Thorlabs PM-S350-HP discontinued notice, 2019','https://www.thorlabs.com/catalogpages/Obsolete/2019/PM-S350-HP.pdf'),
 'PM_fiber':('Coherent PM-S350-HP fiber specification; terminated cable not selected','https://www.coherent.com/resources/datasheet/components-and-accessories/specialty-optical-fibers/pm_s350_hp_spec_202011122124.pdf'),
}

def make_layout():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SOURCE_HASH
    lay=Layout.load(SOURCE)
    lay.table.name='397 nm | Scheme B | Thorlabs hardware review v5 | 36 x 24 in'
    changes=[]
    def move(eid,x=None,y=None,reason=''):
        c=lay.components['c_'+eid];old=[c.x,c.y]
        if x is not None:c.x=float(x)
        if y is not None:c.y=float(y)
        if old!=[c.x,c.y]:changes.append({'id':eid,'from_mm':old,'to_mm':[c.x,c.y],'reason':reason})
    # Preserve all user fiber faces. Move only the mirror rows needing tool access.
    for k in COLS:
        if k in ('D','P'):
            for m in ('ma_','mb_'):move(m+k,y=362.9,reason='Separate EIT3 and D/P rear hex-tool access corridors')
        ym=lay.components['c_mb_'+k].y
        move('qf_'+k,y=ym-55,reason='55 mm MB-Q spacing clears adjacent mirror hex tools')
        move('hf_'+k,y=ym-95 if k in ('D','P') else 200,reason='Separate Q-H bases and leave FiberPort front adjustment space')
        # Small moves within the collimated cat-eye arm, no focal-length change.
        move('q_'+k,y=v4.CAT_Y-34,reason='34 mm LC-Q spacing, including lens pedestal and narrow WP base')
        move('sel_'+k,y=v4.CAT_Y-67,reason='Maintain room between QWP and order-selector housing')
        if k in ('D','P'):
            move('h_'+k,y=497,reason='37 mm H-PBS spacing for 31.8 mm pedestal allowances')
            move('tap_h_'+k,x=COLS[k]-35,reason='35 mm tap HWP-PBS spacing')
    move('mb_WM',x=380,reason='Move rear hex-tool corridor away from the EIT3 group-tap PBS')
    for c in lay.components.values():
        n=''
        if c.type=='mirror_polaris_half':
            c.part_number='Thorlabs POLARIS-K05S1'
            n='Two 130 TPI, 5/64 in hex adjusters. 1/2 in optic, minimum 2 mm thickness. Remove TR1 top stud and use a suitable 8-32 cap screw through the counterbore; verify engagement. PH082E/TR1/CF125C initial adjustable-post option; retro mirrors instead use PH1/TR1/BA1S. Do not claim the vendor 1-inch-post thermal test performance.'
        elif c.type=='fiber_cage':
            c.part_number='Thorlabs PAF2A-5A + CP08FP'
            role='Non-PM SM fiber' if c.sch_id in ('fc_D','fc_WM') else 'PM fiber, linear launch on one principal axis'
            n=f'FC/APC FiberPort, nominal f=4.6 mm, AR 350-700 nm. {role}. Retune XYZ/tip-tilt at 397 nm. CP08FP 40.6 mm wide, 8.9 mm thick, 8-32 post tap, four supplied 2-56 mounting screws. PH082E + TR1 + CF125C, post top about 29.5 mm for 49.8 mm beam. Body/connector and bend envelopes are shown in mechanical review, not by this generic fiber icon. Fiber MFD and availability still require confirmation.'
        elif c.type=='lens_1in':
            c.type='lens_lmr1';c.part_number+=' + Thorlabs LMR1'
            n='LMR1, SM1RR included, 8-32 tap, optical axis 22.1 mm above post top. PH082E + TR1 + CF125C (no BA1S height under this assembly), nominal post top 27.7 mm at 49.8 mm beam. Slide pedestal for coarse longitudinal/side adjustment then lock; no micrometer translation stage is included. Lens principal-plane placement must be finalized experimentally.'
        elif c.type in ('hwp_half','qwp_half'):
            c.part_number+='; mount Thorlabs RSP05'
            n='RSP05 only accepts 1/2 in optic/cell with compatible SM05 form and thickness <=5.8 mm. Confirm actual 397 nm plate outer diameter before ordering; a 1-inch mounted waveplate does NOT fit. 1/16 in top locking screw access. DP QWP uses a narrow BA1S planning footprint; other WPs use pedestal planning footprints. Exact vertical stack of these ancillary mounts remains to be checked.'
        if n:c.notes+='\nV5 hardware: '+n
        # Remove stale geometry statements copied from the earlier generator.
        if c.sch_id.startswith('ma_'):
            k=c.sch_id[3:];b=lay.components['c_mb_'+k]
            c.notes=f'Dedicated first fiber steering mirror; MA-MB {math.hypot(c.x-b.x,c.y-b.y):.1f} mm.\nV5 hardware: '+n
        if c.sch_id.startswith('mb_'):
            k=c.sch_id[3:];b=lay.components['c_fc_'+k]
            c.notes=f'Dedicated second fiber steering mirror; MB-FC {math.hypot(c.x-b.x,c.y-b.y):.1f} mm.\nV5 hardware: '+n
        el=lay.schematic.elements[c.sch_id]
        el.x,el.y=c.x*2,c.y*2
        el.part,el.part_number,el.notes,el.label=c.type,c.part_number,c.notes,c.label
        c.pinned=True
    return lay,changes

def build():
    lay,_=make_layout()
    _,chains=v4.build()
    parts={c.sch_id:(kind_of_type(c.type),c.type,c.label,c.x,c.y,c.angle,c.notes) for c in lay.components.values()}
    return parts,chains

def rect(c,fp,angle=None,offset=(0,0)):
    a=math.radians(c.angle if angle is None else angle);u=(math.cos(a),-math.sin(a));v=(-u[1],u[0])
    return(c.x+offset[0]*u[0]+offset[1]*v[0],c.y+offset[0]*u[1]+offset[1]*v[1],u,v,fp)

def envelopes(lay):
    bodies={};bases={};service={};support={}
    for c in lay.components.values():
        eid=c.sch_id;typ=c.type
        if typ=='laser':fp=(-240,0,-45,45)
        elif typ=='mirror_polaris_half':fp=(-20.5,1,-13,13)
        elif typ in ('hwp_half','qwp_half'):fp=(-5.7,5.7,-11.05,11.05)
        elif typ in ('lens_lmr1','lens_1in'):fp=(-6,6,-15.25,15.25)
        elif typ=='fiber_cage':fp=(-30,6,-20.3,20.3)
        elif typ=='aom':fp=(-25,25,-45,45) # deliberately retained unverified Brimrose allowance
        elif eid=='sel_D':fp=(-25,25,-25,25) # retained unverified ELL15 allowance
        elif typ=='pbs_half':fp=(-12.7,12.7,-12.7,12.7) # holder not chosen
        else:fp=(-12,12,-12,12)
        bodies[eid]=rect(c,fp)
        if typ=='laser':continue
        if typ=='aom':bases[eid]=rect(c,(-25,25,-45,45));continue
        # Base coordinates are preliminary: optical centers != post centers.
        off=-13 if typ=='mirror_polaris_half' else 0
        pr=rect(c,(-16,16,-16,16),offset=(off,0))
        if eid.startswith(('q_','retro_')) or (eid.startswith('h_E')):
            # BA1S counterbore 12.7 mm from short end, long axis across DP.
            pr=(pr[0],pr[1],(1,0),(0,1),(-12.7,45.7,-12.7,12.7))
        bases[eid]=pr
        if typ in ('mirror_polaris_half','lens_lmr1','fiber_cage'):
            support[eid]={'model':'PH1 + TR1 + BA1S' if eid.startswith('retro_') else 'PH082E + TR1 + CF125C','post_xy_mm':[pr[0],pr[1]],
                'position_status':'optical-to-post offset estimate, not mounting-hole CAD',
                'axis_height_above_post_mm':12.7 if typ=='mirror_polaris_half' else 22.1 if typ=='lens_lmr1' else 20.3,
                'post_top_mm':49.8-(12.7 if typ=='mirror_polaris_half' else 22.1 if typ=='lens_lmr1' else 20.3)}
        if typ=='mirror_polaris_half':
            service['hex_'+eid]=rect(c,(-55,-21,-8,8)) # 34 mm clear tool insertion, handle can be above board
        if typ=='fiber_cage':
            service['sideL_'+eid]=rect(c,(-22,12,-50,-21))
            if eid!='fc_WM':service['sideR_'+eid]=rect(c,(-22,12,21,50))
            service['front_'+eid]=rect(c,(7,25,-18,18))
            service['connector_'+eid]=rect(c,(-85,-30,-12,12))
            service['bend_'+eid]=rect(c,(-160,-85,0,40) if eid=='fc_WM' else (-160,-85,-20,20))
    return bodies,bases,service,support

def body_checks(lay,bodies):
    overlaps=[];beam=[];outside=[];ids=list(bodies)
    for i,a in enumerate(ids):
        for b in ids[i+1:]:
            if cc.overlap(bodies[a],bodies[b]):overlaps.append([a,b])
    for b in lay.beams.values():
        p,q=lay.components[b.source],lay.components[b.target]
        for eid,r in bodies.items():
            if eid not in (p.sch_id,q.sch_id) and cc.seg_hits(r,(p.x,p.y),(q.x,q.y)):
                beam.append([p.sch_id,q.sch_id,eid])
    for eid,r in bodies.items():
        if any(not(0<=x<=W and 0<=y<=H) for x,y in cc.corners(r)):outside.append(eid)
    return {'body_overlaps':overlaps,'beam_body_intersections':beam,'bodies_off_board':outside}

def analyze(lay,scene,changes):
    from PySide6.QtGui import QPainterPath
    from PySide6.QtCore import QPointF
    bodies,bases,service,support=envelopes(lay)
    result=body_checks(lay,bodies)
    def path_rect(r):
        p=QPainterPath();pts=cc.corners(r);p.moveTo(*pts[0])
        for xy in pts[1:]:p.lineTo(*xy)
        p.closeSubpath();return p
    def base_path(eid):
        r=bases[eid]
        if eid.startswith(('q_','retro_','h_E','aom_')):return path_rect(r)
        p=QPainterPath();p.addEllipse(QPointF(r[0],r[1]),16,16);return p
    floor=[];ids=list(bases);basepaths={e:base_path(e) for e in ids}
    for i,a in enumerate(ids):
        for b in ids[i+1:]:
            if basepaths[a].intersects(basepaths[b]):floor.append([a,b])
    tool=[]
    for name,r in service.items():
        owner=name.split('_',1)[1]
        for eid,b in bodies.items():
            if eid!=owner and cc.overlap(r,b,m=.5):tool.append([name,eid])
    # Candidate fork direction: reserve a slightly oversized 64 x 38 mm box.
    # Grid holes and exact CF125C slot/end dimensions are deliberately not certified.
    forks={};unplaced=[];domains={}
    for eid in sorted(support,key=lambda e:0 if e.startswith('retro_') else 1 if e.startswith('fc_') else 2):
        if eid.startswith('retro_'):continue
        x,y=bases[eid][:2];candidates=[]
        for a in range(0,360,5):
            rad=math.radians(a);u=(math.cos(rad),math.sin(rad));v=(-u[1],u[0])
            r=(x,y,u,v,(-16.5,47.5,-19,19))
            if any(not(0<=xx<=W and 0<=yy<=H) for xx,yy in cc.corners(r)):continue
            rp=path_rect(r)
            hit=[e for e,b in basepaths.items() if e!=eid and rp.intersects(b)]
            if cc.overlap(r,bodies['laser']):hit+=['laser']
            if not hit:candidates.append((a,r))
        domains[eid]=candidates
    # Jointly choose directions; a greedy choice can crowd the next fork.
    nodes=[0]
    def solve(remaining):
        nodes[0]+=1
        if not remaining:return True
        if nodes[0]>100000:return False
        legal={e:[(a,r) for a,r in domains[e] if not any(cc.overlap(r,q,m=.5) for q in forks.values())] for e in remaining}
        eid=min(remaining,key=lambda e:len(legal[e]))
        for a,r in legal[eid]:
            forks[eid]=r;support[eid]['fork_direction_screen_deg']=a
            if solve([e for e in remaining if e!=eid]):return True
            del forks[eid]
        return False
    solved=solve(list(domains))
    if not solved:
        unplaced=[{'id':e,'conflicts':['no jointly clear fork solution found'],'candidate_count':len(d)} for e,d in domains.items() if e not in forks]
    distances={}
    for k in list(COLS)+['WM']:
        def d(a,b):
            p,q=lay.components['c_'+a],lay.components['c_'+b]
            return math.hypot(p.x-q.x,p.y-q.y)
        distances[k]={'MA_MB_mm':d('ma_'+k,'mb_'+k),'MB_FC_mm':d('mb_'+k,'fc_'+k)}
        assert distances[k]['MA_MB_mm']>=100 and 100<=distances[k]['MB_FC_mm']<=300
    optical={}
    for k in COLS:
        def d(a,b):
            p,q=lay.components['c_'+a+'_'+k],lay.components['c_'+b+'_'+k]
            return math.hypot(p.x-q.x,p.y-q.y)
        optical[k]={'LF_AOM':d('focus','aom'),'AOM_LC':d('aom','cat'),'LC_retro':d('cat','retro')}
        assert abs(optical[k]['AOM_LC']-v4.F)<1e-6
        assert abs(optical[k]['LC_retro']-v4.F)<1e-6
    old=Layout.load(SOURCE)
    assert {(b.id,b.source,b.target) for b in lay.beams.values()}=={(b.id,b.source,b.target) for b in old.beams.values()}
    assert all(lay.components['c_fc_'+k].x==old.components['c_fc_'+k].x and lay.components['c_fc_'+k].y==old.components['c_fc_'+k].y for k in list(COLS)+['WM'])
    # Extend the repository checker locally for its new native LMR1 symbol.
    cc.FP['lens_lmr1']=(-6,6,-15.25,15.25)
    bare=cc.check(*build(),W,H)
    result.update({'source_snapshot_sha256':SOURCE_HASH,'native_round_trip':Layout.load(OUT).to_dict()==lay.to_dict(),
        'components':len(lay.components),'beam_segments':len(lay.beams),'topology_unchanged':True,
        'user_fiber_faces_retained':True,'D_P_steering_rows_shifted_20mm':True,'WM_second_mirror_shifted_left_20mm':True,'board_mm':[W,H],
        'repository_bare_mount_issues':bare,'native_symbol_clashes':sorted(scene.clashes),
        'pedestal_or_base_allowance_overlaps':floor,'service_allowance_conflicts':tool,
        'selected_35_fork_allowance_conflicts':unplaced,'fork_orientation_search_nodes':nodes[0],'fiber_walks':distances,
        'optical_distances_mm':optical,'position_changes':changes,'supports':support,
        'status':'conditional mechanical layout review; NOT released for assembly',
        'limits':['AOM and ELL15/CP33B mechanical CAD, connector directions, exact PBS mounts and laser clamps remain unverified.',
          'Floor checks use 32 mm diameter pedestal allowances, rectangular narrow bases and estimated optical-to-post offsets; fork directions are candidates, not a complete 1-inch-grid screw map.',
          'Tool allowances are designer assumptions: mirror 34 mm insertion; FC side 29 mm, front 18 mm; connector and boot 55 mm; bend corridor 75 mm. WM FiberPort horizontal adjuster must be clocked away from laser, with the other XY adjuster accessible vertically.',
          'RF cable exit must be checked: rightward horizontal EIT SMA routing may meet the EIT fiber waveplates; left/upward routing is only a proposal.',
          '397 nm waveplate cell dimensions, fiber MFD and single-mode/PM performance, ellipticity and available optical power must be measured.',
          'The ELL15 rescue aperture and off-axis diffraction orders are not ray traced. Coupling both 0/0 and +1/+1 into the same SM fiber is not verified.']})
    return result,bodies,bases,service,forks

def bom():
    return [
      ('PAF2A-5A',6,'五路科学光 + wavemeter，板端均 FC/APC','350–700 nm；名义 f=4.6 mm。实际 397 nm 模式匹配后定焦；光纤不是随件附送。','FiberPort'),
      ('CP08FP',6,'FiberPort 支承板','40.6 × 40.6 × 8.9 mm；8-32；用随板 2-56 螺钉固定 FiberPort。','CP08FP'),
      ('POLARIS-K05S1',24,'全部转向镜与五个 retro 镜架','Ø12.7 mm 镜片，最小厚 2 mm；两颗 130 TPI、5/64 in 内六角。数量含 WM 三镜和 EIT 分组转向镜。','Polaris'),
      ('LMR1',10,'LA4102-A ×2 + LA4380-A ×8 的镜座','SM1RR 随附；8-32；中心高于杆顶 22.1 mm。前后移动杆座进行初始调焦。','LMR1'),
      ('RSP05',28,'HWP ×17，QWP ×11','以 Ø1/2 in 外径、厚度 ≤5.8 mm 的实际 397 nm 波片为前提；不能装入 1 in 波片套筒。','RSP05'),
      ('PH082E',35,'19 个转向镜架 + 10 镜座 + 6 耦合器的低杆座','高 25.4 mm，贯通式；不含五个retro及其他小件支承。','PH082E'),
      ('PH1',5,'前缘五个 retro 镜架','配 TR1、BA1S；底板长轴沿板前缘，避免压叉占用后方光阑位置。','PH082E'),
      ('TR1',40,'上述 40 个主要支承点的初选立杆','Ø1/2 in，L=25.4 mm，顶端 8-32；可调至约 49.8 mm 光轴。Polaris 沉孔连接需取下顶端双头螺钉。','PH082E'),
      ('CF125C',35,'PH082E 的英制压叉','自带 1/4-20 螺钉；约 62.1 ×36.3 mm 图纸外形，检查用64×38 mm包络；方向及实际落孔仍须落实。','CF125C'),
      ('BA1S',5,'前缘五个 retro 镜架','25.4 ×58.4 ×9.525 mm；搭配PH1和TR1，杆顶调至约37.1 mm。','BA1S'),
      ('BA1S (additional candidates)',8,'五个cat-eye QWP及三个EIT入口HWP的窄底座','图中采用此较窄包络；必须连同波片座光轴高确认短立杆组合后再固定数量。','BA1S'),
      ('P3-305A-FC-1',1,'Doppler 非保偏 FC/APC 光纤候选','历史标准品范围 320–430 nm，1 m；长度/当前供应未核实，不能据此直接下单。','SM_fiber'),
      ('397 nm UV PM, FC/APC',4,'Pumping + EIT1/2/3 光纤规格','需厂家明确保证 397 nm 单模及 PM 性能，并给出 MFD。PM-S350-HP 在 Thorlabs 已停产，不能列为现货；不直接用标称 400 nm 起始的 PM405。','PM_discontinued'),
      ('WM cable: board end FC/APC',1,'波长计光纤','仪器端 FC/PC/APC 取决于波长计；如 PC 口则用混合跳线，不能把 APC 与 PC 端面直接对接。','FiberPort'),
    ]

def draw(lay,bodies,bases,service,forks,result):
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtGui import QImage,QPainter
    from PySide6.QtCore import QByteArray,Qt
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="2000" height="1580" viewBox="-25 -65 965 763" font-family="Arial">',
      '<rect x="-25" y="-65" width="965" height="763" fill="#f8fafc"/>',
      '<defs><clipPath id="board"><rect x="0" y="0" width="914.4" height="609.6"/></clipPath></defs>',
      '<style>text{font-family:Arial} .label{font-size:6.3px;fill:#0f172a;stroke:none} .small{font-size:8px;fill:#334155}</style>',
      '<text x="0" y="-38" font-size="20" fill="#0f172a" font-weight="700">397 nm / Scheme B — Thorlabs hardware review</text>',
      '<text x="0" y="-19" font-size="10" fill="#475569">36 × 24 in | 240 mm DL pro | 5 double passes + 6 FC/APC launches | v5 / 2026-11-07</text>',
      f'<rect x="0" y="0" width="{W}" height="{H}" fill="white" stroke="#334155" stroke-width="1.3"/>']
    for x in [12.7+25.4*i for i in range(36)]:
        for y in [12.7+25.4*j for j in range(24)]:lines.append(f'<circle cx="{x}" cy="{y}" r="1.05" fill="#d8dee6"/>')
    def poly(r,fill,stroke,dash='',opacity=1,clip=False):
        vertices=cc.corners(r)
        if clip:
            for axis,bound,lower in ((0,0,True),(0,W,False),(1,0,True),(1,H,False)):
                output=[]
                for a,b in zip(vertices,vertices[1:]+vertices[:1]):
                    ia=a[axis]>=bound if lower else a[axis]<=bound
                    ib=b[axis]>=bound if lower else b[axis]<=bound
                    if ia:output.append(a)
                    if ia!=ib:
                        t=(bound-a[axis])/(b[axis]-a[axis]);output.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
                vertices=output
            if not vertices:return
        pts=' '.join(f'{x:.2f},{y:.2f}' for x,y in vertices)
        lines.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width=".65" opacity="{opacity}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    # These are planning envelopes, not decorative depictions of exact CAD.
    for eid,r in forks.items():poly(r,'#f1f5f9','#b8c4d3',opacity=.8)
    for eid,r in bases.items():
        if eid.startswith(('q_','retro_','h_E')):poly(r,'#e2e8f0','#94a3b8',opacity=.8)
        elif eid.startswith('aom_'):poly(r,'none','#cbd5e1','2,2',opacity=.8)
        else:lines.append(f'<circle cx="{r[0]:.2f}" cy="{r[1]:.2f}" r="16" fill="none" stroke="#b8c4d3" stroke-width=".5" stroke-dasharray="2,2"/>')
    lines.append('<g clip-path="url(#board)">')
    for name,r in service.items():
        if name.startswith(('connector_','bend_')):poly(r,'#fff4ce','#d19b25','3,2',.6,clip=True)
        elif name.startswith(('side','front_')):poly(r,'none','#d19b25','3,2',.6,clip=True)
        else:poly(r,'none','#94a3b8','2,2',.8,clip=True)
    lines.append('</g>')
    for b in lay.beams.values():
        p,q=lay.components[b.source],lay.components[b.target]
        lines.append(f'<line x1="{p.x}" y1="{p.y}" x2="{q.x}" y2="{q.y}" stroke="{b.color}" stroke-width="1.3"/>')
    flagged=set(sum(result['body_overlaps'],[]))
    for eid,r in bodies.items():
        c=lay.components['c_'+eid]
        fill='#e7eef7' if c.type=='laser' else '#dbeafe' if c.type=='fiber_cage' else '#cbd5e1' if c.type=='mirror_polaris_half' else '#e1f3e9' if c.type=='aom' else '#f7f5eb'
        poly(r,fill,'#b91c1c' if eid in flagged else '#334155')
        lines.append(f'<circle cx="{c.x}" cy="{c.y}" r="1.2" fill="#0f172a"/>')
        if eid!='laser':
            label=c.label if not eid.startswith('fc_') else 'FC-'+eid[3:]
            dx=10 if eid.startswith(('retro_','sel_','q_','cat_','focus_','h_')) else 4
            tx,ty=c.x+dx,c.y-7
            lines.append(f'<rect x="{tx-1:.2f}" y="{ty-6:.2f}" width="{max(16,len(label)*3.65):.1f}" height="8" rx="1" fill="white" opacity=".9"/>')
            lines.append(f'<text font-family="Arial" font-size="6.3" fill="#0f172a" x="{tx:.2f}" y="{ty:.2f}">{html.escape(label)}</text>')
    lines+=['<text x="85" y="529" font-size="17" fill="#334155">TOPTICA DL pro</text>',
      '<text x="85" y="552" font-size="11" fill="#475569">240 × 90 mm / laser −240 MHz</text>',
      '<text x="85" y="570" font-size="9" fill="#475569">Rear cable allowance: 40 mm (provisional)</text>']
    for k,x in COLS.items():
        y=283 if k in ('D','P') else 265
        lines.append(f'<text x="{x-40 if k in ("D","P") else x-20}" y="{y}" font-size="10" font-weight="700" fill="#2563eb">{k}: RF {115 if k=="D" else 120 if k=="P" else 180} MHz</text>')
    lines+=['<text x="0" y="629" class="small">Front long edge is y=0. Grey: mounts/base allowances; gold: connector, bend and FiberPort tool space.</text>',
      '<text x="0" y="647" class="small">Dashed footprints and fork directions are installation allowances, not a final screw-hole drawing. Post centers include estimates.</text>',
      '<text x="0" y="665" font-size="10" font-weight="700" fill="#9a3412">CONDITIONAL FIT — AOM/RF, ELL15, PBS supports and the complete hole map remain to be confirmed.</text>',
      '<text x="0" y="684" class="small">All fiber faces and focal distances retained. Science QWP/HWP spacing: 37.1–40 mm. Mirror tools may approach from off-board.</text>','</svg>']
    svg='\n'.join(lines);(HERE/'397nm_schemeB_mechanical_review.svg').write_text(svg,encoding='utf-8')
    im=QImage(2000,1580,QImage.Format_ARGB32);im.fill(Qt.white);p=QPainter(im);QSvgRenderer(QByteArray(svg.encode())).render(p);p.end();im.save(str(HERE/'397nm_schemeB_mechanical_review.png'))

def report_html(result):
    rows=''.join(f'<tr><td><b>{html.escape(m)}</b></td><td>{n}</td><td>{html.escape(use)}</td><td>{html.escape(note)} <a href="{SOURCES[s][1]}">资料</a></td></tr>' for m,n,use,note,s in bom())
    change_rows=''.join(f'<tr><td>{c["id"]}</td><td>{c["from_mm"][0]:.1f}, {c["from_mm"][1]:.1f}</td><td>{c["to_mm"][0]:.1f}, {c["to_mm"][1]:.1f}</td><td>{html.escape(c["reason"])}</td></tr>' for c in result['position_changes'])
    cases=''.join(f'<tr><td>{html.escape(k)}</td><td>{html.escape(json.dumps(v,ensure_ascii=False))}</td></tr>' for k,v in result.items() if k in ('body_overlaps','beam_body_intersections','bodies_off_board','repository_bare_mount_issues','native_symbol_clashes','pedestal_or_base_allowance_overlaps','service_allowance_conflicts','selected_35_fork_allowance_conflicts'))
    sources=''.join(f'<li><a href="{u}">{html.escape(t)}</a></li>' for t,u in SOURCES.values())
    page=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>397 nm 方案 B：Thorlabs 选型与安装审查 v5</title>
<style>body{{max-width:1150px;margin:40px auto;font:16px/1.7 "Microsoft YaHei",Segoe UI,sans-serif;color:#172234;padding:0 25px}}h1{{font-size:30px}}h2{{margin-top:38px}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border:1px solid #ced7e2;padding:10px;text-align:left;vertical-align:top}}th{{background:#eef3f8}}a{{color:#1766b4}}.note{{background:#fff4d8;border-left:5px solid #bd8a15;padding:16px}}img{{width:100%;height:auto}}code{{font-size:13px;overflow-wrap:anywhere}}</style>
<h1>397 nm 方案 B：Thorlabs 选型与安装审查 v5</h1><p>2026-11-07 · 914.4 ×609.6 mm · 1/4-20 英制板 · DL pro 240 mm</p>
<p class="note"><b>结论：方案 B 在本轮安装包络下可容纳，完成局部调整后未检出本体、底座、光束挡光或工具区冲突。</b>耦合器和镜架已落实到具体型号。图中仍有估计的立杆中心、AOM/ELL15/PBS包络；完整落孔及3D装配未完成，因此还不是可直接照图安装的最终机械图。库存及报价未核实。</p>
<img src="397nm_schemeB_mechanical_review.png" alt="方案 B 安装包络图">
<p><a href="397nm_schemeB_Thorlabs_v5.json">Optical Layout Designer 原生布局</a> · <a href="397nm_schemeB_mechanical_review.svg">可缩放安装图</a> · <a href="verification.json">完整核查结果</a> · <a href="hardware_selection.json">结构化器件清单</a> · <a href="saved_user_v4/397nm_36x24_long_edge_v4.json">用户保存的 v4 原样副本</a></p>
<h2>型号清单</h2><p>这是选型清单，不是包含全部螺钉、偏振元件和驱动电子学的完整采购单。新增元件按英制选，光纤本体单列其可用性限制。</p>
<table><tr><th>型号</th><th>数量</th><th>用途</th><th>关键要求 / 来源</th></tr>{rows}</table>
<h2>为什么选 4.6 mm FiberPort</h2><p>输入暂按直径 D=1.0 mm、1/e²、接近准直且 M²=1。薄透镜估算 d=4λf/(πD)，λ=397 nm、f=4.6 mm 时焦斑直径约 <b>2.33 µm</b>。这给小模场 UV 光纤一个合理起点。若光纤的实际 MFD=2.5–3.0 µm，对应理想入射直径约 0.93–0.78 mm。实际 FiberPort 焦距色散、像散和返回光的 q 参数尚未测量，因此 2.33 µm 是估算，不是耦合效率承诺。7.5 mm 型号在 D=1 mm 时给约 3.79 µm，可在实际 MFD 更大时替换；机械位置无需重排。</p>
<p>科学端先按 FC/APC，Pumping/EIT 入 PM 光纤时沿一个主轴作线偏振耦合；离子处需要的圆偏振在远端设置。Doppler 保留非 PM 单模。Thorlabs 的 PM-S350-HP 原型号已有停产公告；没有找到能同时确认“397 nm 范围 + PM + FC/APC + 当前标准品”的现货型号。不要把 400–680 nm 的 PM405 默认为 397 nm 保证品。PM 光纤规格待厂家保证后再固定，不伪造替代 SKU。</p>
<h2>空间与调节检查</h2><p>五条 DP 轴仍在 x=100、275、450、625、800 mm，中心距175 mm。按尚未拿到 Brimrose 图纸的90 mm横向外壳包络，相邻AOM间有约85 mm空隙；这不等于留出了双侧RF接头。六个FC保留用户保存的位置；D/P四个MA/MB向板内移20 mm，WM的MB向左移20 mm，其他转向镜保留。科学入纤面距前缘165.1 mm；耦合器约40.6 mm宽，相邻科学耦合器间净宽约134.5 mm。</p>
<p>五路科学MA–MB为125.0 mm（EIT1为125.1 mm）；EIT MB–FC为127.0 mm，D/P为197.8 mm。WM两镜距约126.6 mm、MB–FC155 mm。科学MB–Q为55 mm；Q–H为EIT37.1 mm、D/P40 mm。光纤接头/护套预留从入光面后30到85 mm，再留75 mm缓弯走廊；计划最小弯曲半径40 mm，最终取具体跳线规定中的较大值。WM光纤沿y=450–490 mm的走廊向左走，避开上方EIT分光元件。</p>
<p>Polaris为低矮内六角调节型，后侧按34 mm工具插入段检查，另需在板外/上方容纳手柄。FiberPort两侧按约29 mm工具段，前方从面后7到25 mm留18 mm工具段；EIT的HWP离入光面34.9 mm，是较紧的一段。WM FiberPort需把水平调节螺钉朝向远离激光器一侧，另一个XY调节从上方操作。<b>这些操作尺寸是本次设计假设，不是厂家给出的统一手部空间要求。</b>支承件在光轴以下，光束穿过平面投影的底座不自动构成挡光；镜架本体挡光单独检查。</p>
<table><tr><th>核查层</th><th>结果（空列表表示该模型下无冲突）</th></tr>{cases}</table>
<p>35个压叉用比原厂外形稍大的64×38 mm矩形共同搜索安装方向；另外5个retro用BA1S窄底座，并与其余立杆底座包络复核。普通圆座按Ø32 mm，8个较密波片位按BA1S矩形检查。叉口开槽和真实立杆中心偏移尚未完全建模；仍须核对螺钉能落到1英寸孔阵。此图不是钻孔或最终螺钉坐标图。</p>
<h2>高度与搭建方式</h2><p>以DL pro出光中心约49.8 mm为初值，镜架/LMR1/CP08FP所需杆顶高度分别约37.1 /27.7 /29.5 mm。35处用PH082E（高25.4 mm，贯通）和TR1（长25.4 mm）；另外5个retro用PH1+BA1S+TR1。PH082E组合的最小插入量约13.7 mm出现在镜架。实际螺钉夹持高度和插入量应在试装时确认。直接在LMR1或CP08FP下堆PH1+BA1S会抬高最低光轴。厂家Polaris热稳定测试采用Ø1英寸不锈钢杆；本图的可调Ø1/2英寸杆方案不继承该性能保证。</p>
<p>先装镜片、调底座粗位置和光轴高度，再锁立杆；Polaris 的8-32连接用沉孔螺钉，不把TR1顶部外露螺柱直接顶进沉孔。每个 FiberPort 保留自己的两镜调节。耦合器按397 nm重新调焦，测实际出纤功率后再锁定。cat-eye 和 AOM前透镜依靠杆座移动进行初调；当前没有加入带微分头的平移台，其面积也未包含。</p>
<h2>保留的光学约束</h2><p>裸激光−240 MHz；Doppler/Pumping的110 MHz系列AOM分别驱动115/120 MHz，+1/+1双程给−10/0 MHz；EIT的200 MHz系列暂驱动180 MHz，给+120 MHz。主PBS先分D/P与EIT两组；五个AOM独立。LA4102-A×2、LA4380-A×8的估算位置及全部LF–AOM、AOM–LC、LC–retro距离保持。原论文离子处Doppler26 µW、readout270 µW、主路最大400 µW、Pumping20/200 µW、约60 µm束腰及rescue约1 mW仍是保留目标，尚未通过本图证明。这里的rescue频率沿用−240 MHz。</p>
<h2>仍需落实的具体事项</h2><ol><li>AOM安装孔、光轴高、散热底座和SMA接头方向；EIT的右侧同高RF线可能进入入纤波片区域。</li><li>ELL15含CP33B和电缆的完整尺寸；零级与一级实际分离、开孔中心和同一根单模光纤的rescue耦合条件。</li><li>现有397 nm波片的外径/套筒、PBS安装件、激光器压块，以及40个主要支承点以外的小件竖直安装组合。</li><li>具体UV PM跳线、397 nm MFD、接头护套长度、远端仪器口和线长；确认后再固定光纤与耦合焦距采购。</li><li>完整1英寸孔阵落孔与垂直高度检查。当前两个平面检查层不足以替代3D装配。</li></ol>
<h2>相对用户保存的 v4 的位置变更</h2><table><tr><th>ID</th><th>原坐标 mm</th><th>新坐标 mm</th><th>原因</th></tr>{change_rows}</table>
<h2>来源与版本</h2><p>产品尺寸采用原厂公开页或原厂署名的图纸；部分由经销商镜像提供且日期较早。官方现货与交期未核实。v4快照SHA256：<code>{SOURCE_HASH}</code>。</p><ul>{sources}</ul>
</html>'''
    (HERE/'方案B_Thorlabs选型与安装审查.html').write_text(page,encoding='utf-8')

def main():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QFontDatabase
    from optolayout.scene import LayoutScene
    from optolayout.app import export_scene
    app=QApplication.instance() or QApplication([])
    QFontDatabase.addApplicationFont('C:/Windows/Fonts/arial.ttf')
    lay,changes=make_layout();scene=LayoutScene(lay);scene.sync_from_schematic();scene.orient_all();scene.check_clashes()
    scene.show_coords=False;scene.show_ratsnest=False;scene.layout_annotations();app.processEvents();lay.save(OUT)
    result,bodies,bases,service,forks=analyze(lay,scene,changes)
    (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (HERE/'hardware_selection.json').write_text(json.dumps({'date':'2026-11-07','items':[dict(zip(['model','quantity','use','notes','source_key'],x)) for x in bom()],'sources':SOURCES},ensure_ascii=False,indent=2),encoding='utf-8')
    (HERE/'component_positions.json').write_text(json.dumps([{'id':c.sch_id,'part':c.part_number,'x_mm':c.x,'y_mm':c.y,'angle':c.angle} for c in lay.components.values()],ensure_ascii=False,indent=2),encoding='utf-8')
    export_scene(scene,str(HERE/'397nm_schemeB_native.png'),px_per_mm=2)
    export_scene(scene,str(HERE/'397nm_schemeB_native.svg'))
    draw(lay,bodies,bases,service,forks,result);report_html(result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('position_changes','supports','limits')},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
