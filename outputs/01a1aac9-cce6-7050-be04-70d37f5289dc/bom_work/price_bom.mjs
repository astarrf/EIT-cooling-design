import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';

const outDir=path.resolve(import.meta.dirname, '..');
const workDir=path.join(outDir,'bom_work');
const output=path.join(outDir,'397nm_Scheme_B_v5_BOM_EN.xlsx');
const backup=path.join(workDir,'397nm_Scheme_B_v5_BOM_EN_before_pricing.xlsx');
try {await fs.access(backup);} catch {await fs.copyFile(output,backup);}
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(backup));
const bom=wb.worksheets.getItem('BOM Summary');
const untouched=['Optical Positions','Open Items'].map(name=>{const s=wb.worksheets.getItem(name);return {name,values:s.getUsedRange().values,formulas:s.getUsedRange().formulas};});
const originalRows=bom.getRange('A9:P37').values;
const originalFormulas=bom.getRange('I9:M37').formulas;
const date='2026-11-07';
const color={navy:'#173F59',teal:'#176C7B',pale:'#EAF3F7',ink:'#243746',muted:'#536371',line:'#CBD9E2',amber:'#FFF0D0',red:'#FCE5DE',input:'#FFF7DE',white:'#FFFFFF'};
const manufacturer='Reference price - manufacturer index';
const vendor='Reference price - vendor';
const marketplace='Reference price - marketplace';
const indexed='Exact SKU and USD price found in the manufacturer search index; the page was indexed approximately 1.3 years before this check. Current checkout price is unverified.';
const prices={
 LEN01:{price:127.12,status:manufacturer,url:'https://www.thorlabs.de/newgrouppage9.cfm?objectgroup_id=6508&pn=LA4148-A',note:indexed+' The quoted item is LA4102-A, including the -A coating.'},
 LEN02:{price:132.19,status:manufacturer,url:'https://www.thorlabs.de/newgrouppage9.cfm?objectgroup_id=6508&pn=LA4148-A',note:indexed+' The quoted item is LA4380-A, including the -A coating.'},
 CPL01:{price:588.02,status:marketplace,url:'https://www.govolition.com/optics-and-computer-vision/fiber-optics-3/fiber-optomechanics',note:'Volition category listing identifies PAF2A-5A, FC/APC, AR 350–700 nm, at USD 588.02. Listing supplied through MeetOptics; cache age is uncertain (search/open results differ). This is not the similarly named PAF2-5A. Conditional selection; confirm current supply and fiber mode matching.'},
 APR01:{price:600.27,status:vendor,url:'https://www.govolition.com/product/V40-ELL15',note:'Exact ELL15 price in a vendor search-index listing crawled approximately one month before this check. Aperture only: do not substitute an ELL15K/ELL15ZK kit price. Reuse must be checked; shown separately as a possible replacement cost.'},
 MNT01:{price:163.97,status:vendor,url:'https://www.govsci.com/product-detail/Thorlabs/POLARIS-K05S1/EA/',note:'Government Scientific Source product page viewed on the check date: exact POLARIS-K05S1, USD 163.97 per each. Public vendor reference; institutional terms and final quote may differ.'},
 MNT02:{price:17.62,status:vendor,url:'https://www.govsci.com/product-detail/Thorlabs/LMR1/EA/',note:'Government Scientific Source product page viewed on the check date: exact imperial LMR1, USD 17.62 per each. Public vendor reference; no currency conversion applied.'},
 MNT03:{price:89.72,status:manufacturer,url:'https://www.thorlabs.de/thorProduct.cfm?partNumber=RSP05',note:'Exact imperial RSP05 in the manufacturer search index (approximately 1.4 years old). A recent Volition related-product listing also shows USD 89.72. Conditional on the final waveplate package.'},
 MNT04:{price:36.56,status:marketplace,url:'https://www.meetoptics.com/optomechanics/cage-system-components/FiberPort-Adapter-for-Cage-System/s/thorlabs/p/CP08FP',note:'Exact CP08FP, USD 36.56, in a MeetOptics search-index listing crawled within the preceding week. Marketplace reference; current vendor quotation and availability unverified.'},
 MCH01:{price:29.23,status:manufacturer,url:'https://www.thorlabs.de/newgrouppage9.cfm?objectgroup_id=1268&pn=PH50E%2FM',note:indexed+' The quoted row is imperial PH082E, not the metric product in the URL. An older mirrored PDF price of USD 24.88 was not used.'},
 MCH02:{price:8.74,status:marketplace,url:'https://www.meetoptics.com/optomechanics/post-holders-mounting-bases-and-clamps/post-holder/s/thorlabs/p/_1_2__post_holders_--_standard__1_2__post_holders?option=PH1',note:'Exact PH1 option, USD 8.74, in a MeetOptics search-index listing crawled approximately one month before this check. Use only as a price reference; current vendor quotation unverified.'},
 MCH03:{price:5.76,status:manufacturer,url:'https://www.thorlabs.us/thorProduct.cfm?partNumber=TR1',note:indexed+' Price is per individual imperial TR1, not a pack.'},
 MCH04:{price:13.73,status:manufacturer,url:'https://www.thorlabs.us/newgrouppage9.cfm?objectgroup_id=887&pn=CF175',note:indexed+' The CF125C row is priced per each. Recent MeetOptics listing agrees. A listed CF125C-P5 pack is USD 65.37; pack savings are not assumed in the subtotal.'},
 MCH05:{price:6.02,status:vendor,url:'https://www.govsci.com/product-detail/Thorlabs/BA1S/EA/',note:'Exact BA1S, USD 6.02 per each, in Government Scientific Source search-index listing crawled approximately one month before this check; manufacturer indexed price agrees. Same unit price used for the conditional extra-base line.'},
 MCH06:{price:6.02,status:vendor,url:'https://www.govsci.com/product-detail/Thorlabs/BA1S/EA/',note:'Same per-each BA1S reference as MCH05. These eight bases are conditional; do not treat them as eight additional optical positions.'},
 AOM01:{status:'Quote required',url:'https://www.brimrose.com/free-space-ao/acousto-optic-modulators',note:'Manufacturer lists the TEM-110-25 family and requests quotations. No public exact 397 nm configuration price found. Obtain a quote for 2 units and specify operation at 115 / 120 MHz. RF drivers are a separate unresolved cost.'},
 AOM02:{status:'Quote required',url:'https://www.brimrose.com/free-space-ao/acousto-optic-modulators',note:'Manufacturer lists the TEM-200-50 family and requests quotations. No public exact 397 nm configuration price found. Obtain a quote for 3 units near 180 MHz operation. RF drivers are a separate unresolved cost.'},
 FBR01:{status:'Historical only - excluded',url:'https://www.thorlabs.co.jp/catalogpages/V21/1007.PDF',note:'Only an old V21 catalog price of USD 100.00 was located for P3-305A-FC-1. It is not a current-price basis and is excluded from all budget subtotals. Confirm availability, length, both connectors and the final Doppler fiber SKU.'},
 LSR01:{status:'Reuse / specification to confirm',url:null,note:'Existing DL pro head is intended for reuse. No replacement laser quote obtained. Confirm reusable inventory; laser head, controller and any new system package are not priced as a complete system.'},
 OPT01:{status:'Reuse / specification to confirm',url:null,note:'Existing pickoff is intended for reuse. Exact model and replacement scope are not specified; no new-purchase price assigned.'},
 BRD01:{status:'Reuse / specification to confirm',url:null,note:'36 × 24 in size and 1/4-20 hole pattern are specified, but exact board model and reuse availability are unresolved. No board price assigned.'},
};
for(const row of originalRows){if(!prices[row[0]])prices[row[0]]={status:'Model TBD',url:null,note:'Exact orderable model is not selected. No substitute product or invented price has been inserted. Finalize the specification before obtaining a price.'};}
const expected={selected:0,conditional:0,reuse:0,priced:0};
for(const row of originalRows){const p=prices[row[0]];if(typeof p.price==='number'){expected.priced++;const key={'Selected model':'selected','Conditional selection':'conditional','Confirm reuse':'reuse'}[row[7]];expected[key]+=row[5]*p.price;}}
for(const k of ['selected','conditional','reuse'])expected[k]=Math.round(expected[k]*100)/100;
expected.known=expected.selected+expected.conditional;
expected.withReplacement=expected.known+expected.reuse;

// Preserve the design quantities and inventory workflow; add a separate gross estimate.
for(const table of [...bom.tables.items])if(table.name==='ProcurementBOM')table.delete();
bom.getRange('K8').values=[['Reference unit price (USD)']];
bom.getRange('L8').values=[['Estimated order total (USD)']];
bom.getRange('Q8:U8').values=[['Gross line estimate (USD)','Price status','Price checked','Price source URL','Price evidence / limitations']];
bom.getRange('V8').values=[['Price available']];
bom.getRange('K9:K37').values=originalRows.map(r=>[prices[r[0]].price??null]);
bom.getRange('R9:U37').values=originalRows.map(r=>{const p=prices[r[0]];return[p.status,new Date(date+'T00:00:00Z'),p.url,p.note];});
bom.getRange('Q9').formulas=[['=IF(ISNUMBER(K9),F9*K9,"")']];
bom.getRange('Q9:Q37').fillDown();
bom.getRange('V9').formulas=[['=IF(ISNUMBER(K9),"Yes","No")']];bom.getRange('V9:V37').fillDown();
bom.getRange('S9:S37').setNumberFormat('yyyy-mm-dd');
bom.getRange('Q9:Q37').setNumberFormat('#,##0.00');
bom.getRange('Q9:Q37').format.horizontalAlignment='right';
bom.getRange('Q9:Q37').format.fill='#E6F2F2';
bom.getRange('R9:U37').format.wrapText=true;
for(const [col,width]of Object.entries({K:20,L:21,Q:20,R:32,S:16,T:68,U:95,V:15}))bom.getRange(`${col}:${col}`).format.columnWidth=width;
bom.getRange('Q8:V8').format={fill:color.navy,font:{name:'Arial',size:10,bold:true,color:color.white},wrapText:true,verticalAlignment:'center'};
bom.getRange('A8:V8').format.rowHeight=44;
bom.getRange('A9:V37').format.rowHeight=66;
bom.getRange('R9:R37').conditionalFormats.add('containsText',{text:'Quote required',format:{fill:color.red,font:{color:'#8D3528'}}});
bom.getRange('R9:R37').conditionalFormats.add('containsText',{text:'Model TBD',format:{fill:color.amber,font:{color:'#835820'}}});
bom.getRange('R9:R37').conditionalFormats.add('containsText',{text:'Historical only',format:{fill:color.amber,font:{color:'#835820'}}});
bom.tables.add('A8:V37',true,'ProcurementBOM').showFilterButton=true;
bom.getRange('A5').values=[['Reference prices in USD; see Budget Review for the budget and pricing gaps. Yellow cells retain the inventory, price and purchasing-status inputs.']];
bom.getRange('A6').values=[['Gross estimate = design quantity × reference price. Order quantity/cost stays blank until usable stock is entered. Missing prices are not zero.']];
bom.getRange('J39').values=[['Priced order subtotal']];
bom.getRange('N39').values=[['Inventory-based subtotal only; still blank until inventory is checked. See Budget Review for the gross new-purchase estimate.']];
bom.getRange('Q39').formulas=[['=IF(COUNT(Q9:Q37)=0,"",SUM(Q9:Q37))']];
bom.getRange('Q39').setNumberFormat('#,##0.00');
bom.getRange('R39').values=[['All priced gross lines; includes possible ELL15 replacement. Incomplete scope.']];
bom.getRange('R39:U39').format.wrapText=true;
bom.getRange('Q39:U39').format.rowHeight=42;

// The review tab serves the PI's budget/quotation workflow; detailed pricing lives in the BOM.
const review=wb.worksheets.add('Budget Review');
review.tabColor=color.teal;review.showGridLines=false;
review.getRange('A1:G61').format={font:{name:'Arial',size:10,color:color.ink},verticalAlignment:'center'};
for(const[col,width]of Object.entries({A:12,B:34,C:36,D:9,E:12,F:25,G:77}))review.getRange(`${col}:${col}`).format.columnWidth=width;
function mergeText(range,text,fill=null){review.getRange(range).merge();const cell=range.split(':')[0];review.getRange(cell).values=[[text]];review.getRange(range).format.wrapText=true;if(fill)review.getRange(range).format.fill=fill;}
function section(row,text){mergeText(`A${row}:G${row}`,text,color.navy);review.getRange(`A${row}:G${row}`).format.font={name:'Arial',size:11,bold:true,color:color.white};review.getRange(`A${row}:G${row}`).format.rowHeight=28;}
function hdr(row){review.getRange(`A${row}:G${row}`).values=[['BOM ID','Item','Model / specification','Qty','Unit','Price status','Action / budget treatment']];review.getRange(`A${row}:G${row}`).format={fill:color.pale,font:{name:'Arial',size:10,bold:true,color:color.navy},wrapText:true,rowHeight:32};}
mergeText('A2:G2','397 nm Scheme B v5 | Preliminary Procurement Budget');
review.getRange('A2:G2').format.font={name:'Arial',size:20,bold:true,color:color.navy};review.getRange('A2:G2').format.rowHeight=36;
mergeText('A3:G3',`Reference pricing checked ${date} | USD | Gross quantities, before inventory deductions`);
review.getRange('A3:G3').format.font.color=color.muted;
mergeText('A4:G5','Planning basis: assume new purchase for every priced design quantity. Prices exclude sales/use tax, shipping, customs charges and institutional discounts. No contingency is added. Unpriced items are excluded from subtotals, not assumed to be free. Actual purchase quantities require an inventory check.',color.pale);
review.getRange('A4:G5').format.rowHeight=24;
review.getRange('A7:D7').merge();review.getRange('A7').values=[['Budget component']];review.getRange('E7:G7').values=[['Priced lines','Subtotal (USD)','Coverage / exclusions']];
review.getRange('A7:G7').format={fill:color.navy,font:{name:'Arial',size:10,bold:true,color:color.white},wrapText:true,rowHeight:32};
const groups=[
 [8,'Selected models: priced portion','Selected model','10 of 12 selected lines are priced. Excludes 2 AOM model lines (5 units).'],
 [9,'Conditional selections: priced addition','Conditional selection','FiberPorts, waveplate mounts and 8 candidate bases. Excludes the historical Doppler fiber candidate.'],
 [11,'Possible replacement of existing equipment','Confirm reuse','ELL15 only. Confirm reuse first. Laser head, pickoff and breadboard have no replacement price.'],
];
for(const[row,label,status,note]of groups){
 review.getRange(`A${row}:D${row}`).merge();review.getRange(`A${row}`).values=[[label]];
 review.getRange(`E${row}`).formulas=[[`=COUNTIFS('BOM Summary'!$H$9:$H$37,"${status}",'BOM Summary'!$V$9:$V$37,"Yes")`]];
 review.getRange(`F${row}`).formulas=[[`=IF(E${row}=0,"",SUMIF('BOM Summary'!$H$9:$H$37,"${status}",'BOM Summary'!$Q$9:$Q$37))`]];
 review.getRange(`G${row}`).values=[[note]];
}
review.getRange('A10:D10').merge();review.getRange('A10').values=[['Known new-item subtotal (selected + conditional)']];
review.getRange('E10').formulas=[['=SUM(E8:E9)']];review.getRange('F10').formulas=[['=IF(E10=0,"",SUM(F8:F9))']];
review.getRange('G10').values=[['Partial hardware estimate only. AOMs, mirror optics, waveplates, PBSs, fibers and unresolved installation/RF hardware are additional.']];
review.getRange('A12:D12').merge();review.getRange('A12').values=[['All priced lines, including ELL15 replacement']];
review.getRange('E12').formulas=[['=SUM(E10:E11)']];review.getRange('F12').formulas=[['=IF(E12=0,"",SUM(F10:F11))']];
review.getRange('G12').values=[['Do not interpret this as the complete system cost. Remove the replacement allowance if the existing ELL15 is reusable.']];
review.getRange('A8:G12').format.wrapText=true;review.getRange('A8:G12').format.rowHeight=48;
review.getRange('F8:F12').setNumberFormat('"$"#,##0.00');review.getRange('E8:F12').format.horizontalAlignment='right';
review.getRange('A10:G10').format.fill='#D8EBED';review.getRange('A10:G10').format.font.bold=true;
review.getRange('A12:G12').format.borders={top:{style:'thin',color:color.line}};
mergeText('A14:D14','BOM lines without a usable reference price');review.getRange('E14').formulas=[['=COUNTA(\'BOM Summary\'!A9:A37)-COUNT(\'BOM Summary\'!K9:K37)']];
mergeText('F14:G14','See the separately grouped lists below.');review.getRange('A14:G14').format.fill=color.amber;review.getRange('A14:G14').format.rowHeight=26;
mergeText('A16:G16','Price evidence and interpretation',color.pale);review.getRange('A16:G16').format.font.bold=true;
mergeText('A17:G18','Sources include manufacturer pages available through the search index and public vendor/marketplace listings. Some manufacturer price records are approximately 1.3–1.4 years old. The check date records this research, not a formal quotation date. Every priced BOM row includes its URL and evidence limitation; obtain current quotations before approval.');
review.getRange('A17:G18').format.rowHeight=24;
mergeText('A19:G20','Selection status is independent of price status. A public price does not finalize a conditional selection. Keep the current 397 nm requirements, imperial mounting, 5 science fiber inputs + 1 wavemeter input, and selected quantities. Off-board output collimators are outside this BOM.');
review.getRange('A19:G20').format.rowHeight=24;

function gapRows(start,ids,tableName){
 hdr(start-1);const values=ids.map(id=>{const r=originalRows.find(x=>x[0]===id),p=prices[id];return[id,r[2],r[4],r[5],r[6],p.status,p.note];});
 review.getRange(`A${start}:G${start+ids.length-1}`).values=values;
 review.getRange(`A${start}:G${start+ids.length-1}`).format.wrapText=true;
 review.getRange(`A${start}:G${start+ids.length-1}`).format.rowHeight=64;
 review.getRange(`F${start}:F${start+ids.length-1}`).format.fill=color.amber;
 review.tables.add(`A${start-1}:G${start+ids.length-1}`,true,tableName).showFilterButton=true;
}
section(22,'Selected / named candidates with no usable current reference price');
gapRows(24,['AOM01','AOM02','FBR01'],'UnpricedNamedItems');
section(28,'Exact models still to select — no price assigned');
gapRows(30,originalRows.filter(r=>r[7]==='Model TBD').map(r=>r[0]),'UnselectedItems');
section(40,'Existing equipment: reuse and replacement scope to confirm');
gapRows(42,['LSR01','OPT01','BRD01'],'ReusePriceGaps');
section(46,'Additional costs outside the priced BOM subtotal');
review.getRange('A48:C48').merge();review.getRange('A48').values=[['Open scope']];review.getRange('D48:E48').merge();review.getRange('D48').values=[['Basis']];review.getRange('F48:G48').merge();review.getRange('F48').values=[['Budget treatment / follow-up']];
review.getRange('A48:G48').format={fill:color.pale,font:{name:'Arial',size:10,bold:true,color:color.navy},rowHeight:30};
const extra=[
 ['Remaining mechanical supports and fasteners','53 positions + fasteners','Open Items G01–G09: finalize separate support stacks and fasteners. Do not multiply 53 by one generic assembly. Eight candidate BA1S bases are already included above.'],
 ['RF sources, amplifiers, switching and cabling','5 channels','Open Items G10–G11: obtain the RF-system specification and quotations. Confirm any driver bundled with an AOM before counting it twice.'],
 ['ELL15 controller, power and communication','1 channel','Open Items G12: check existing controller and supplies. The ELL15 price above is the aperture reference, not an assumed complete kit.'],
 ['Additional order / stray-light blocking','As installed','Open Items G14: add hardware after order-separation and installation checks. The two TBD terminal dumps already appear in the main BOM.'],
 ['Fiber specifications and off-board optics','6 on-board inputs','Open Items G13: the six fibers are already counted in FBR01–03, although unpriced. Trap-side output collimators and delivery optics remain outside the agreed scope.'],
];
for(let i=0;i<extra.length;i++){const r=i+49;mergeText(`A${r}:C${r}`,extra[i][0]);mergeText(`D${r}:E${r}`,extra[i][1]);mergeText(`F${r}:G${r}`,extra[i][2]);review.getRange(`A${r}:G${r}`).format.rowHeight=48;if(i%2===0)review.getRange(`A${r}:G${r}`).format.fill='#F4F7F9';}
mergeText('A55:G56','Inventory workflow: enter usable stock in BOM Summary column I. Columns J and L then calculate the quantity to buy and its priced cost. Column Q and this review use the full design quantity for a gross planning estimate. Missing reference prices remain blank; do not enter zero to represent an unknown cost.',color.pale);
review.getRange('A55:G56').format.rowHeight=24;
review.freezePanes.freezeRows(7);

// Validate genuine blank/zero inputs and all rollups, then restore the original inventory.
const val=(s,c)=>s.getRange(c).values[0][0];const money=(v)=>Math.round(v*100)/100;
wb.recalculate();
assert.equal(money(val(review,'F8')),expected.selected);assert.equal(money(val(review,'F9')),expected.conditional);
assert.equal(money(val(review,'F10')),money(expected.known));assert.equal(money(val(review,'F11')),expected.reuse);
assert.equal(money(val(review,'F12')),money(expected.withReplacement));
assert.equal(val(review,'E8'),10);assert.equal(val(review,'E9'),3);assert.equal(val(review,'E11'),1);assert.equal(val(review,'E14'),15);
assert.equal(val(bom,'K4'),14);assert.ok(val(bom,'L39')===''||val(bom,'L39')===null);
bom.getRange('I20').values=[[2]];wb.recalculate();assert.equal(val(bom,'J20'),4);assert.equal(money(val(bom,'L20')),2352.08);assert.equal(money(val(review,'F10')),money(expected.known));
bom.getRange('I20').values=[[0]];wb.recalculate();assert.equal(val(bom,'J20'),6);
bom.getRange('K20').values=[[0]];wb.recalculate();assert.equal(val(bom,'L20'),0);assert.equal(val(bom,'Q20'),0);assert.equal(val(review,'E9'),3);
bom.getRange('K20').clear({applyTo:'contents'});wb.recalculate();assert.ok(val(bom,'Q20')===''||val(bom,'Q20')===null);assert.equal(val(review,'E9'),2);assert.equal(val(review,'E14'),16);
bom.getRange('I20').clear({applyTo:'contents'});bom.getRange('K20').values=[[prices.CPL01.price]];wb.recalculate();
for(const item of untouched){const s=wb.worksheets.getItem(item.name);assert.deepEqual(s.getUsedRange().values,item.values);assert.deepEqual(s.getUsedRange().formulas,item.formulas);}
for(let i=0;i<originalRows.length;i++)for(const c of [0,1,2,3,4,5,6,7,8,12,13,14,15])assert.deepEqual(bom.getRangeByIndexes(i+8,c,1,1).values[0][0],originalRows[i][c]);
assert.deepEqual(bom.getRange('I9:M37').formulas,originalFormulas);
assert.equal(val(bom,'C4'),29);assert.equal(val(bom,'F4'),93);assert.equal(val(review,'E14'),15);
for(const s of [bom,review])for(const row of s.getUsedRange().values)for(const v of row)if(typeof v==='string'){assert.ok(!/[\u3400-\u9fff]/.test(v),'Non-English visible cell');assert.ok(!/^#(REF!|DIV\/0!|VALUE!|NAME\?|N\/A|NUM!|NULL!|SPILL!|CALC!)/.test(v),v);}
const inspection=await wb.inspect({kind:'region',sheetId:'Budget Review',range:'E7:G14',maxChars:4500,tableMaxRows:8,tableMaxCols:3});
await fs.writeFile(path.join(workDir,'price_evidence.json'),JSON.stringify({checked:date,currency:'USD',basis:'Gross design quantities; before inventory; taxes/shipping excluded',prices,expected},null,2));
await fs.writeFile(path.join(workDir,'pricing_validation.json'),JSON.stringify({expected,inspection:inspection.ndjson,preservedOpticalPositions:true,preservedOpenItems:true,preservedDesignQuantities:true,inventoryInputsBlank:true,inventoryAndMissingPriceTests:'passed',backupSha256:crypto.createHash('sha256').update(await fs.readFile(backup)).digest('hex')},null,2));
const previews=[['Budget Review','A1:G20','budget_summary'],['Budget Review','A22:G38','budget_price_gaps'],['Budget Review','A40:G56','budget_open_scope'],['BOM Summary','A1:M20','priced_bom_top'],['BOM Summary','A21:M39','priced_bom_lower'],['BOM Summary','Q8:V20','pricing_sources_top'],['BOM Summary','Q21:V39','pricing_sources_lower']];
for(const[sheetName,range,name]of previews){const image=await wb.render({sheetName,range,scale:1.2,format:'png'});await fs.writeFile(path.join(workDir,name+'.png'),new Uint8Array(await image.arrayBuffer()));}
const blob=await SpreadsheetFile.exportXlsx(wb);await blob.save(output);
console.log(JSON.stringify({output,...expected,missingLines:15,bomLines:29,opticalPositions:93,preservedSourceSheets:true},null,2));
