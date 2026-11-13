"""Create the local review entry point from the checked EIT design artifacts."""
from pathlib import Path
from html import escape
from collections import Counter
from html.parser import HTMLParser
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / 'design_inputs.json').read_text(encoding='utf-8'))
g = json.loads((ROOT / 'analysis/gaussian_results.json').read_text(encoding='utf-8'))
m = json.loads((ROOT / 'cad/assembly_manifest.json').read_text(encoding='utf-8'))
v = json.loads((ROOT / 'cad/verification.json').read_text(encoding='utf-8'))
ui_path = ROOT / 'cad/viewer_verification.json'
ui = json.loads(ui_path.read_text(encoding='utf-8')) if ui_path.exists() else {}
frequency = json.loads((ROOT / 'frequency_reference.json').read_text(encoding='utf-8'))
assert v['passed']
assert hashlib.sha256((ROOT / 'cad/397nm_EIT_low_axis_v1.step').read_bytes()).hexdigest() == v['STEP_sha256']
assert hashlib.sha256((ROOT / 'analysis/gaussian_results.json').read_bytes()).hexdigest() == v['Gaussian_result_sha256']

def row(c):
    r = g['nominal'][c]
    z = d['channels'][c]
    return f'''<tr><th>{c}</th><td>{r['AOM_forward_diameter_um']:.2f} µm</td>
    <td>{r['AOM_return_diameter_um']:.2f} µm</td><td>0.00 mm</td>
    <td>{z['AOM_x_mm']-z['focus_x_mm']:.2f} mm</td>
    <td>{r['selector_first_order_fraction']*100:.2f}%</td>
    <td>{r['coaxial_output_overlap_after_independent_axial_refocus']*100:.2f}%</td></tr>'''

rows = ''.join(row(c) for c in d['channels'])
frequency_rows = ''.join(f'<tr><th>{escape(r["channel"])} · {escape(r["old_label"])}</th>'
                        f'<td>{r["RF_MHz"]:.2f} MHz</td>'
                        f'<td>+{r["output_offset_from_common_reference_MHz"]:.2f} MHz</td></tr>'
                        for r in frequency['historical_channel_mapping'])
qty = Counter(i['part'] for i in m['instances'])
native_rows = ''.join(f'<tr><td>{escape(part)}</td><td>{qty[part]}</td><td>{escape(role)}</td></tr>' for part, role in [
    ('PAF2A-5A', '1 个输入、3 个输出；各自固定在板边 L 形支架上'),
    ('POLARIS-K05S1', '输入转向、各路输出转向及猫眼回射镜'),
    ('BSH05', '三处分光 PBS、三处双程回光提取 PBS 的机械座'),
    ('RSP05', '分光、AOM 输入、猫眼、输出偏振调节波片座'),
    ('LMR05', '六只半英寸透镜座，坐入基板浅沉台'),
    ('LA4327-A', '三只聚焦透镜、三只猫眼透镜；使用原厂 STEP 与 Zemax 处方'),
])
seat_count = Counter('surface' if abs(s['seat_z_mm']) < .001 else 'recess' for s in m['direct_mounts'])
component_rows = ''.join(f'<tr><td>{escape(i["name"])}</td><td>{escape(i["part"])}</td><td>{escape(i.get("notes", ""))}</td></tr>' for i in m['instances'])
source_links = ''.join(f'<li><a href="sources/{part}/{filename}">{part} 原厂图纸</a></li>' for part, filename in [
    ('PAF2A-5A', 'ttn210977-e0w.pdf'), ('POLARIS-K05S1', 'ttn023689-e0w.pdf'),
    ('BSH05', 'ttn157497-e0w.pdf'), ('RSP05', '6576-e0w.pdf'),
    ('LMR05', '2606-e0w.pdf'), ('LA4327-A', 'ctn017529-e0w.pdf')])
viewer_status = ('已在浏览器中打开并验证三维旋转。' if ui.get('rotation_verified') else
                 '已生成离线交互页面；浏览器工具的 URL 策略拒绝打开 file:// 本地文件，本轮未验证浏览器内旋转。'
                 if ui.get('status') == 'blocked_local_file_protocol' else
                 '已生成离线交互页面；浏览器旋转验证尚未记录。')

html = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>397 nm EIT 独立板 · 三路双程设计 v1</title>
<style>
:root{{--ink:#20364a;--muted:#52687a;--line:#dce4ea;--bg:#f4f7fa;--accent:#176f88}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.75 "Segoe UI","Microsoft YaHei",sans-serif}}
main{{max-width:1190px;margin:auto;padding:42px 28px 80px}}h1{{font-size:34px;line-height:1.3;margin:8px 0 14px}}h2{{font-size:24px;margin:0 0 18px}}h3{{font-size:18px;margin:22px 0 10px}}
p{{margin:12px 0}}.eyebrow{{font-size:13px;letter-spacing:.07em;color:var(--muted)}}.lead{{max-width:950px;color:var(--muted)}}
nav{{display:flex;gap:10px;flex-wrap:wrap;margin:24px 0}}a{{color:var(--accent);text-underline-offset:3px}}nav a{{padding:10px 16px;border:1px solid #b5c9d6;border-radius:7px;background:white;text-decoration:none}}nav a:first-child{{background:var(--ink);color:white;border-color:var(--ink)}}
.specs{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:24px 0}}.spec{{background:white;border:1px solid var(--line);border-radius:8px;padding:17px}}.spec strong{{display:block;font-size:23px}}.spec span{{color:var(--muted);font-size:14px}}
section{{background:white;border:1px solid var(--line);border-radius:10px;padding:26px;margin:22px 0}}figure{{margin:20px 0 0}}figure img{{display:block;width:100%;height:auto;border-radius:6px}}figcaption{{font-size:14px;color:var(--muted);margin-top:8px}}
.table-wrap{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{padding:12px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}thead{{background:#edf3f7}}th{{white-space:nowrap}}.callout{{padding:15px 19px;border-left:4px solid #c3903f;background:#fff9ed;margin:18px 0;color:#624b26}}
.flow{{padding:18px;border-radius:7px;background:#edf5f8;font-size:16px;line-height:2}}li{{margin:6px 0}}details{{margin:16px 0}}summary{{cursor:pointer;font-weight:600}}.small{{font-size:14px;color:var(--muted)}}code{{font-size:14px}}.two{{display:grid;grid-template-columns:1fr 1fr;gap:24px}}footer{{color:var(--muted);font-size:13px}}
@media(max-width:750px){{main{{padding:24px 14px}}h1{{font-size:27px}}section{{padding:19px}}.specs{{grid-template-columns:repeat(2,1fr)}}.two{{grid-template-columns:1fr}}}}
@media print{{body{{background:white}}main{{max-width:none;padding:0}}nav{{display:none}}section{{break-inside:avoid}}}}
</style></head><body><main>
<div class="eyebrow">397 NM · INDEPENDENT EIT BOARD · 2026-11-12</div>
<h1>EIT 独立板：三路双程，一进三出</h1>
<p class="lead">沿用 D/P 板的低光轴和直接安装结构。由 D/P 板 EIT 光纤出口经一根独立 PM 光纤供光，板内依次分出 E1、E2、E3，各自经过 TEM-200 双程后独立出纤。四个 FiberPort 全部放在右侧板边的可拆卸 L 形支架上。</p>
<nav aria-label="设计文件"><a href="cad/397nm_EIT_interactive_3d.html">打开可旋转三维模型</a><a href="cad/397nm_EIT_gaussian_overlay.html">高斯光束三维叠加</a><a href="cad/397nm_EIT_low_axis_v1.step">STEP 装配文件</a><a href="cad/397nm_EIT_low_axis_v1.glb">GLB 模型</a><a href="../397nm_DP_3d_gaussian_2026-11-11/index.html">D/P 板总览</a></nav>
<div class="specs"><div class="spec"><strong>450 × 450 mm</strong><span>基板平面尺寸 · 厚 12.7 mm</span></div><div class="spec"><strong>12.7 mm</strong><span>光轴高于基板上表面</span></div><div class="spec"><strong>3 × TEM-200</strong><span>TEM-200-50-397 · 独立 RF</span></div><div class="spec"><strong>1 入 + 3 出</strong><span>同一侧板边 · PM 光纤接口</span></div></div>
<figure><img src="cad/397nm_EIT_isometric.png" alt="EIT 三路双程三维装配总览"><figcaption>蓝灰色为原厂机械模型；琥珀色为重建外形、自定义支架或尚待选型的光学件。光束线条用于辨认路径。</figcaption></figure>

<section><h2>光路与接口</h2>
<div class="flow">D/P 板 EIT OUT → PM 光纤 → 本板 PM INPUT → 输入转向镜 → 三组 HWP + PBS 顺序分光<br>
每一路：输入 HWP → 双程 PBS → 聚焦透镜 → AOM → QWP → 猫眼透镜 → 一级选阶孔 → 平面回射镜<br>
回程：返回 AOM 并再次衍射 → 聚焦透镜 → 双程 PBS 提取 → 输出转向镜 → 偏振匹配波片 → PM OUT</div>
<p>右边接口从上到下依次为 <strong>PM INPUT、E1 OUT、E2 OUT、E3 OUT</strong>，对应 y = 415、275、160、45 mm。三路 AOM 均位于 x = 260 mm，行间距 115 mm；分光总线位于 x = 65 mm。每级分光比例可调，末端剩余光进入光阱。</p>
<p>2026-11-13 用户确认：裸激光相对原共同参考频率为 <strong>−240 MHz</strong>，三只 200 MHz 型号 AOM 各用约 <strong>180 MHz</strong> RF 驱动。+1 / +1 双程后，相对同一参考的输出偏移为 <strong>−240 + 2f<sub>RF</sub></strong>。当前几何仍以 180 MHz 为基准；历史 Zeeman 修正值及其条件见下表。PM 光纤后的离子端偏振制备仍需单独配置。</p>
<figure><img src="cad/EIT_layout_plan.png" alt="EIT 板俯视图与各路输出位置"><figcaption>坐标单位为 mm；俯视图简化了约 1.32 mm 的猫眼内部零级 / 一级分离，三维模型与计算中保留该分离。</figcaption></figure>
</section>

<section><h2>已找回的具体频率 · 2026-11-13 核对</h2>
<p>原来的 <a href="https://chatgpt.com/c/6ae16863-9804-83e8-b197-bed95238d352">AOM选型建议</a>记录，在 <strong>B = 3.5 G</strong>、当时讨论的 σ⁺–π Λ 跃迁组合下，让各束光相对<strong>各自所驱动跃迁</strong>均蓝失谐 <strong>120 MHz</strong>，得到以下数值。11 月 5 日的初稿和 11 月 7 日的分组版本均保留了这组条件值。</p>
<div class="table-wrap"><table><thead><tr><th>通道与旧标签</th><th>RF</th><th>双程后相对共同参考的光频偏移</th></tr></thead><tbody>{frequency_rows}</tbody></table></div>
<p><strong>E2 与 E1 同频的条件：</strong>两束 σ⁺ 驱动同一跃迁，且采用相同目标失谐。旧通道标签属于当时的映射，具体离子端光束任务仍以实验配置为准。表中数值沿用旧记录的 0.01 MHz 舍入，不能代替实际磁场和跃迁标定。</p>
<p>这里的 +120 MHz 是相对各自跃迁的蓝失谐；加入 Zeeman 位移后，相对共同参考的光频分别为 +126.54 MHz 与 +116.72 MHz。更早的 +100 MHz 蓝失谐版本曾给出 173.27 / 168.36 MHz，后来改为当前采用的 +120 MHz 版本。</p>
<p>以现有模型检查上述 RF：σ⁺ 选阶处一级中心相对 180 MHz 基准移动约 <strong>+24 µm</strong>，π 路约 <strong>−12 µm</strong>；现有 1.2 mm 选阶孔的名义单程通过率仍约 99.18%–99.64%。这只检验几何与孔径通光，AOM 在这些 RF 下的衍射效率仍需厂家曲线或测量。</p>
<p class="small">记录来源：<a href="../../layouts/397nm_EIT_draft/397nm光路初稿_说明.md">11 月 5 日初稿说明</a> · <a href="../../layouts/397nm_EIT_grouped_v2/397nm分组布局与透镜初选.md">11 月 7 日分组说明</a> · <a href="frequency_reference.json">频率条件、来源及当前模型核对数据</a>。</p>
</section>

<section><h2>低光轴安装与实际机械件</h2>
<p>当前有 <strong>{seat_count['surface']} 处安装座直接落在板面</strong>，<strong>{seat_count['recess']} 处坐入浅沉台</strong>。四个 FiberPort 通过法兰固定到 L 形支架的竖直面，光纤接头朝向板外；支架底脚在板内。整板下方为 15 mm 支脚。</p>
<p>三只 TEM-200 各配一块 <strong>6.5 mm 名义托板</strong>：12.7 mm 光轴高度减去规格图中 6.2 mm 的参考中心高。这个 6.2 mm 是图纸参考读数，必须用实物 / 厂家基准确认后才能定加工厚度。托板保留压紧与平面内微调概念，精细 Bragg 角调整和散热连接仍待细化。</p>
<div class="table-wrap"><table><thead><tr><th>原厂模型</th><th>数量</th><th>用途</th></tr></thead><tbody>{native_rows}</tbody></table></div>
<figure><img src="cad/EIT_mounting_details.png" alt="EIT 板光纤 L 形支架与 AOM 薄托板细节"><figcaption>四处 L 形支架复用已核对的 FiberPort 法兰孔轴；AOM 外形按所提供规格图重建。螺纹、紧固件长度和公差尚未发布。</figcaption></figure>
<p>镜片采用半英寸口径。聚焦与猫眼透镜均使用 <a href="https://www.thorlabs.com/item/LA4327-A">LA4327-A</a>（75 mm 名义档位）；使用原厂 Zemax 曲率、厚度和熔石英色散计算，397 nm 下的模型有效焦距为 <strong>{d['lens_prescription']['efl_397_mm']:.3f} mm</strong>。</p>
</section>

<section><h2>按三路实际光程计算高斯光束</h2>
<p>三路从共同输入到聚焦透镜的几何距离约为 585.52、700.04、814.68 mm，已分别计入 PBS 和波片的等效传播。共同输入准直器采用一组轴向设置，各路聚焦透镜单独定位，使名义束腰落在 AOM 参考作用面上。</p>
<div class="table-wrap"><table><thead><tr><th>通道</th><th>前向 AOM 束径</th><th>回程 AOM 束径</th><th>束腰相对 AOM</th><th>聚焦镜中心 → AOM</th><th>一级选阶孔单程通过率</th><th>输出同轴模式重叠上限</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="small">束径统一指强度 1/e² 直径。束腰位置为设计求解条件；前后向束径相等来自名义猫眼往返矩阵，不代表实测一致。模式重叠在各输出独立轴向调焦后计算，不含功率、衍射、偏振、镀膜、像差和对准损耗。</p>
<p>各路 AOM → 猫眼透镜中心为 <strong>73.64 mm</strong>，猫眼透镜中心 → 回射镜面为 <strong>74.55 mm</strong>。这些是包含厚透镜与 QWP 修正的模型几何距离；最终安装以有效作用面和实测调焦为准。</p>
<figure><img src="analysis/EIT_gaussian_roundtrip.png" alt="三路 AOM 束腰及完整往返高斯束径曲线"><figcaption>左：各 AOM 附近的束腰。右：沿累计传播坐标展开的往返光路，输入与输出段使用等效传播坐标。</figcaption></figure>
<div class="callout"><strong>模型输入条件：</strong>M² = 1；PM 光纤 MFD = 3.3 µm；FiberPort 在 397 nm 的等效焦距暂按 4.6 mm；PBS 采用 12.7 mm、n = 1.530；波片采用 2 mm、n = 1.56。实际光纤、PBS 与波片尚未完整定型，FiberPort 主平面及 AOM 内部晶体处方未知。共同输入的模型轴向间隔为 4.605293 mm；此值不是实际调节旋钮的刻度。</div>
<p>约 50 µm 的束腰目标来自 TEM-200 规格书中的 0.05 mm beam diameter，本次按 1/e² 直径解释；原表没有说明直径定义。规格书的 0.1 mm active aperture 以一维狭缝计算通光估计，未把未知声光作用区当成已知圆孔。</p>
</section>

<section><h2>一级选择、扫频与调节余量</h2>
<p>按 200 MHz 时 20 mrad 的零级 / 一级分离角作线性几何估算，180 MHz 下约为 18 mrad。猫眼透镜后的两束中心光线近似平行，相隔 <strong>1.320 mm</strong>。三路各设置一个 <strong>直径 1.2 mm 的可调选阶孔</strong>，对准一级；不配置 D/P 板的电动 rescue 切换。</p>
<p>名义模型的一级选阶孔单程通过率为 99.19%–99.65%；零级高斯尾部穿过该孔的比例为 1.74×10⁻⁵–6.38×10⁻⁵。这些是局部孔径积分，不等同于整机效率、杂散光抑制或频谱纯度。被截光处仍需落实吸光材料和光阱。</p>
<p>聚焦与猫眼透镜预留轴向 ±2 mm 的初调位置，选阶器预留横向 ±2 mm 的概念调节。已检查两个端点与基板的名义避让；连续运动全包络、紧固件及操作空间仍需机械细化。</p>
<figure><img src="analysis/EIT_sensitivity_and_selector.png" alt="输入准直器敏感性与选阶孔位置关系"><figcaption>报告同时保留 MFD、准直器焦距、透镜位置、回射镜位置、晶体等效厚度和 RF 的敏感性数据。178 / 180 / 184 MHz 是几何试算点，并非厂家保证的高效率调谐范围。</figcaption></figure>
</section>

<section><h2>验证范围与待定项目</h2>
<div class="two"><div><h3>已完成的名义检查</h3><ul>
<li>STEP 回读成功：{v['STEP_components']} 个装配实例，基板实体有效。</li>
<li>{len(v['plate_intersection_checks'])} 项基板实体相交检查，以及 {len(v['new_connection_checks'])} 项新增连接配合检查通过。</li>
<li>4 个同侧接口、法兰孔轴与支架孔通路通过。</li>
<li>{len(v['proposed_setup_endpoint_checks'])} 项调节端点检查、{len(v['beam_passage_checks'])} 段自由光路 / 中心光线通路检查通过。</li>
<li>三路计算复算一致；透镜折射与选阶孔积分另有独立数值核对。</li>
<li>{viewer_status}</li></ul></div><div><h3>定稿前需要落实</h3><ul>
<li>将已找回的 3.5 G 频率条件与当前磁场、跃迁逐一对应；落实精确 RF 标定、AOM 效率曲线、离子端偏振和功率预算。</li>
<li>397 nm PBS、波片、反射镜镀膜、选阶器与吸光件。此处 PBS 使用占位件，未沿用额定范围从 420 nm 起的 PBS101。</li>
<li>AOM 实际作用面、参考中心高度、晶体光学参数与 Bragg 对准机构。</li>
<li>螺纹与紧固件、公差、刀具圆角、散热、光纤和 SMA 线缆弯曲空间，以及整板固定。</li>
</ul></div></div><p><strong>当前交付为可审查的光机装配初稿，尚未达到直接加工状态。</strong>几何检查和近轴计算用于筛除名义布局问题；实际耦合、衍射效率、漂移与稳定性仍需搭建测量。</p></section>

<section><h2>数据、来源与复现</h2><ul>
<li><a href="design_inputs.json">设计输入与各器件坐标</a> · <a href="cad/assembly_manifest.json">装配清单与基板特征</a></li>
<li><a href="analysis/gaussian_results.json">高斯结果、假设、敏感性数据与数值核对</a> · <a href="cad/verification.json">STEP 与光路验证记录</a></li>
<li><a href="sources/TEM85-110-200_397.pdf">用户提供的 Brimrose 规格书</a> · <a href="sources/TEM200_drawing.png">TEM-200 图纸放大</a></li>
<li><a href="sources/LA4327-A/ctn017529-s03.zmx">LA4327-A 原厂 Zemax 处方</a> · <a href="sources/provenance.json">源文件路径与 SHA-256</a></li>
{source_links}</ul><details><summary>展开全部 100 个装配实例</summary><div class="table-wrap"><table><thead><tr><th>实例</th><th>部件</th><th>说明</th></tr></thead><tbody>{component_rows}</tbody></table></div></details>
<p class="small">脚本位于 scripts：eit_model.py → analyze_eit.py → build_eit.py → render_eit.py → verify_eit.py → build_report.py。复用 D/P 输出目录中的 .venv；三维渲染与 CAD 均保存为本地文件。STEP 单位 mm，GLB 单位 m。两块板之间通过 PM 光纤连接，可各自放置和搬动。</p>
</section><footer>397 nm EIT 独立板 v1 · 设计日期 2026-11-12 · 频率记录核对 2026-11-13 · 名义布局与模型计算 · 未发布加工</footer>
</main></body></html>'''
(ROOT / 'index.html').write_text(html, encoding='utf-8')

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.local = []
    def handle_starttag(self, tag, attrs):
        for k, value in attrs:
            if k in ('href', 'src') and value and not value.startswith(('https:', 'http:', '#', 'data:')):
                self.local.append(value)

parser = Links()
parser.feed(html)
assert all((ROOT / path).is_file() for path in parser.local)
delivery = {
    'entry_point': str(ROOT / 'index.html'),
    'local_links_verified': len(parser.local),
    'nominal_cad_checks_passed': v['passed'],
    'browser_rotation_verified': bool(ui.get('rotation_verified')),
    'frequency_reference_reviewed_on': frequency['reviewed_on'],
    'manufacturing_ready': False,
    'files': {str(p.relative_to(ROOT)): {'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
              for p in [ROOT / 'index.html', ROOT / 'cad/397nm_EIT_low_axis_v1.step',
                        ROOT / 'cad/397nm_EIT_interactive_3d.html', ROOT / 'cad/397nm_EIT_gaussian_overlay.html',
                        ROOT / 'analysis/gaussian_results.json', ROOT / 'cad/verification.json',
                        ROOT / 'frequency_reference.json']},
}
(ROOT / 'delivery.json').write_text(json.dumps(delivery, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'index': str(ROOT / 'index.html'), 'links_verified': len(parser.local),
                  'direct_mounts': dict(seat_count), 'quantities': {k: qty[k] for k in ['PAF2A-5A', 'LA4327-A', 'POLARIS-K05S1']},
                  'viewer_rotation_verified': delivery['browser_rotation_verified']}, ensure_ascii=False, indent=2))
