import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const outDir=path.resolve(import.meta.dirname, '..');
const workDir=path.join(outDir,'bom_work');
const input=path.join(outDir,'397nm_方案B_v5_BOM.xlsx');
const output=path.join(outDir,'397nm_Scheme_B_v5_BOM_EN.xlsx');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
const bom=wb.worksheets.getItem('采购汇总');
const detail=wb.worksheets.getItem('光路明细');
const gaps=wb.worksheets.getItem('待确认配套');
const sourceHash=crypto.createHash('sha256').update(await fs.readFile(input)).digest('hex');
const before=[bom,detail,gaps].map(s=>({name:s.name,values:s.getUsedRange().values,formulas:s.getUsedRange().formulas}));
const translations={};
function set(sheet,range,values){
 const old=sheet.getRange(range).values;
 for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++){
  const a=old[r]?.[c],b=values[r][c]; if(typeof a==='string'&&/[\u3400-\u9fff]/.test(a)&&typeof b==='string')translations[a]=b;
 }
 sheet.getRange(range).values=values;
}
function one(sheet,cell,text){set(sheet,cell,[[text]]);}
const status={'已选型号':'Selected model','待定型号':'Model TBD','条件选型':'Conditional selection','核对复用':'Confirm reuse'};
const progress={'未盘点':'Inventory not checked','待询价':'Awaiting quotation','待下单':'To order','已下单':'Ordered','已到货':'Received','复用确认':'Reuse confirmed','暂缓':'On hold'};
const review={'待确认':'To confirm','已确认':'Confirmed','不适用':'Not applicable'};
const units={'台':'unit','片':'optic','个':'ea','根':'post','条':'cable','块':'board'};
// Row-specific English text; quantities and part-number identifiers remain in the imported workbook.
const english={
 LSR01:['Laser source','397 nm laser head','TOPTICA','DL pro 397 nm; 240 mm housing',
  'Shared source; bare-laser offset −240 MHz',
  'Confirm reuse of the existing laser. Allow for a 240 × 90 mm housing with the integrated isolator.'],
 OPT01:['Pickoff','Weak-reflection wavemeter pickoff','Existing hardware','Fused-silica window; model to confirm',
  'Wavemeter sampling',
  'Retain the existing pickoff ratio. The cube symbol in the layout represents the window, not a 50:50 beamsplitter cube.'],
 AOM01:['AOM','110 MHz series AOM','Brimrose','TEM-110-25-397',
  'One each for Doppler and pumping',
  'RF: 115 / 120 MHz for Doppler / pumping. +1/+1 double-pass output offsets: approximately −10 / 0 MHz. RF drivers require separate confirmation.'],
 AOM02:['AOM','200 MHz series AOM','Brimrose','TEM-200-50-397',
  'One each for EIT1, EIT2 and EIT3',
  'RF: approximately 180 MHz. +1/+1 double-pass output offset: approximately +120 MHz. Calibrate the operating detuning separately.'],
 LEN01:['Lens','Pre-AOM focusing lens, 200 mm class','Thorlabs','LA4102-A',
  'One focusing lens each for D and P',
  'Ø25.4 mm UV fused silica; AR 350–700 nm. Catalog EFL: 200.7 mm. Check the focal length at 397 nm and placement against the measured beam.'],
 LEN02:['Lens','Focusing / cat-eye lens, 100 mm class','Thorlabs','LA4380-A',
  '3 EIT focusing lenses + 5 cat-eye lenses',
  'Ø25.4 mm UV fused silica; AR 350–700 nm. Catalog EFL: 100.3 mm. Check the focal length at 397 nm and placement against the measured beam.'],
 MIR01:['Mirror optic','397 nm steering mirror optic','Thorlabs preferred','Ø12.7 mm HR at 397 nm; model TBD',
  '19 steering positions, including 3 WM mirrors and the EIT feed mirror',
  'Mirror mounts do not include optics. Verify 397 nm reflectivity at each incidence angle and for the applicable s/p polarization. Minimum thickness: 2 mm.'],
 MIR02:['Mirror optic','397 nm retro mirror optic','Thorlabs preferred','Ø12.7 mm HR at 397 nm; near normal incidence',
  'Retro mirror in each of the 5 double passes',
  'Listed separately from steering optics to check incidence-angle compatibility. Combine purchasing lines if one model satisfies both requirements.'],
 POL01:['Waveplate','397 nm half-wave plate (HWP)','Thorlabs preferred','397 nm HWP; diameter / package TBD',
  '1 group splitter + 5 taps + 5 DP inputs + 6 fiber inputs',
  'Retain all 17 layout positions, including 1 WM-input allowance. RSP05 requires a compatible optic/cell with 12.7 mm outer diameter and thickness ≤5.8 mm.'],
 POL02:['Waveplate','397 nm quarter-wave plate (QWP)','Thorlabs preferred','397 nm QWP; diameter / package TBD',
  '5 DP returns + 6 fiber inputs',
  'Retain all 11 positions, including 1 WM-input allowance. Launch linear polarization along a PM-fiber principal axis; set circular polarization near the ions with downstream optics.'],
 POL03:['PBS','397 nm polarizing beamsplitter','Thorlabs preferred','397 nm PBS; size / model TBD',
  '1 group splitter + 5 taps + 5 DP PBSs',
  'Confirm extinction ratio, transmission/reflection at 397 nm, housing dimensions and optical-axis height. The current mechanical envelope is an allowance.'],
 CPL01:['Fiber coupling','Adjustable FiberPort, FC/APC','Thorlabs','PAF2A-5A',
  'One each for D, P, E1, E2, E3 and WM',
  'Nominal f=4.6 mm; AR 350–700 nm. The aspheric lens is included; do not order it again. Verify mode matching to the actual fiber MFD at 397 nm.'],
 APR01:['Aperture','Adjustable Doppler rescue aperture','Thorlabs','ELL15',
  'D-channel 0/0 rescue and order selection',
  'Retain the existing function. Check available controller and power supply. Avoid counting an ELL15 twice if a selected kit includes the aperture.'],
 APR02:['Aperture','Manual order selector / zero-order stop','Thorlabs preferred','Aperture and mechanism TBD',
  'One each for P, E1, E2 and E3',
  'Select from the actual zero-/first-order separation. The assembly must block the zero order; compatibility is not established by a nominal iris diameter alone.'],
 DMP01:['Beam dump','UV-compatible beam dump','Thorlabs preferred','Model TBD',
  'One at each D/P and EIT distribution-bus end',
  'Counts only the 2 terminal dumps shown. Add separate dumps for unwanted AOM orders where required during installation.'],
 MNT01:['Mirror mount','1/2 in kinematic mirror mount','Thorlabs','POLARIS-K05S1',
  '19 steering mirrors + 5 retro mirrors',
  'For Ø12.7 mm optics, minimum thickness 2 mm. Adjustment uses a 5/64 in hex key. Check optics and mounting screws separately.'],
 MNT02:['Lens mount','1 in fixed lens mount','Thorlabs','LMR1',
  '2 LA4102-A + 8 LA4380-A lenses',
  'SM1RR retaining ring is included; do not order it again. 8-32 mounting thread. Optical axis is 22.1 mm above the post top.'],
 MNT03:['Waveplate mount','1/2 in rotation mount','Thorlabs','RSP05',
  '17 HWPs + 11 QWPs',
  'Conditional on an optic/cell with 12.7 mm outer diameter and thickness ≤5.8 mm. If the actual 397 nm waveplate uses a 1 in housing, reselect the mount and check the layout.'],
 MNT04:['Coupler mount','FiberPort mounting plate','Thorlabs','CP08FP',
  '6 FiberPorts',
  '40.6 × 40.6 × 8.9 mm; 8-32 mounting. FiberPort attachment uses the supplied 2-56 screws. This post-mounted scheme does not require a full set of cage rods by default.'],
 MCH01:['Post hardware','Low-profile through-hole post holder','Thorlabs','PH082E',
  '19 steering mirrors + 10 lenses + 6 couplers',
  'Height: 25.4 mm. Covers these 35 main support positions only; waveplate, PBS, AOM and other supports are separate.'],
 MCH02:['Post hardware','Retro-mirror post holder','Thorlabs','PH1',
  '5 retro mirrors along the front edge',
  'Used with TR1 and BA1S. Confirm the system optical-axis height against the actual DL pro output.'],
 MCH03:['Post hardware','Ø1/2 in post, 1 in long','Thorlabs','TR1',
  '35 low-profile holders + 5 retro supports',
  '8-32 top thread. Remove the top stud for the Polaris counterbore connection and verify the fastening method. Counts only the 40 selected main support positions.'],
 MCH04:['Post hardware','Clamping fork with 1/4-20 screw','Thorlabs','CF125C',
  '35 PH082E holders',
  'Captive clamping screw included; do not duplicate it. Approximately 62.1 × 36.3 mm. Confirm orientation and actual breadboard-hole alignment.'],
 MCH05:['Base','Narrow base for retro mirrors','Thorlabs','BA1S',
  '5 retro mirrors along the front edge',
  '25.4 × 58.4 × 9.525 mm. Confirm base-to-holder and breadboard fasteners against the actual mechanical stack.'],
 MCH06:['Base','Additional narrow-base allowance','Thorlabs','BA1S',
  '5 cat-eye QWPs + 3 EIT input HWPs',
  'These 8 additional bases are candidates. Confirm short-post stacks and waveplate axis heights before finalizing. They serve existing waveplate positions, not 8 extra optical positions.'],
 FBR01:['Fiber','Doppler non-PM fiber patch cable','Thorlabs candidate','P3-305A-FC-1 (historical candidate)',
  'D channel; board end FC/APC',
  'Historical catalog range: 320–430 nm; length: 1 m. Current availability and required length are unverified. Do not order from this preliminary selection alone.'],
 FBR02:['Fiber','397 nm PM single-mode patch cable','Supplier TBD','397 nm UV PM; board end FC/APC',
  'One each for P, E1, E2 and E3',
  'Require guaranteed single-mode and PM operation at 397 nm, with MFD, extinction ratio, length and both connectors specified. Thorlabs PM-S350-HP is discontinued and is not listed as a current SKU.'],
 FBR03:['Fiber','Wavemeter patch cable','Supplier TBD','Board end FC/APC; instrument end TBD',
  'Wavemeter',
  'Match the instrument end to the actual wavemeter. Use a hybrid patch cable if it has an FC/PC port; do not directly mate APC and PC end faces.'],
 BRD01:['Breadboard','36 × 24 in honeycomb breadboard','Existing / supplier TBD','914.4 × 609.6 mm; 1/4-20 holes',
  'DL pro + 5 DPs + 6 fiber inputs',
  'Imperial mounting-hole grid assumed. Breadboard model, thickness and support arrangement remain to be specified; check existing inventory.'],
};

one(bom,'A2','397 nm Laser System: Scheme B v5 BOM');
one(bom,'A4','Line items');one(bom,'E4','Optical positions');one(bom,'I4','Priced lines');
one(bom,'A5','Yellow fields: usable inventory, unit price (USD), and purchasing status. Quantity to order stays blank until inventory is entered.');
one(bom,'A6','Quantities follow the v5 layout and support list. Verify lead times; conditional selections and TBD models require further confirmation before ordering.');
const bomHeaders=['BOM ID','Category','Item','Manufacturer','Model / specification','Design qty','Unit','Selection status','Usable stock','Qty to order','Unit price (USD)','Line total (USD)','Purchasing status','Use / scope','Items to confirm before ordering','Source'];
set(bom,'A8:P8',[bomHeaders]);
const originalBom=bom.getRange('A9:P37').values;
for(let i=0;i<originalBom.length;i++){
 const r=originalBom[i],row=i+9,e=english[r[0]];assert.ok(e,r[0]);
 set(bom,`B${row}:E${row}`,[e.slice(0,4)]);
 one(bom,`G${row}`,units[r[6]]||r[6]);one(bom,`H${row}`,status[r[7]]||r[7]);one(bom,`M${row}`,progress[r[12]]||r[12]);
 set(bom,`N${row}:O${row}`,[[e[4],e[5]]]);
 if(typeof r[15]==='string'&&/[\u3400-\u9fff]/.test(r[15])){
  const src=r[15].includes('AOM')?'Agreed AOM selection; Scheme B v5':r[0]==='BRD01'?'Agreed breadboard dimensions and mounting thread':r[15].includes('hardware_selection')?'Scheme B v5: hardware_selection.json':`Scheme B v5: ${r[0]} design requirement`;
  one(bom,`P${row}`,src);
 }
}
one(bom,'J39','Priced-line subtotal');one(bom,'N39','Includes only lines with entered costs; this is not the complete project budget.');
bom.getRange('M9:M37').dataValidation={rule:{type:'list',values:Object.values(progress)}};
bom.getRange('H9:H37').conditionalFormats.deleteAll();
bom.getRange('H9:H37').conditionalFormats.add('containsText',{text:'TBD',format:{fill:'#FCE9DB',font:{color:'#92400E'}}});
bom.getRange('H9:H37').conditionalFormats.add('containsText',{text:'Conditional',format:{fill:'#FFF2DB',font:{color:'#92400E'}}});
bom.getRange('H9:H37').conditionalFormats.add('containsText',{text:'reuse',format:{fill:'#E8EFF6',font:{color:'#355D7A'}}});
for(const [c,w]of Object.entries({B:19,C:38,D:24,E:51,H:25,I:15,J:17,K:18,L:18,M:25,N:63}))bom.getRange(`${c}:${c}`).format.columnWidth=w;
for(const c of ['C','D','E','N','O'])bom.getRange(`${c}9:${c}37`).format.wrapText=true;
bom.getRange('A8:P8').format.rowHeight=42;
bom.getRange('A9:P37').format.rowHeight=42;
bom.getRange('J39').format.wrapText=true;bom.getRange('J39:L39').format.rowHeight=32;

one(detail,'A2','Scheme B v5: Optical Positions and BOM References');
one(detail,'A4','Source: 397nm_schemeB_Thorlabs_v5.json. Each of the 93 rows is one optical position. Optics and mounts have separate BOM references.');
const detailHeaders=['Position ID','Beam path','Layout label','Optic BOM ID','Mount BOM ID','Optic model / specification','Mount model','X (mm)','Y (mm)','Angle (deg)','Support assembly','Original layout model field'];
set(detail,'A6:L6',[detailHeaders]);
const pathMap={'D/P 共用':'Shared D/P','EIT 共用':'Shared EIT','共用前端':'Shared front end'};
const supportMap={'安装配套待核对':'Mounting hardware to confirm','立杆 / 杆座 / 压紧件待定':'Post / holder / clamp TBD','BA1S 候选；短杆组合待定':'BA1S candidate; short-post stack TBD'};
const originalDetail=detail.getRange('A7:L99').values;
for(let i=0;i<originalDetail.length;i++){
 const r=originalDetail[i],row=i+7;one(detail,`B${row}`,pathMap[r[1]]||r[1]);one(detail,`F${row}`,english[r[3]][3]);one(detail,`K${row}`,supportMap[r[10]]||r[10]);
}
detail.getRange('D:D').format.columnWidth=15;detail.getRange('E:E').format.columnWidth=15;
detail.getRange('F:F').format.columnWidth=53;detail.getRange('K:K').format.columnWidth=48;
detail.getRange('A6:L6').format.rowHeight=36;
detail.getRange('F7:F99').format.wrapText=true;
detail.getRange('A7:L99').format.rowHeight=30;

one(gaps,'A2','Open Hardware Items and Design Basis');
one(gaps,'A4','Selected main supports cover 40 positions. G01–G07 cover the remaining 53. Counts here refer to positions or channels, not directly to purchase quantities.');
const gapHeaders=['ID','Open item','Count','Count basis','Hardware / parameter to specify','Review status','Resolution required / counting notes','Related BOM IDs'];
set(gaps,'A6:H6',[gapHeaders]);
const gapEnglish=[
 ['Waveplate supports','positions','Posts / holders / clamps','Confirm short-post stacks and optical-axis heights. Includes the 8 candidate BA1S positions; do not add 8 further assemblies.'],
 ['PBS supports','positions','PBS mounts and posts','Confirm PBS body dimensions and bottom mounting holes before selecting bases and posts.'],
 ['AOM mounting','positions','Base / alignment / thermal management','Obtain Brimrose mechanical drawings, optical-axis height, SMA orientation and heat-sinking requirements.'],
 ['Order-selector supports','positions','4 manual selectors + ELL15 support','Confirm zero-order separation, blocking geometry and the rescue-aperture position.'],
 ['Beam-dump mounting','positions','Dump bodies and supports','Select hardware for the chosen dump design; do not automatically add a TR1 assembly.'],
 ['Pickoff-window support','position','Window mount and post','Check whether the existing window and support can be reused.'],
 ['Laser-head mounting','position','Housing fasteners / height adapter if needed','Mount to the actual DL pro bottom holes and output height. Do not count this as a single-post assembly.'],
 ['Mirror-mount fasteners','mounts','8-32 screws for counterbore attachment','Check screw length and thread engagement for each mirror-mount/TR1 connection. Do not assume the TR1 top stud provides the required attachment.'],
 ['Base fasteners','selected bases','BA1S-to-PH1 / breadboard fasteners','Set quantities and lengths from the connection, holes and stack. Add hardware for the 8 candidate bases only after their selection is finalized.'],
 ['AOM RF drive','channels','Frequency source / amplifier / switch / amplitude control','110 MHz units must cover 115 / 120 MHz; 200 MHz units must cover approximately 180 MHz. Confirm power, interfaces and any included drivers.'],
 ['RF cabling and power','channels','Coaxial cables / power supplies / grounding','Determine connectors, cable lengths, RF power, terminations and supplies from the driver architecture. Five channels does not mean only five cables.'],
 ['ELL15 drive','channel','Controller / power supply / communication cable','Check existing hardware first. Do not count the aperture twice if a kit includes ELL15.'],
 ['Six fiber-cable specifications','cables','Length / connectors / MFD / PM specifications','Already counted in FBR01–03; do not add six more cables. Confirm routing from the board to each destination.'],
 ['Additional stray-light control','As installed','Zero-/unused-order blocking','Two distribution-bus terminal dumps are already listed. Determine any additional AOM-order dumps during installation.'],
];
for(let i=0;i<gapEnglish.length;i++){
 const r=i+7,e=gapEnglish[i];one(gaps,`B${r}`,e[0]);one(gaps,`D${r}`,e[1]);one(gaps,`E${r}`,e[2]);one(gaps,`F${r}`,review[gaps.getRange(`F${r}`).values[0][0]]||gaps.getRange(`F${r}`).values[0][0]);one(gaps,`G${r}`,e[3]);
}
gaps.getRange('F7:F20').dataValidation={rule:{type:'list',values:Object.values(review)}};
one(gaps,'A23','Design Basis and Scope');
set(gaps,'A25:E25',[['ID','Parameter / scope','Value','Unit','Interpretation']]);
const basisEnglish=[
 ['Bare-laser frequency offset','MHz','Agreed frequency-reference convention'],
 ['Doppler RF','MHz','+1/+1 double-pass output offset: −10 MHz'],
 ['Pumping RF','MHz','+1/+1 double-pass output offset: 0 MHz'],
 ['Initial EIT RF','MHz','Initial value for all three channels; +1/+1 output offset ≈ +120 MHz'],
 ['Assumed input 1/e² diameter','mm','Approximately collimated. Lens-selection assumption; not yet measured.'],
 ['Breadboard length','mm','36 in; imperial 1/4-20 mounting-hole grid'],
 ['Breadboard width','mm','24 in'],
 ['On-board fiber inputs','ea','5 science channels + 1 wavemeter'],
 ['On-board cylindrical lenses','optics','Removed from this design revision'],
 ['Selected main support positions','positions','19 steering mirrors + 5 retro mirrors + 10 lenses + 6 couplers'],
 ['Other mounting positions','positions','See G01–G07. Do not simply order 53 identical post-holder assemblies.'],
 ['Output collimators near the trap','Excluded','This BOM covers only the fiber-input assemblies on this board'],
];
for(let i=0;i<basisEnglish.length;i++){const r=26+i,e=basisEnglish[i];one(gaps,`B${r}`,e[0]);set(gaps,`D${r}:E${r}`,[[e[1],e[2]]]);}
one(gaps,'G25','Retained Requirements at the Ions');
set(gaps,'G26:G31',[
 ['Doppler: approximately 26 µW for cooling, 270 µW for readout, and 400 µW at full main-path power.'],
 ['Pumping: approximately 20 µW in operation and 200 µW at full power.'],
 ['Original beam waist for both paths: approximately 60 µm; retain the original source convention.'],
 ['Rescue: approximately 1 mW; −240 MHz under the current bare-laser reference convention.'],
 ['These are retained requirements. This BOM does not establish achieved coupling efficiency or power at the ions.'],
 ['Envelope checks do not replace a complete hole map, 3D mechanical stack-up, or adjustment-access checks during assembly.'],
]);
for(const [c,w]of Object.entries({B:34,D:18,E:62,F:23,H:46}))gaps.getRange(`${c}:${c}`).format.columnWidth=w;
gaps.getRange('A6:H6').format.rowHeight=40;
gaps.getRange('A7:H20').format.rowHeight=42;
for(const c of ['B','D','E','G'])gaps.getRange(`${c}7:${c}20`).format.wrapText=true;
gaps.getRange('B26:B37').format.wrapText=true;gaps.getRange('E26:E37').format.wrapText=true;gaps.getRange('G26:G31').format.wrapText=true;
gaps.getRange('A26:H37').format.rowHeight=36;

// Translation must preserve numerical inputs, formulas, IDs, stock entries and prices.
for(let i=0;i<before.length;i++){
 const sheet=[bom,detail,gaps][i], now=sheet.getUsedRange().values, formulas=sheet.getUsedRange().formulas;
 for(let r=0;r<before[i].values.length;r++)for(let c=0;c<before[i].values[r].length;c++){
  const val=before[i].values[r][c];
  if(typeof val==='number')assert.equal(now[r]?.[c],val,`${sheet.name} numeric ${r},${c}`);
  const f=before[i].formulas[r]?.[c];if(f)assert.equal(formulas[r]?.[c],f,`${sheet.name} formula ${r},${c}`);
 }
}
for(const r of [9,20,37])for(const c of ['A','F','I','K'])assert.equal(bom.getRange(`${c}${r}`).values[0][0],before[0].values[r-1][c.charCodeAt(0)-65]);
for(const s of [bom,detail,gaps])for(const row of s.getUsedRange().values)for(const v of row)if(typeof v==='string')assert.ok(!/[\u3400-\u9fff]/.test(v),'Untranslated: '+v);
const originalStock=bom.getRange('I20').values, originalPrice=bom.getRange('K20').values;
bom.getRange('I20').values=[[2]];bom.getRange('K20').values=[[100]];wb.recalculate();
assert.equal(bom.getRange('J20').values[0][0],4);assert.equal(bom.getRange('L20').values[0][0],400);
bom.getRange('I20').values=originalStock;bom.getRange('K20').values=originalPrice;wb.recalculate();
assert.equal(bom.getRange('C4').values[0][0],29);assert.equal(bom.getRange('F4').values[0][0],93);
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:100},maxChars:1000});
const exported=await SpreadsheetFile.exportXlsx(wb);await exported.save(output);
await fs.writeFile(path.join(workDir,'translation_metadata.json'),JSON.stringify({sheetNames:{'采购汇总':'BOM Summary','光路明细':'Optical Positions','待确认配套':'Open Items'},translations,headers:{ProcurementBOM:bomHeaders,OpticalPositions:detailHeaders,PendingHardware:gapHeaders}},null,2));
await fs.writeFile(path.join(workDir,'translation_check.json'),JSON.stringify({input,output,sourceHash,preservedNumbers:true,preservedFormulas:true,untranslatedVisibleCells:0,formulaErrors:errors.ndjson},null,2));
assert.equal(crypto.createHash('sha256').update(await fs.readFile(input)).digest('hex'),sourceHash);
console.log(JSON.stringify({output,bomLines:29,opticalPositions:93,openItems:14,formulaErrors:errors.ndjson},null,2));
