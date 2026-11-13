"""Human-readable v6 review, derived from the checked native layout."""
from pathlib import Path
import html
import json
import math

HERE = Path(__file__).resolve().parent


def write_review(lay, bodies, bases, service, forks, report):
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtCore import QByteArray, Qt
    from tools.check_clearance import corners

    width, height = report['board_mm']
    parts = lay.components
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="2200" height="1778" viewBox="-25 -72 965 780">',
        '<rect x="-25" y="-72" width="965" height="780" fill="#f8fafc"/>',
        '<style>text{font-family:Arial}.label{font-size:6.5px;fill:#172234}.small{font-size:8.5px;fill:#475569}</style>',
        f'<defs><clipPath id="board"><rect width="{width}" height="{height}"/></clipPath></defs>',
        '<text x="0" y="-42" font-size="22" fill="#0f172a" font-weight="700">397 nm / Fiber-fed compact Scheme B</text>',
        '<text x="0" y="-20" font-size="10.5" fill="#475569">v6 | 36 x 24 in | PAF2A-5A input | MFD 3.3 um at 397 nm assumed | 2026-11-10</text>',
        f'<rect width="{width}" height="{height}" fill="white" stroke="#334155" stroke-width="1.2"/>',
    ]
    for i in range(36):
        for j in range(24):
            svg.append(f'<circle cx="{12.7+25.4*i}" cy="{12.7+25.4*j}" r=".7" fill="#d5dce5"/>')

    def poly(r, fill, stroke, dash='', opacity=1, clip=False):
        vertices=list(corners(r))
        if clip:
            # Qt's SVG subset does not consistently apply clipPath to these
            # groups; clip the planning polygons geometrically as well.
            for axis,bound,lower in ((0,0,True),(0,width,False),(1,0,True),(1,height,False)):
                output=[]
                for a,b in zip(vertices,vertices[1:]+vertices[:1]):
                    inside_a=a[axis]>=bound if lower else a[axis]<=bound
                    inside_b=b[axis]>=bound if lower else b[axis]<=bound
                    if inside_a: output.append(a)
                    if inside_a!=inside_b:
                        t=(bound-a[axis])/(b[axis]-a[axis])
                        output.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
                vertices=output
            if not vertices:return
        pts = ' '.join(f'{x:.2f},{y:.2f}' for x,y in vertices)
        svg.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width=".6" opacity="{opacity}"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')

    for r in forks.values():
        poly(r, '#eef2f6', '#b4c0ce', opacity=.8)
    for eid,r in bases.items():
        if eid == 'ma_E3' or eid.startswith(('q_', 'retro_', 'h_E')):
            poly(r, '#e4eaf0', '#9aa9ba', opacity=.85)
        elif eid.startswith('aom_'):
            poly(r, 'none', '#b4c0ce', '2,2')
        else:
            svg.append(f'<circle cx="{r[0]:.2f}" cy="{r[1]:.2f}" r="16" fill="none" stroke="#b4c0ce" stroke-width=".55" stroke-dasharray="2,2"/>')
    svg.append('<g clip-path="url(#board)">')
    for name,r in service.items():
        if name.startswith(('connector_', 'bend_')):
            poly(r, '#fff1ca', '#c89520', '3,2', .6, clip=True)
        elif name.startswith(('side', 'front_')):
            poly(r, 'none', '#c89520', '3,2', .65, clip=True)
        else:
            poly(r, 'none', '#a5b2c3', '2,2', .7, clip=True)
    svg.append('</g>')
    for b in lay.beams.values():
        a,z = parts[b.source], parts[b.target]
        svg.append(f'<line x1="{a.x}" y1="{a.y}" x2="{z.x}" y2="{z.y}" stroke="{b.color}" stroke-width="1.15"/>')
        length = math.hypot(z.x-a.x,z.y-a.y)
        if length > 38:
            ux,uy = (z.x-a.x)/length,(z.y-a.y)/length
            mx,my = (a.x+z.x)/2,(a.y+z.y)/2
            pts = [(mx+3*ux,my+3*uy),(mx-2*ux-1.9*uy,my-2*uy+1.9*ux),(mx-2*ux+1.9*uy,my-2*uy-1.9*ux)]
            svg.append(f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x,y in pts)}" fill="{b.color}"/>')
    for eid,r in bodies.items():
        c=parts['c_'+eid]
        fill = '#e7eef7' if c.type=='laser' else '#dbeafe' if c.type=='fiber_cage' else '#cbd5e1' if c.type=='mirror_polaris_half' else '#d4efe1' if c.type=='aom' else '#faf3e4'
        poly(r,fill,'#334155')
        svg.append(f'<circle cx="{c.x}" cy="{c.y}" r="1.1" fill="#172234"/>')
    for eid,c in ((c.sch_id,c) for c in parts.values()):
        if eid=='laser':
            continue
        label=c.label
        if eid.startswith('fc_'):
            label='COL-IN / A' if eid=='fc_in' else 'FC-'+eid[3:]
        if eid.startswith(('cat_','focus_')):
            label=label.replace(' / ',' f')
        dx,dy=7,-8
        if eid.startswith('aom_'):
            dx,dy=-20,2
            label=f"{eid[4:]} / {'110' if eid[4:] in ('D','P') else '200'}"
        elif eid.startswith(('retro_','sel_','cat_','focus_','q_','h_')):
            dx,dy=18,-7
        elif eid.startswith('ma_'):
            dx,dy=-13,-21
        elif eid.startswith('mb_'):
            dx,dy=4,22
        elif eid.startswith('out_m_'):
            dx,dy=-11,25
        elif eid.startswith('tap_h_'):
            dx,dy=-12,24
        elif eid.startswith('tap_p_'):
            dx,dy=6,19
        elif eid in ('wm_prefold','wm_fold','dp_feed'):
            dx,dy=-12,24
        elif eid.startswith('fc_'):
            dx,dy=24,-8
            if eid=='fc_P': dx=-20;dy=-42
        tx,ty=c.x+dx,c.y+dy
        svg.append(f'<rect x="{tx-1:.2f}" y="{ty-6:.2f}" width="{max(15,len(label)*3.3):.1f}" height="8" rx="1" fill="white" opacity=".9"/>')
        svg.append(f'<text class="label" x="{tx:.2f}" y="{ty:.2f}">{html.escape(label)}</text>')
    svg += [
        '<text x="78" y="529" font-size="16" fill="#334155" font-weight="700">DL pro + FiberDock</text>',
        '<text x="78" y="549" font-size="10" fill="#475569">Link A: flexible input PM fiber</text>',
        '<text x="78" y="566" font-size="9" fill="#475569">35 mm dock allowance is provisional</text>',
        '<text x="0" y="631" class="small">Purple: common input | Green: EIT | Blue: D/P | Amber: wavemeter. Each DP return retraces its outgoing axis.</text>',
        '<text x="0" y="648" class="small">Link A connects the laser/FiberDock to COL-IN through fiber; it is not a straight free-space beam on this board.</text>',
        '<text x="0" y="665" class="small">Grey: support and tool allowances. Gold: fiber connectors, bends and tool access. Front long edge is y=0.</text>',
        '<text x="0" y="684" font-size="10" font-weight="700" fill="#9a3412">MODEL CHECKS PASS — AOM/ELL15 CAD, exact holes, connector compatibility and bench mode matching remain open.</text>',
        '</svg>',
    ]
    svg_text='\n'.join(svg).replace('<text ', '<text font-family="Arial" ')
    (HERE/'397nm_fiber_compact_mechanical.svg').write_text(svg_text,encoding='utf-8')
    im=QImage(2200,1778,QImage.Format_ARGB32)
    im.fill(Qt.white)
    painter=QPainter(im)
    QSvgRenderer(QByteArray(svg_text.encode())).render(painter)
    painter.end()
    assert im.save(str(HERE/'397nm_fiber_compact_mechanical.png'))
    write_html(report)


def write_html(r):
    modes=r['branch_modes']
    compare=r['core_length_comparison']
    optical_rows=''.join(
        f'<tr><td><b>{k}</b></td><td>{o["nominal_focus_mm"]} / {o["nominal_cat_mm"]}</td>'
        f'<td>{o["source_to_focus_mm"]:.1f}</td><td>{o["diameter_at_focus_lens_mm"]:.3f}</td>'
        f'<td>{o["focus_to_aom_mm"]:.1f}</td><td><b>{o["aom_waist_diameter_um"]:.1f}</b></td>'
        f'<td>{o["cat_efl_397_mm"]:.1f}</td><td>{compare[k]["v5_mm"]:.1f} → {o["core_length_mm"]:.1f}</td>'
        f'<td>{compare[k]["saved_percent"]:.1f}%</td></tr>'
        for k in ('D','P','E1','E2','E3') for o in [modes[k]])
    walks=''.join(f'<tr><td>{k}</td><td>{v["MA_MB_mm"]:.1f}</td><td>{v["MB_FC_mm"]:.1f}</td></tr>' for k,v in r['fiber_walks'].items())
    supports=''.join(f'<tr><td>{html.escape(k)}</td><td>{html.escape(v["model"])}</td>'
        f'<td>{v["post_xy_mm"][0]:.1f}, {v["post_xy_mm"][1]:.1f}</td>'
        f'<td>{v.get("fork_direction_screen_deg",v.get("base_direction_screen_deg","—"))}</td></tr>'
        for k,v in r['supports'].items())
    source=r['source_mode']
    delta=[
        {'part':'PAF2A-5A + CP08FP','v5':6,'v6':7,'note':'新增1只公共入射端；其余6只仍为输出。'},
        {'part':'LA4102-A (200 mm class)','v5':2,'v6':0,'note':'D/P聚焦镜换成150 mm级。'},
        {'part':'LA4874-A (150 mm class)','v5':0,'v6':2,'note':'D/P各1只聚焦镜。'},
        {'part':'LA4380-A (100 mm class)','v5':8,'v6':1,'note':'只保留Doppler猫眼。'},
        {'part':'LA4725-A (75 mm class)','v5':0,'v6':7,'note':'3只EIT聚焦镜 + 4只P/EIT猫眼。'},
        {'part':'LMR1','v5':10,'v6':10,'note':'透镜总数仍为10。'},
        {'part':'POLARIS-K05S1','v5':24,'v6':25,'note':'波长计额外增加1面预折镜。'},
        {'part':'PH082E + CF125C','v5':35,'v6':36,'note':'主要镜架/镜座/FiberPort支承；MA-E3改窄底座。'},
        {'part':'PH1 + BA1S (major mirror supports)','v5':5,'v6':6,'note':'5个retro + MA-E3；波片的8个候选窄底座另计。'},
        {'part':'TR1 (major supports)','v5':40,'v6':42,'note':'主要支承点；未含PBS、AOM、波片等未定安装组合。'},
    ]
    (HERE/'component_changes_v5_to_v6.json').write_text(json.dumps({'scope':'design delta; not a released purchase order','items':delta},ensure_ascii=False,indent=2),encoding='utf-8')
    delta_rows=''.join(f'<tr><td>{html.escape(d["part"])}</td><td>{d["v5"]}</td><td>{d["v6"]}</td><td>{html.escape(d["note"])}</td></tr>' for d in delta)
    text=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>397 nm 光纤输入紧凑版 v6</title>
<style>body{{max-width:1250px;margin:36px auto;padding:0 24px;color:#172234;font:16px/1.75 "Microsoft YaHei",Segoe UI,sans-serif}}h1{{font-size:32px;line-height:1.3}}h2{{margin-top:36px}}a{{color:#1769b3}}table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{border:1px solid #d3dde7;padding:9px;text-align:left;vertical-align:top}}th{{background:#eff4f8}}img{{width:100%;height:auto;border:1px solid #d3dde7}}.lead{{padding:16px 20px;background:#eef8f3;border-left:5px solid #12825d}}.note{{padding:16px 20px;background:#fff5df;border-left:5px solid #c58a20}}code{{overflow-wrap:anywhere}}.table{{overflow:auto}}small{{color:#536477}}</style>
<h1>397 nm 光纤输入紧凑版 v6</h1>
<p>2026-11-10 · 914.4 × 609.6 mm / 36 × 24 in · 英制1/4-20板 · 5个独立双程、6路输出、1个公共入射端</p>
<p class="lead"><b>已完成可编辑布局与本轮模型检查。</b>采用PAF2A-5A公共准直器，D/P的150 mm级聚焦镜与EIT的75 mm级聚焦镜；Doppler保留100 mm级猫眼，Pumping和三路EIT改75 mm级猫眼。所有本体、光束、底座、工具空间和36个压叉的联合方向检查均通过。这里的“紧凑”指各支路的光学核心缩短，板尺寸仍为36 × 24 in。</p>
<p><a href="397nm_fiber_compact_v6.json">Optical Layout Designer 原生文件</a> · <a href="397nm_fiber_compact_native.png">原生布局图</a> · <a href="397nm_fiber_compact_mechanical.svg">可缩放安装包络图</a> · <a href="verification.json">核算与检查结果</a> · <a href="component_changes_v5_to_v6.json">器件变化清单</a></p>
<img src="397nm_fiber_compact_native.png" alt="397 nm v6紧凑原生布局">
<h2>光路结构</h2>
<p>DL pro经FiberDock与已有PMC-AFC/AFC跳线进入公共COL-IN。图中两端以“Link A”标识，光纤没有被画成穿板的直线自由空间光束。公共输入放在EIT与D/P两组之间：先取弱光给波长计，再用HWP/PBS分成两组；每组内部仍由独立HWP/PBS逐路分光到AOM双程。</p>
<p>五路双程都从DP-PBS入射，经聚焦镜、AOM、猫眼返回，再由DP-PBS的另一端口送到独立的MA/MB双镜、QWP/HWP和输出FiberPort。软件按约定只画一次重合的双程光轴，回程从DP-PBS另起输出线。全图有95个元件、93段自由空间光线。三个EIT输出位于前长边；D/P输出位置向板内保留，波长计在后部。</p>
<h2>实际传播距离下的束腰与压缩量</h2>
<p>所有光束尺寸均为<b>1/e²强度直径</b>。计算假设输入光纤在397 nm处MFD=3.3 µm、M²=1，使用名义4.6 mm准直焦距、薄透镜和全空气传播；聚焦镜/猫眼的397 nm有效焦距由熔石英Sellmeier色散与目录曲率估算。没有把AOM晶体、PBS内部传播、厚透镜主平面偏移或准直镜精确色散计入。</p>
<div class="table"><table><tr><th>支路</th><th>聚焦/猫眼名义焦距 mm</th><th>COL-IN至聚焦镜的光程 mm</th><th>聚焦镜处束径 mm</th><th>聚焦镜→AOM mm</th><th>AOM束腰直径 µm</th><th>AOM→猫眼 / 猫眼→镜 mm</th><th>核心长度v5→v6 mm</th><th>缩短</th></tr>{optical_rows}</table></div>
<p>核心长度定义为“聚焦镜 → AOM → 猫眼透镜 → 回射镜”的单程光学长度。表中距离从光学主平面计算；软件元件中心是规划坐标，不能直接当作装配时的镜片表面或支架基准尺寸。聚焦镜应保留沿光轴调节余量，当前使用可移动杆座，没有额外分配精密平移台。</p>
<p>为兼顾五路传播长短，公共准直器设置轻微会聚。目标是准直器处直径约<b>{source['actual_diameter_at_collimator_mm']:.3f} mm</b>，其后的自由空间束腰直径约<b>{source['source_waist_diameter_mm']:.3f} mm</b>，位于下游约<b>{source['waist_after_collimator_mm']:.0f} mm</b>。对应模型q={source['q_at_collimator_mm'][0]:.2f}+i{source['q_at_collimator_mm'][1]:.2f} mm。应测几个平面的束径来设置这一状态；模型的微米级镜头偏移不是机械调节刻度。五路AOM束腰偏离100/50 µm目标的最大值约{source['max_aom_target_deviation_percent']:.1f}%。</p>
<h2>短猫眼与偏振元件</h2>
<p>Doppler的LA4380-A猫眼保持100 mm级，QWP、ELL15选阶器和回射镜的先后关系保持原样。Pumping与EIT的猫眼采用LA4725-A（75 mm级）；为给选阶器和retro镜架留空间，把双程QWP移到AOM与猫眼透镜之间。QWP仍经过两次，理想无偏振扰动模型下可使回程偏振旋转90°。实际QWP角度、通光口径和入纤偏振需在调光时验证。</p>
<p>AOM型号保持2 × Brimrose TEM-110-25-397与3 × TEM-200-50-397。频率基准仍为−240 MHz；D/P暂用115/120 MHz，EIT暂用180 MHz，+1/+1双程对应−10/0/+120 MHz。它们是设计基准，仍需要实际原子跃迁与磁场校准。Doppler的0/0 rescue及同一根光纤耦合没有在本模型中得到验证。</p>
<h2>安装空间</h2>
<img src="397nm_fiber_compact_mechanical.png" alt="v6安装包络与操作空间">
<p>原生符号检查、镜架本体、非关联光束挡光、板边、底座占位、调节工具区均未检出冲突。36个64 × 38 mm压叉包络已联合找到不重叠的朝向。MA-E3改用PH1 + TR1 + BA1S，长端朝板后（图中向下），避开相邻的MB-E2和聚焦镜。其余5个retro继续用该窄底座方案；8个密集波片位仍沿用候选窄底座包络。</p>
<p>所有科学FiberPort和COL-IN的水平XY调节侧朝板右，另一XY调节从上方操作，前端Z调节空间单独保留。EIT接头与弯曲光纤有意延伸出前边缘。光纤护套、弯曲半径和实际入口方向必须按所购跳线复核。镜架与工具空间使用现有v5的规划包络；AOM/ELL15/PBS等仍包含估计尺寸。</p>
<table><tr><th>输出</th><th>MA→MB mm</th><th>MB→耦合器面 mm</th></tr>{walks}</table>
<p>所有输出都有各自的两面调节镜：MA→MB至少100 mm，MB→耦合器为100–300 mm。波长计前面另外两面折镜不计入这对调节镜。</p>
<h2>相对v5的主要器件变化</h2>
<p>这是本次布局的变化清单，不是完整采购单。现有v5英文BOM保持原版本；新增与替换器件应在确认设计后汇总到下一版BOM。</p>
<table><tr><th>器件</th><th>v5</th><th>v6</th><th>说明</th></tr>{delta_rows}</table>
<p>公共输入MFD=3.3 µm没有自动套用到六根输出光纤。六只输出FiberPort保留为条件选型：其最终焦距和入射q参数应按各输出跳线的397 nm MFD匹配；当前计算不声称已达到某个输出耦合效率。</p>
<h2>仍需落实</h2>
<ol><li>TOPTICA PMC-AFC/AFC与PAF2A-5A的接口兼容性：定位键宽度、插芯就位、端面斜角方向及PM轴。AFC与APC不能仅凭名称等同。</li><li>AOM真实光学中心、孔位、散热底座、RF接头和晶体传播；ELL15及其支架/电缆的完整CAD。</li><li>1英寸孔阵的完整落孔与3D高度、PBS和波片的实际安装件；压叉方向只是包络可行解。</li><li>输入准直器的实测q参数、各AOM束腰和效率、双程返回及六路输出模式匹配。缩短猫眼不会自动保证零级/一级分离或rescue耦合。</li></ol>
<details><summary><b>主要支承点与候选压叉方向</b></summary><p>方向为图面坐标，0°朝右、90°朝下；坐标为估计杆中心，不是可直接加工/装配的落孔图。</p><table><tr><th>ID</th><th>支承</th><th>估计杆中心 x,y mm</th><th>压叉/特例底座方向 °</th></tr>{supports}</table></details>
<h2>版本与资料</h2>
<p>从用户保存的v5建立原样快照后生成独立v6；v5与英文BOM的文件校验值未改变。快照SHA256：<code>{r['source_snapshot_sha256']}</code>。所有位置与模型结果保存于同目录JSON，可由生成器复算。</p>
<ul><li><a href="https://www.thorlabs.com/item/PAF2A-5A">Thorlabs PAF2A-5A</a>；名义参数沿用2026-11-10准直器选型报告。</li><li><a href="https://www.thorlabs.de/newgrouppage9.cfm?objectgroup_id=6508&amp;pn=LA4874-A">Thorlabs UV熔石英平凸镜系列</a>：LA4874-A、LA4725-A和LA4380-A。</li><li><a href="../397nm_schemeB_mechanical_v5/方案B_Thorlabs选型与安装审查.html">v5镜架、底座与FiberPort包络来源</a>。</li><li><a href="../../outputs/collimator_selection_mfd3p3_2026-11-10/397nm_collimator_selection_mfd3p3.html">MFD=3.3 µm准直器选型报告</a>。</li></ul>
</html>'''
    (HERE/'397nm_fiber_compact_v6_review.html').write_text(text,encoding='utf-8')
