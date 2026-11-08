import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const root = path.resolve(import.meta.dirname, '../../..');
const sourceDir = path.join(root, 'layouts/397nm_schemeB_mechanical_v5');
const outDir = path.join(root, 'outputs/01a1aac9-cce6-7050-be04-70d37f5289dc');
const workDir = path.join(outDir, 'bom_work');
const sourceName = '397nm_schemeB_Thorlabs_v5.json';
const sourceText = await fs.readFile(path.join(sourceDir, sourceName), 'utf8');
const layout = JSON.parse(sourceText);
const hardware = JSON.parse(await fs.readFile(path.join(sourceDir, 'hardware_selection.json'), 'utf8'));
const sourceHash = crypto.createHash('sha256').update(sourceText).digest('hex');
const parts = layout.components;
const S = Object.fromEntries(Object.entries(hardware.sources).map(([k,v])=>[k,v[1]]));
S.lenses = 'https://www.thorlabs.de/newgrouppage9.cfm?objectgroup_id=6508&pn=LA4148-A';
const ofType = t => parts.filter(p=>p.type===t);
const refs = ps => ps.map(p=>p.sch_id || p.id.replace(/^c_/, '')).join(', ');
const selected = '已选型号';
const pending = '待定型号';
const conditional = '条件选型';
const reuse = '核对复用';
const rows = [];
function add(id, category, name, vendor, model, qty, unit, status, use, note, source, reference='') {
  rows.push({id,category,name,vendor,model,qty,unit,status,use,note,source,reference});
}
add('LSR01','光源','397 nm 激光头','TOPTICA','DL pro 397 nm，240 mm 机身',1,'台',reuse,
  '共用光源，裸激光相对参考 −240 MHz','已有激光器核对复用。按 240 × 90 mm 机身及集成隔离器预留。',S.DLpro,'laser');
add('OPT01','取样','波长计弱反射取样窗','沿用现有','熔石英窗口，型号待核对',1,'片',reuse,
  'WM 取样','沿用现有取样比。图中的立方体仅是符号，不采购 50:50 分光立方体。','方案 B v5：wm_pick','wm_pick');
add('AOM01','AOM','110 MHz 系列 AOM','Brimrose','TEM-110-25-397',2,'台',selected,
  'Doppler + Pumping 各 1','RF 分别 115 / 120 MHz，+1/+1 双程输出约 −10 / 0 MHz。驱动器另行落实。','用户确认的 AOM 方案；方案 B v5',refs(ofType('aom').filter(p=>/110/.test(p.part_number))));
add('AOM02','AOM','200 MHz 系列 AOM','Brimrose','TEM-200-50-397',3,'台',selected,
  'EIT1 / EIT2 / EIT3 各 1','RF 约 180 MHz，+1/+1 双程输出约 +120 MHz；实际失谐另行标定。','用户确认的 AOM 方案；方案 B v5',refs(ofType('aom').filter(p=>/200/.test(p.part_number))));
add('LEN01','透镜','AOM 前聚焦透镜，200 mm 级','Thorlabs','LA4102-A',2,'片',selected,
  'D / P 前聚焦各 1','Ø25.4 mm，UV 熔石英，AR 350–700 nm。目录 EFL 200.7 mm；397 nm 焦距与位置按实际光束复核。',S.lenses,refs(ofType('lens_lmr1').filter(p=>/LA4102/.test(p.part_number))));
add('LEN02','透镜','聚焦 / cat-eye 透镜，100 mm 级','Thorlabs','LA4380-A',8,'片',selected,
  '3 个 EIT 前聚焦 + 5 个 cat-eye','Ø25.4 mm，UV 熔石英，AR 350–700 nm。目录 EFL 100.3 mm；397 nm 焦距与位置按实际光束复核。',S.lenses,refs(ofType('lens_lmr1').filter(p=>/LA4380/.test(p.part_number))));
const mirrors = ofType('mirror_polaris_half');
const retro = mirrors.filter(p=>p.sch_id.startsWith('retro_'));
const turns = mirrors.filter(p=>!p.sch_id.startsWith('retro_'));
add('MIR01','反射镜片','397 nm 转向镜片','Thorlabs 优先','Ø12.7 mm，397 nm 高反，型号待定',turns.length,'片',pending,
  '19 个转向点，含 WM 3 镜和 EIT 分组镜','镜架不含镜片。需按各点实际入射角与 s/p 偏振确认 397 nm 反射率，厚度至少 2 mm。','方案 B v5：转向镜片需求',refs(turns));
add('MIR02','反射镜片','397 nm 回返镜片','Thorlabs 优先','Ø12.7 mm，近法向 397 nm 高反',retro.length,'片',pending,
  '5 个 double pass 的 retro','与转向镜片分行以核对入射角。若同一型号同时满足要求，可在采购时合并。','方案 B v5：retro 镜片需求',refs(retro));
add('POL01','波片','397 nm 半波片 HWP','Thorlabs 优先','397 nm HWP，外径 / 封装待定',ofType('hwp_half').length,'片',pending,
  '分组 1 + 分支 5 + DP 入口 5 + 入纤 6','按图保留 17 片，含 WM 入纤预留 1 片。RSP05 需要外径 12.7 mm、厚度不超过 5.8 mm 的匹配元件。','方案 B v5：HWP 点位',refs(ofType('hwp_half')));
add('POL02','波片','397 nm 四分之一波片 QWP','Thorlabs 优先','397 nm QWP，外径 / 封装待定',ofType('qwp_half').length,'片',pending,
  'DP 回返 5 + 入纤 6','按图保留 11 片，含 WM 入纤预留 1 片。PM 光纤入口需线偏振对准主轴，离子端圆偏振由板外光学设置。','方案 B v5：QWP 点位',refs(ofType('qwp_half')));
add('POL03','PBS','397 nm 偏振分光棱镜','Thorlabs 优先','397 nm PBS，尺寸 / 型号待定',ofType('pbs_half').length,'个',pending,
  '总分组 1 + 分支抽取 5 + DP 5','须确认 397 nm 的消光比、透反效率、实际座体与光轴高度。当前机械包络只是预留。','方案 B v5：PBS 点位',refs(ofType('pbs_half')));
add('CPL01','光纤耦合','可调 FiberPort，FC/APC','Thorlabs','PAF2A-5A',6,'个',conditional,
  'D / P / E1 / E2 / E3 / WM 各 1','名义 f=4.6 mm，AR 350–700 nm。内含非球面镜，不另买同一耦合透镜。最终需与实际 397 nm MFD 匹配。',S.FiberPort,refs(ofType('fiber_cage')));
add('APR01','光阑','Doppler rescue 可调光阑','Thorlabs','ELL15',1,'个',reuse,
  'D 路 0/0 rescue 与级次选择','沿用原功能。核对是否已有控制器 / 电源，不能将 ELL15 与含本体的套件重复计数。','方案 B v5：sel_D','sel_D');
add('APR02','光阑','手动级次选择 / 零级挡光件','Thorlabs 优先','孔径与机构待定',4,'个',pending,
  'P / E1 / E2 / E3 各 1','按实际零级与一级分离量选择。包含挡零级功能，不把普通孔径尺寸当作已经验证。','方案 B v5：级次选择点位',refs(ofType('iris').filter(p=>p.sch_id!=='sel_D')));
add('DMP01','挡光','UV 兼容 beam dump','Thorlabs 优先','型号待定',2,'个',pending,
  'D/P 与 EIT 分光总线尾端各 1','仅为图中 2 个末端 dump。各 AOM 杂散级次若需独立 dump，应在实装时另补。','方案 B v5：dump_A / dump_B',refs(ofType('dump')));
add('MNT01','镜架','半英寸可调反射镜架','Thorlabs','POLARIS-K05S1',24,'个',selected,
  '19 个转向 + 5 个 retro','Ø12.7 mm 镜片，最小厚度 2 mm。5/64 in 内六角调节。镜片与安装螺钉分别核对。',S.Polaris,refs(mirrors));
add('MNT02','镜座','一英寸透镜固定座','Thorlabs','LMR1',10,'个',selected,
  '2 个 LA4102-A + 8 个 LA4380-A','SM1RR 压环随附，不重复采购。8-32 安装，镜片光轴高于杆顶 22.1 mm。',S.LMR1,refs(ofType('lens_lmr1')));
add('MNT03','波片座','半英寸波片旋转座','Thorlabs','RSP05',28,'个',conditional,
  'HWP 17 + QWP 11','仅适配外径 12.7 mm、厚度 ≤5.8 mm 的波片 / 套筒。实际 397 nm 波片若用 1 in 封装，需重新选座并检查布局。',S.RSP05,refs(parts.filter(p=>['hwp_half','qwp_half'].includes(p.type))));
add('MNT04','耦合器支座','FiberPort 安装板','Thorlabs','CP08FP',6,'个',selected,
  '6 个 FiberPort','40.6 × 40.6 × 8.9 mm，8-32。FiberPort 固定用 2-56 螺钉随板提供；本方案不自动追加整套笼式杆。',S.CP08FP,refs(ofType('fiber_cage')));
add('MCH01','立杆组件','低型贯通式杆座','Thorlabs','PH082E',35,'个',selected,
  '转向镜 19 + 透镜 10 + 耦合器 6','高度 25.4 mm。只覆盖这 35 个主支承点，不包含波片 / PBS / AOM 等其余支承。',S.PH082E);
add('MCH02','立杆组件','retro 杆座','Thorlabs','PH1',5,'个',selected,
  '前缘 5 个 retro','与 TR1 + BA1S 配合。整机光轴高度需按 DL pro 出光口复核。','方案 B v5：hardware_selection.json');
add('MCH03','立杆组件','半英寸立杆，长 1 in','Thorlabs','TR1',40,'根',selected,
  '35 个低杆座 + 5 个 retro','顶端 8-32。Polaris 安装需取下顶端双头螺钉并核对沉孔紧固方式。仅计已选 40 个主支承点。','方案 B v5：hardware_selection.json');
add('MCH04','立杆组件','带 1/4-20 螺钉压叉','Thorlabs','CF125C',35,'个',selected,
  '35 个 PH082E','附带压紧螺钉，不重复计数。约 62.1 × 36.3 mm；实际方向和落孔仍需落实。',S.CF125C);
add('MCH05','底座','retro 窄底座','Thorlabs','BA1S',5,'个',selected,
  '前缘 5 个 retro','25.4 × 58.4 × 9.525 mm。底座连接和板上紧固螺钉另按实际堆叠核对。',S.BA1S);
add('MCH06','底座','额外窄底座预留','Thorlabs','BA1S',8,'个',conditional,
  '5 个 cat-eye QWP + 3 个 EIT 入口 HWP','额外 8 个为候选，需短立杆组合与波片光轴高确认后再定。它们属于 28 个波片点位，不是另外 8 个光学点。',S.BA1S);
add('FBR01','光纤','Doppler 非保偏跳线','Thorlabs 候选','P3-305A-FC-1（历史型号候选）',1,'条',conditional,
  'D 路，板端 FC/APC','历史目录范围 320–430 nm，1 m。当前供货与实际长度未核实，型号尚不可直接下单。',S.SM_fiber);
add('FBR02','光纤','397 nm 保偏单模跳线','供应商待定','397 nm UV PM，板端 FC/APC',4,'条',pending,
  'P + E1 / E2 / E3 各 1','需明确保证 397 nm 单模与保偏，给出 MFD、消光比、长度及两端接头。Thorlabs PM-S350-HP 已停产，不列现货 SKU。',S.PM_discontinued);
add('FBR03','光纤','wavemeter 跳线','供应商待定','板端 FC/APC，仪器端待定',1,'条',pending,
  'WM','仪器端按实际波长计确认。若为 FC/PC，用匹配混合跳线；不要将 APC 与 PC 端面直接对接。','方案 B v5：波长计连接需求');
add('BRD01','平台','36 × 24 in 蜂窝板','现有 / 供应商待定','914.4 × 609.6 mm，1/4-20',1,'块',reuse,
  'DL pro + 5 DP + 6 入纤端','按英制孔阵规划。具体板型、厚度与支承方式未定，库存需核对。','用户确认的平台尺寸与螺纹');

assert.equal(rows.length,29);
assert.equal(parts.length,93);
assert.equal(mirrors.length,24);
assert.equal(retro.length,5);
assert.equal(turns.length,19);
assert.equal(ofType('hwp_half').length,17);
assert.equal(ofType('qwp_half').length,11);
assert.equal(ofType('pbs_half').length,11);
assert.equal(ofType('lens_lmr1').length,10);
assert.equal(ofType('fiber_cage').length,6);
const hwQty = model => hardware.items.find(v=>v.model===model)?.quantity;
for (const id of ['MNT01','MNT02','MNT03','MNT04','MCH01','MCH02','MCH03','MCH04','MCH05']) {
  const r=rows.find(x=>x.id===id); assert.equal(r.qty, hwQty(r.model));
}
assert.equal(hwQty('BA1S (additional candidates)'),8);

const bomById = Object.fromEntries(rows.map(r=>[r.id,r]));
function mapping(p) {
  switch(p.type) {
    case 'laser': return ['LSR01',''];
    case 'bs': return ['OPT01',''];
    case 'aom': return [/110/.test(p.part_number)?'AOM01':'AOM02',''];
    case 'lens_lmr1': return [/LA4102/.test(p.part_number)?'LEN01':'LEN02','MNT02'];
    case 'mirror_polaris_half': return [p.sch_id.startsWith('retro_')?'MIR02':'MIR01','MNT01'];
    case 'hwp_half': return ['POL01','MNT03'];
    case 'qwp_half': return ['POL02','MNT03'];
    case 'pbs_half': return ['POL03',''];
    case 'fiber_cage': return ['CPL01','MNT04'];
    case 'iris': return [p.sch_id==='sel_D'?'APR01':'APR02',''];
    case 'dump': return ['DMP01',''];
    default: throw new Error('Unmapped type '+p.type);
  }
}
const opticalCounts={};
const mountCounts={};
for(const p of parts){const [o,m]=mapping(p); opticalCounts[o]=(opticalCounts[o]||0)+1; if(m)mountCounts[m]=(mountCounts[m]||0)+1;}
for(const [id,n] of Object.entries({...opticalCounts,...mountCounts})) assert.equal(bomById[id].qty,n,id);
assert.equal(Object.values(opticalCounts).reduce((a,b)=>a+b,0),93);
function channel(p){const id=p.sch_id; const m=id.match(/_(D|P|E1|E2|E3|WM)$/); return m ? ({D:'Doppler',P:'Pumping',E1:'EIT1',E2:'EIT2',E3:'EIT3',WM:'Wavemeter'}[m[1]]) : id.startsWith('wm_') ? 'Wavemeter' : id==='dump_A'?'D/P 共用': ['eit_feed','dump_B'].includes(id)?'EIT 共用':'共用前端';}
function support(p){if(p.type==='mirror_polaris_half')return p.sch_id.startsWith('retro_')?'TR1 + PH1 + BA1S':'TR1 + PH082E + CF125C';if(['lens_lmr1','fiber_cage'].includes(p.type))return 'TR1 + PH082E + CF125C'; if(['hwp_half','qwp_half'].includes(p.type)) return /^q_(D|P|E1|E2|E3)$/.test(p.sch_id)||/^h_E[123]$/.test(p.sch_id)?'BA1S 候选；短杆组合待定':'立杆 / 杆座 / 压紧件待定';return '安装配套待核对';}

const gapRows = [
 ['G01','波片支承',28,'点位','立杆 / 杆座 / 压紧件','短立杆及光轴堆叠待定。含 8 个 BA1S 候选位置，不能再重复加 8 套。','POL01 / POL02 / MNT03 / MCH06','待确认'],
 ['G02','PBS 支承',11,'点位','PBS 夹持座及立杆','先确认 PBS 实体尺寸与底面安装孔，再定底座和立杆。','POL03','待确认'],
 ['G03','AOM 安装',5,'点位','底座 / 调节 / 散热','需要 Brimrose 实物图纸、光轴高度、SMA 方向和散热要求。','AOM01 / AOM02','待确认'],
 ['G04','级次选择支承',5,'点位','4 个手动件 + ELL15 支座','确认零级分离、遮挡与 rescue 开口位置。','APR01 / APR02','待确认'],
 ['G05','beam dump 安装',2,'点位','本体与支承','根据所选 dump 的安装方式确定，勿默认再加一套 TR1。','DMP01','待确认'],
 ['G06','取样窗支承',1,'点位','窗口座及立杆','先核对现有窗口和支承是否可复用。','OPT01','待确认'],
 ['G07','激光头固定',1,'点位','机身紧固 / 必要的高度适配','按实际 DL pro 底孔和出光高度固定，不按单根立杆计。','LSR01','待确认'],
 ['G08','镜架紧固',24,'个镜架','8-32 沉孔紧固螺钉','核对每个镜架与 TR1 的连接螺钉长度和啮合量，勿直接把 TR1 顶端双头螺钉计为可用。','MNT01 / MCH03','待确认'],
 ['G09','底座紧固',5,'个确定底座','BA1S 到 PH1 / 平台的螺钉','数量和长度由连接方式、孔位与堆叠确定。额外 8 个候选底座配套在定型后补。','MCH02 / MCH05 / MCH06','待确认'],
 ['G10','AOM RF 驱动',5,'通道','频率源 / 放大 / 开关 / 幅度控制','110 系列需覆盖 115 / 120 MHz，200 系列覆盖约 180 MHz。功率、接口和是否已含驱动器待核对。','AOM01 / AOM02','待确认'],
 ['G11','RF 连接与供电',5,'通道','同轴线 / 电源 / 接地','连接头、线长、功率、终端和供电数量待驱动架构确定；5 指通道，不代表只买 5 根线。','AOM01 / AOM02','待确认'],
 ['G12','ELL15 驱动',1,'通道','控制器 / 电源 / 通信线','先盘点已有组件，套件若含 ELL15 本体不重复采购。','APR01','待确认'],
 ['G13','六条光纤规格',6,'条','长度 / 端头 / MFD / PM 指标','数量已列入 FBR01–03，不额外加购 6 条。先明确板端到各目标的实际走线。','FBR01 / FBR02 / FBR03','待确认'],
 ['G14','附加杂散光处理',null,'按实装','零级 / 未用级次挡光','图中已列 2 个总线末端 dump。AOM 未用级次的独立 dump 数量需实装检查。','DMP01 / APR01 / APR02','待确认'],
];
assert.equal(gapRows.slice(0,7).reduce((s,r)=>s+r[2],0),53);

const wb = Workbook.create();
const bom = wb.worksheets.add('采购汇总');
const detail = wb.worksheets.add('光路明细');
const gaps = wb.worksheets.add('待确认配套');
const color={dark:'#243746',line:'#CBD5E1',pale:'#F2F5F7',input:'#FFF3CD',orange:'#9A5B00',ink:'#25313A',blue:'#355D7A'};
function base(sheet,lastCell){sheet.showGridLines=false;sheet.getRange('A1:'+lastCell).format.font={name:'Arial',size:10,color:color.ink};sheet.getRange('A1:'+lastCell).format.verticalAlignment='center';sheet.getRange('A1:'+lastCell).format.rowHeight=26;}
function title(sheet,text){sheet.getRange('A2').values=[[text]];sheet.getRange('A2').format.font={name:'Arial',size:15,bold:true,color:color.dark};sheet.getRange('A2').format.rowHeight=31;sheet.getRange('A3:M3').format.borders={bottom:{style:'thin',color:color.line}};}
function widths(sheet,cols){for(const [c,w] of Object.entries(cols))sheet.getRange(`${c}:${c}`).format.columnWidth=w;}
function header(sheet,range){sheet.getRange(range).format={fill:color.dark,font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},horizontalAlignment:'center',verticalAlignment:'center',wrapText:true,rowHeight:32,borders:{insideVertical:{style:'thin',color:'#FFFFFF'}}};}
function stripes(sheet,start,end,lastCol){for(let r=start;r<=end;r++)if((r-start)%2===1)sheet.getRange(`A${r}:${lastCol}${r}`).format.fill=color.pale;}

base(bom,'P40'); title(bom,'397 nm 方案 B v5 采购 BOM');bom.tabColor=color.dark;
widths(bom,{A:10,B:13,C:28,D:16,E:40,F:10,G:8,H:15,I:12,J:12,K:14,L:16,M:15,N:48,O:125,P:88});
bom.getRange('L2').values=[[new Date('2026-11-07T00:00:00Z')]];bom.getRange('L2').setNumberFormat('yyyy-mm-dd');
bom.getRange('A4').values=[['物料条目']];bom.getRange('C4').formulas=[['=COUNTA(A9:A37)']];
bom.getRange('E4').values=[['光学点位']];bom.getRange('F4').formulas=[["=COUNTA('光路明细'!A7:A99)"]];
bom.getRange('I4').values=[['已填单价']];bom.getRange('K4').formulas=[['=COUNT(K9:K37)']];
bom.getRange('A5').values=[['黄色列供填写：已有可用库存、单价（统一 USD）及采购进度。未填写库存时，需购数量保持空白。']];
bom.getRange('A6').values=[['数量来自当前 v5 布局及支承清单；已选型号仍需核对交期。条件选型与待定型号尚不能直接下单。']];
bom.getRange('A5:M6').format.font={name:'Arial',size:10,color:'#536371'};
bom.getRange('A8:M8').values=[['BOM ID','类别','物料名称','厂商','型号 / 规格','设计用量','单位','型号状态','已有可用','需购数量','单价 USD','金额 USD','采购进度']];
header(bom,'A8:M8');
bom.getRange('N8:P8').values=[['用途 / 范围','采购前确认','来源']];
header(bom,'N8:P8');
const data = rows.map(r=>[r.id,r.category,r.name,r.vendor,r.model,r.qty,r.unit,r.status,null,null,null,null,'未盘点']);
bom.getRange('A9:M37').values=data;
bom.getRange('N9:O37').values=rows.map(r=>[r.use,r.note]);
bom.getRange('P9:P37').values=rows.map(r=>[r.source]);
bom.getRange('P9:P37').format.wrapText=true;
for(let i=0;i<rows.length;i++)if(rows[i].source.length>85)bom.getRange(`A${i+9}:P${i+9}`).format.rowHeight=42;
stripes(bom,9,37,'M');
for(const c of ['I','K','M'])bom.getRange(`${c}9:${c}37`).format.fill=color.input;
bom.getRange('J9').formulas=[['=IF(OR(ISBLANK(F9),ISBLANK(I9)),"",MAX(0,F9-I9))']];bom.getRange('J9:J37').fillDown();
bom.getRange('L9').formulas=[['=IF(AND(ISNUMBER(J9),ISNUMBER(K9)),J9*K9,"")']];bom.getRange('L9:L37').fillDown();
bom.getRange('F9:F37').setNumberFormat('0');bom.getRange('I9:J37').setNumberFormat('0');bom.getRange('K9:L37').setNumberFormat('#,##0.00');
bom.getRange('F9:L37').format.horizontalAlignment='right';bom.getRange('G9:H37').format.horizontalAlignment='left';
bom.getRange('I9:I37').dataValidation={rule:{type:'whole',operator:'greaterThanOrEqual',formula1:0}};
bom.getRange('K9:K37').dataValidation={rule:{type:'decimal',operator:'greaterThanOrEqual',formula1:0}};
bom.getRange('M9:M37').dataValidation={rule:{type:'list',values:['未盘点','待询价','待下单','已下单','已到货','复用确认','暂缓']}};
bom.getRange('H9:H37').conditionalFormats.add('containsText',{text:'待定',format:{fill:'#FCE9DB',font:{color:'#92400E'}}});
bom.getRange('H9:H37').conditionalFormats.add('containsText',{text:'条件',format:{fill:'#FFF2DB',font:{color:'#92400E'}}});
bom.getRange('H9:H37').conditionalFormats.add('containsText',{text:'复用',format:{fill:'#E8EFF6',font:{color:'#355D7A'}}});
bom.tables.add('A8:P37',true,'ProcurementBOM').showFilterButton=true;
bom.getRange('J39').values=[['已填金额小计']];bom.getRange('L39').formulas=[['=IF(COUNT(L9:L37)=0,"",SUM(L9:L37))']];bom.getRange('L39').setNumberFormat('#,##0.00');
bom.getRange('J39:L39').format.borders={top:{style:'thin',color:color.line}};bom.getRange('J39:L39').format.font.bold=true;
bom.getRange('N39').values=[['仅汇总已填金额的行，不代表完整项目预算。']];
bom.freezePanes.freezeRows(8);bom.freezePanes.freezeColumns(1);

base(detail,'L99'); title(detail,'方案 B v5 光学点位与 BOM 对照');
widths(detail,{A:19,B:14,C:28,D:12,E:12,F:45,G:30,H:12,I:12,J:12,K:44,L:98});
detail.getRange('A4').values=[['来源：397nm_schemeB_Thorlabs_v5.json；每行一个光学点位，共 93 个。镜片与镜座分别映射，组合项不重复计数。']];
detail.getRange('A6:K6').values=[['点位 ID','光路','图中标签','光学 BOM ID','镜座 BOM ID','光学型号 / 规格','镜座型号','X (mm)','Y (mm)','朝向 (deg)','当前支承']];header(detail,'A6:K6');
const detailRows=parts.map(p=>{const [o,m]=mapping(p);return[p.sch_id,channel(p),p.label,o,m,bomById[o].model,m?bomById[m].model:'',p.x,p.y,p.angle,support(p)];});
detail.getRange('A7:K99').values=detailRows;stripes(detail,7,99,'K');detail.getRange('H7:J99').setNumberFormat('0.0');detail.getRange('H7:J99').format.horizontalAlignment='right';
detail.getRange('L6').values=[['布局原始型号字段']];header(detail,'L6');
detail.getRange('L7:L99').values=parts.map(p=>[p.part_number]);
detail.tables.add('A6:L99',true,'OpticalPositions').showFilterButton=true;detail.freezePanes.freezeRows(6);detail.freezePanes.freezeColumns(1);

base(gaps,'L41'); title(gaps,'待确认配套与设计基准');gaps.tabColor='#738896';
widths(gaps,{A:10,B:25,C:12,D:14,E:55,F:18,G:125,H:44,I:3,J:42,K:16,L:20});
gaps.getRange('A4').values=[['已选主支承覆盖 40 个点位；G01–G07 列出其余 53 个点位。此表数量按“点位 / 通道”统计，不直接等于零件采购数量。']];
gaps.getRange('A6:F6').values=[['编号','待确认项','涉及数量','计量口径','待补物料 / 参数','确认进度']];header(gaps,'A6:F6');
gaps.getRange('G6:H6').values=[['完成条件 / 避免重复计数','关联 BOM']];header(gaps,'G6:H6');
gaps.getRange('A7:F20').values=gapRows.map(r=>[r[0],r[1],r[2],r[3],r[4],r[7]]);stripes(gaps,7,20,'F');
gaps.getRange('G7:H20').values=gapRows.map(r=>[r[5],r[6]]);
gaps.getRange('F7:F20').format.fill=color.input;gaps.getRange('F7:F20').dataValidation={rule:{type:'list',values:['待确认','已确认','不适用']}};
gaps.tables.add('A6:H20',true,'PendingHardware').showFilterButton=true;
gaps.getRange('A23').values=[['设计基准与数量范围']];gaps.getRange('A23').format.font={name:'Arial',size:12,bold:true,color:color.dark};
gaps.getRange('A25:E25').values=[['项次','参数 / 范围','数值','单位','含义']];header(gaps,'A25:E25');
const basis=[
 ['B01','裸激光参考失谐',-240,'MHz','频率基准沿用用户确认版本'],
 ['B02','Doppler RF',115,'MHz','+1/+1 双程输出相对参考 −10 MHz'],
 ['B03','Pumping RF',120,'MHz','+1/+1 双程输出相对参考 0 MHz'],
 ['B04','EIT RF 初值',180,'MHz','三路初值，+1/+1 输出约 +120 MHz'],
 ['B05','入射束 1/e² 直径假设',1,'mm','近准直，仅为透镜初选假设，尚未测量'],
 ['B06','板长',914.4,'mm','36 in，1/4-20 英制孔阵'],
 ['B07','板宽',609.6,'mm','24 in'],
 ['B08','板上入纤端',6,'个','5 个科学光路 + 1 个 wavemeter'],
 ['B09','板上 CYL 柱面镜',0,'片','已按本版方案移除'],
 ['B10','已选主支承点',40,'点','19 转向镜 + 5 retro + 10 透镜 + 6 耦合器'],
 ['B11','其余安装点',53,'点','见 G01–G07，安装件不能按同一种杆座直接乘 53'],
 ['B12','trap 旁出纤准直器',null,'本表未计','当前范围只含这块板上的入纤端'],
];
gaps.getRange('A26:E37').values=basis;stripes(gaps,26,37,'E');gaps.getRange('C26:C37').setNumberFormat('0.0');gaps.getRange('C33:C36').setNumberFormat('0');
gaps.getRange('G25').values=[['保留的离子端需求']];gaps.getRange('G25').format.font.bold=true;
gaps.getRange('G26:G31').values=[['Doppler：冷却约 26 µW，读出约 270 µW，主路满功率约 400 µW。'],['Pumping：工作约 20 µW，满功率约 200 µW。'],['原始两路离子处束腰约 60 µm，保留原文口径。'],['Rescue：约 1 mW，按当前裸激光参考为 −240 MHz。'],['上述为保留需求；当前 BOM 不证明耦合效率或离子端功率已经达到。'],['机械包络审查未替代完整安装孔位、三维堆叠和现场调节验证。']];
gaps.freezePanes.freezeRows(6);gaps.freezePanes.freezeColumns(1);

// Exercise blank, zero and partial-stock cases, then restore every input.
const rIndex=9+rows.findIndex(r=>r.id==='CPL01');
function value(address){return bom.getRange(address).values[0][0];}
wb.recalculate();
assert.ok(value(`J${rIndex}`)==='' || value(`J${rIndex}`)===null);
bom.getRange(`I${rIndex}`).values=[[2]];bom.getRange(`K${rIndex}`).values=[[100]];wb.recalculate();
assert.equal(value(`J${rIndex}`),4);assert.equal(value(`L${rIndex}`),400);assert.equal(value('L39'),400);
bom.getRange(`I${rIndex}`).values=[[0]];wb.recalculate();assert.equal(value(`J${rIndex}`),6);
bom.getRange(`K${rIndex}`).values=[[0]];wb.recalculate();assert.equal(value(`L${rIndex}`),0);
bom.getRange(`I${rIndex}`).values=[[8]];wb.recalculate();assert.equal(value(`J${rIndex}`),0);
bom.getRange(`I${rIndex}`).clear({applyTo:'contents'});bom.getRange(`K${rIndex}`).clear({applyTo:'contents'});wb.recalculate();
assert.equal(value('C4'),29);assert.equal(value('F4'),93);assert.equal(value('K4'),0);
assert.ok(value('L39')==='' || value('L39')===null);
for(const [name,end] of [['采购汇总','P40'],['光路明细','L99'],['待确认配套','L41']]) {
  const all=wb.worksheets.getItem(name).getRange('A1:'+end).values;
  for(const row of all)for(const v of row)if(typeof v==='string') assert.ok(!/^#(REF!|DIV\/0!|VALUE!|NAME\?|N\/A|NUM!|NULL!|SPILL!|CALC!)/.test(v),name+': '+v);
}
const inspection = await wb.inspect({kind:'region',sheetId:'采购汇总',range:'I19:M22',maxChars:2200,tableMaxRows:5,tableMaxCols:5});
await fs.writeFile(path.join(workDir,'inspection.ndjson'),inspection.ndjson);
const errors = await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:100},maxChars:2500,summary:'BOM formula scan'});
await fs.writeFile(path.join(workDir,'formula_errors.ndjson'),errors.ndjson);
const previews=[['采购汇总','A1:M19','bom_top'],['采购汇总','A20:M39','bom_lower'],['采购汇总','N8:P37','bom_notes'],['光路明细','A1:K20','positions'],['待确认配套','A1:H20','pending'],['待确认配套','A23:G37','basis']];
for(const [sheetName,range,filename] of previews){const png=await wb.render({sheetName,range,scale:1.4,format:'png'});await fs.writeFile(path.join(workDir,filename+'.png'),new Uint8Array(await png.arrayBuffer()));}
const output=path.join(outDir,'397nm_方案B_v5_BOM.xlsx');
const blob=await SpreadsheetFile.exportXlsx(wb);await blob.save(output);
await fs.writeFile(path.join(workDir,'bom_normalized.json'),JSON.stringify({sourceName,sourceHash,rows,detail:detailRows,pending:gapRows},null,2));
const finalHash=crypto.createHash('sha256').update(await fs.readFile(path.join(sourceDir,sourceName))).digest('hex');assert.equal(finalHash,sourceHash);
const result={output,sourceName,sourceHash,source_unchanged:true,bom_rows:rows.length,optical_positions:parts.length,pending_rows:gapRows.length,selected_main_supports:40,remaining_positions:53,formula_tests:'blank / zero / partial stock / stock exceeding need / missing price restored',final_inventory_inputs_blank:true,final_price_inputs_blank:true,formula_errors:errors.ndjson};
await fs.writeFile(path.join(workDir,'verification.json'),JSON.stringify(result,null,2));
console.log(JSON.stringify(result,null,2));
