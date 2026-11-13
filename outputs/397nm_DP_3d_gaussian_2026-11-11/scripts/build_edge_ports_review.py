from pathlib import Path
import json,re,hashlib
from urllib.parse import unquote,urlparse

ROOT=Path(__file__).resolve().parents[1];CAD=ROOT/'cad_edge_ports_v3'
v=json.loads((CAD/'verification_edge_ports.json').read_text());assert v['passed']
d=json.loads((CAD/'edge_ports_design.json').read_text())
g=json.loads((ROOT/'analysis_edge_ports_v3/gaussian_results_edge_ports.json').read_text())
style=(ROOT/'scripts/review_style.css').read_text(encoding='utf-8')
rows=''.join('<tr><th>'+label+'</th>'+''.join('<td>'+format(g['nominal'][c][key],'.2f')+unit+'</td>' for c in 'DP')+'</tr>'
    for label,key,unit in [('AOM 前向束径','AOM_forward_diameter_um',' µm'),
                          ('AOM 回程束径','AOM_return_diameter_um',' µm'),
                          ('束腰位置 − AOM 参考点','waist_minus_AOM_mm',' mm')])
coupling=[]
for c,label in [('D','Doppler'),('P','Pumping')]:
    r=g['nominal'][c]
    coupling.append(f"<tr><th>{label}</th><td>{r['coaxial_overlap_fiber_fixed_f_distance']*100:.1f}%</td><td>{r['coaxial_overlap_after_independent_axial_refocus']*100:.1f}%</td></tr>")
for c,label in [('EIT','EIT 输出'),('WM','波长计输出')]:
    r=g['EIT_WM_outputs'][c]
    coupling.append(f"<tr><th>{label}</th><td>{r['coaxial_mode_overlap_nominal_fiber_spacing']*100:.1f}%</td><td>{r['coaxial_mode_overlap_after_axial_refocus']*100:.1f}%</td></tr>")
body='''<header><div class="eyebrow">397 nm · DOPPLER + PUMPING · EDGE PORTS V3</div>
<h1>五个光纤接口，集中到同一侧</h1><p>输入、Doppler、Pumping、EIT 和波长计接口统一放在右侧板边。每个 FiberPort 用独立 L 形支架固定在竖直面上，光纤接头朝板外，自由空间光束朝板内。</p>
<span class="tag">12.7 mm 低光轴</span><span class="tag">5 个可拆 L 形支架</span><span class="tag">装配设计稿 · 尚未发布加工</span>
<div class="actions"><a class="button" href="cad_edge_ports_v3/397nm_DP_interactive_3d.html">旋转查看新版三维模型 ↗</a><a class="button secondary" href="cad_edge_ports_v3/397nm_DP_edge_ports.step" download>下载新版 STEP</a><a class="button secondary" href="cad_edge_ports_v3/397nm_DP_gaussian_overlay.html">三维高斯包络 ↗</a></div></header>
<section><h2>接口集中在右侧板边</h2><figure><img src="cad_edge_ports_v3/397nm_DP_3d_isometric.png" alt="所有光纤接口通过 L 形支架安装在同一侧"><figcaption>蓝灰色为厂家模型，浅棕色为定制 L 形支架等结构概念。基板仍为 600 × 450 × 12.7 mm。</figcaption></figure>
<figure><img src="cad_edge_ports_v3/edge_ports_plan.png" alt="右侧从下到上为 Pumping、Doppler、输入、波长计、EIT"><figcaption>按俯视图从下到上：Pumping 输出、Doppler 输出、光纤输入、波长计输出、EIT 输出。图示光路为名义参考轴。</figcaption></figure>
<p>五个光学参考口位于 x = 600 mm，光轴距基板上表面 12.7 mm。端口沿边的位置为 y = 40、185、345、385、425 mm。激光头与入纤部分仍位于板外。</p></section>
<section><h2>L 形支架怎样安装</h2><figure><img src="cad_edge_ports_v3/edge_L_bracket_detail.png" alt="L 形支架的板内侧与光纤接头侧"><figcaption>左图从板内看竖直面及通光孔；右图从板外看 FiberPort 和光纤连接口。</figcaption></figure>
<p>原来的 5 个 CP08FP 安装板已从这一版装配中移除。FiberPort 法兰直接固定到定制支架的竖直面，支架的水平底脚固定在基板上。竖直面按 6 mm 厚、水平底脚按 4 mm 厚建模，支架宽度 36 mm；各支架独立，便于拆装。</p>
<p>四个法兰螺孔的轴线从 PAF2A-5A 厂家 STEP 提取，约为 16.7 × 28.9 mm 的孔距。基板边缘有局部避让，容纳低光轴下伸到板面以下的法兰和支架部分。孔径、螺纹、螺钉长度、加工圆角及公差仍需在出加工图时定稿。</p>
<p><a href="sources/PAF2A-5A/ttn210977-e0w.pdf">PAF2A-5A 厂家图纸</a> · <a href="cad_edge_ports_v3/edge_ports_design.json">新版位置、支架及基板特征记录</a></p></section>
<section><h2>连接光路的调整</h2><p>两套 D/P 双程核心的聚焦透镜、AOM、猫眼透镜、QWP、选级器和回射镜保留 V2 位置。EIT 支路的输出转向镜改为向右出光，两片输出波片随之移到右侧；波长计转向镜从 y = 425 mm 移至 y = 385 mm，留出独立的输出行。没有增加反射镜数量。</p>
<div class="table-wrap"><table><thead><tr><th>参考点间的几何光程</th><th>V2</th><th>V3</th></tr></thead><tbody>
<tr><td>输入 → Doppler 聚焦透镜</td><td>430 mm</td><td>730 mm</td></tr>
<tr><td>输入 → Pumping 聚焦透镜</td><td>575 mm</td><td>875 mm</td></tr>
<tr><td>D/P 聚焦透镜 → 各自输出口</td><td>265 mm</td><td>560 mm</td></tr>
<tr><td>输入 → EIT 输出口</td><td>320 mm</td><td>900 mm</td></tr>
<tr><td>输入 → 波长计输出口</td><td>210 mm</td><td>710 mm</td></tr>
</tbody></table></div><p class="small">表格是光学参考点之间的几何长度；高斯计算另外计入透镜厚度与所列玻璃材料假设。输入、输出的端点均使用机械口面作为内部主面的近似参考。</p></section>
<section><h2>按新光程重算高斯光束</h2><p>沿用 MFD = 3.3 µm、准直器等效焦距 4.6 mm、名义纤端间距 4.6 mm、M² = 1，以及此前的厚透镜处方。接口位置移动后，自由空间传播发生变化，因此下面使用 V3 新数值。</p>
<div class="table-wrap"><table><thead><tr><th>强度 1/e² 直径／位置</th><th>Doppler</th><th>Pumping</th></tr></thead><tbody>__ROWS__</tbody></table></div>
<p>负号表示束腰在 AOM 参考点之前。当前计算的束腰位置更接近 AOM 参考点，但束径也变小了；这不代表实物效率已经提高。</p>
<figure><img src="analysis_edge_ports_v3/edge_ports_gaussian_comparison.png" alt="V2 与 V3 的束腰比较及新版双程传播"><figcaption>左图比较搬移接口前后的束腰；右图为新版的完整 D/P 往返传播。</figcaption></figure>
<details><summary>输出端模式匹配试算</summary><div class="table-wrap"><table><thead><tr><th>输出端</th><th>名义纤端间距</th><th>各输出端独立轴向重调</th></tr></thead><tbody>__COUPLING__</tbody></table></div>
<p>这些百分比只表示同轴、无损模型下的模式重合上限，不是实测入纤效率。轴向调节仍不能完全消除 EIT／波长计输出的模式尺寸失配；若需要更高耦合，后续应结合实测模式选择输出准直器或匹配透镜。未计入主光线对准误差、偏振、AOM 衍射效率、截光及镀膜损失。</p></details>
<p>AOM 内部晶体与作用面、FiberPort 完整光学处方、部分 397 nm 偏振件和波长计取样片仍有资料缺口，因此结果是带明确假设的设计计算。</p>
<p><a href="analysis_edge_ports_v3/gaussian_results_edge_ports.json">新版高斯结果、比较与假设</a></p></section>
<section><h2>完成的检查</h2><ul>
<li>新版 STEP 重新读入，__INSTANCES__ 个装配实例与清单对应。</li>
<li>基板实体有效；__PLATE_CHECKS__ 项基板与器件相交检查未发现体积穿透。</li>
<li>5 个 L 形支架与厂家 FiberPort 实体配合、4 孔轴线和名义螺钉通路检查通过。</li>
<li>5 个连接器都朝同一侧板外；新增或延长的 6 段光路通过半径 1 mm 的通道检查，未发现非目标结构遮挡。</li>
<li>D/P 核心放置变换保持 V2 数值；独立前向矩阵计算与新版高斯结果一致。</li>
<li>旧版模型与结果保留，原 Optiverse 文件未改动。</li></ul>
<p>检查覆盖当前名义实体、有限的调节端点和新增光束通道。完整紧固件、线缆护套与弯曲半径、热稳定性、加工公差及全部调节范围尚未验证。</p>
<p><a href="cad_edge_ports_v3/verification_edge_ports.json">导出与装配检查记录</a></p></section>
<section><h2>文件与版本</h2><div class="actions"><a class="button" href="cad_edge_ports_v3/397nm_DP_edge_ports.step" download>V3 STEP</a><a class="button secondary" href="cad_edge_ports_v3/397nm_DP_edge_ports.glb" download>V3 GLB</a><a class="button secondary" href="cad_edge_ports_v3/397nm_DP_gaussian_overlay.html">V3 三维高斯包络</a><a class="button secondary" href="README.md">版本、文件及复现说明</a></div><p class="small">STEP 使用 mm，GLB 使用 m。三维 HTML 包含离线查看器。仓库提供本次 V3 完整交付及其源数据；更早的 D/P 中间三维导出保留在原工作站。</p></section>'''
body=body.replace('__ROWS__',rows).replace('__COUPLING__',''.join(coupling)).replace('__INSTANCES__',str(v['exported_STEP_components'])).replace('__PLATE_CHECKS__',str(v['plate_instance_collision_check_count']))
page='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>397 nm D/P · 同侧 L 形光纤接口 V3</title><style>'+style+'</style></head><body><main>'+body+'</main></body></html>'
(ROOT/'index_edge_ports.html').write_text(page,encoding='utf-8');(ROOT/'index.html').write_text(page,encoding='utf-8')
links=re.findall(r'(?:href|src)="([^"]+)"',page)
local=[unquote(x) for x in links if not urlparse(x).scheme and not x.startswith('#')]
assert all((ROOT/x).is_file() for x in local)
assert not re.search(r'__[A-Z_]+__',page)
files=[ROOT/'index.html',ROOT/'index_edge_ports.html',*CAD.glob('*'),*(ROOT/'analysis_edge_ports_v3').glob('*')]
delivery={'version':'edge_ports_v3','entry':'index.html','version_entry':'index_edge_ports.html',
 'local_links_verified':len(local),'verified_assembly':v['passed'],
 'visual_review':'Static isometric, interface details, plan view and Gaussian plot reviewed.',
 'browser_interaction_validation':'Not repeated in this revision; offline viewer exported using the existing serializer.',
 'files':{str(p.relative_to(ROOT)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files if p.is_file()}}
(ROOT/'delivery_edge_ports_v3.json').write_text(json.dumps(delivery,ensure_ascii=False,indent=2),encoding='utf-8')
print('V3 review and default entry updated; verified links:',len(local))
