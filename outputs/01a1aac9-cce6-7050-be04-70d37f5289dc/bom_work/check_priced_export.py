import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from decimal import Decimal

base=Path(__file__).resolve().parent.parent
ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def read(path):
    z=zipfile.ZipFile(path)
    strings=[]
    if 'xl/sharedStrings.xml' in z.namelist():
        strings=[''.join(n.itertext()) for n in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',ns)]
    wb=ET.fromstring(z.read('xl/workbook.xml'))
    rel=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    targets={x.attrib['Id']:x.attrib['Target'] for x in rel}
    sheets={}
    errors=[]
    for item in wb.find('s:sheets',ns):
        target=targets[item.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']]
        name=target.lstrip('/') if target.startswith('/') else 'xl/'+target
        root=ET.fromstring(z.read(name))
        cells={}
        for c in root.findall('.//s:sheetData/s:row/s:c',ns):
            value=c.findtext('s:v',default='',namespaces=ns)
            typ=c.attrib.get('t','n')
            if typ=='s':value=strings[int(value)]
            elif typ=='inlineStr':value=''.join(c.find('s:is',ns).itertext())
            if typ=='e':errors.append((item.attrib['name'],c.attrib['r'],value))
            f=c.findtext('s:f',default='',namespaces=ns)
            if value or f:cells[c.attrib['r']]={'value':value,'formula':f,'type':typ}
        sheets[item.attrib['name']]=(root,cells)
    tables=[]
    for name in z.namelist():
        if re.match(r'xl/tables/table\d+\.xml$',name):
            t=ET.fromstring(z.read(name));tables.append({'name':t.attrib['name'],'ref':t.attrib['ref'],'filter':t.find('s:autoFilter',ns) is not None,'headers':[x.attrib['name'] for x in t.find('s:tableColumns',ns)]})
    return sheets,errors,tables

before,_,_=read(base/'bom_work'/'397nm_Scheme_B_v5_BOM_EN_before_pricing.xlsx')
after,errors,tables=read(base/'397nm_Scheme_B_v5_BOM_EN.xlsx')
assert not errors,errors
for name in ['Optical Positions','Open Items']:
    assert before[name][1]==after[name][1],name
cells=after['BOM Summary'][1]
old=before['BOM Summary'][1]
for r in range(9,38):
    for col in ['A','B','C','D','E','F','G','H','I','M','N','O','P']:
        assert old.get(f'{col}{r}')==cells.get(f'{col}{r}'),f'{col}{r}'
    assert cells[f'J{r}']['formula']==old[f'J{r}']['formula']
    assert cells[f'L{r}']['formula']==old[f'L{r}']['formula']
    assert cells[f'J{r}']['value']=='',f'Unexpected order quantity {r}'
    assert cells[f'L{r}']['value']=='',f'Unexpected order amount {r}'
amounts={k:Decimal('0') for k in ['Selected model','Conditional selection','Confirm reuse']}
priced=[]
for r in range(9,38):
    price=cells.get(f'K{r}',{}).get('value','')
    if price:
        status=cells[f'H{r}']['value']; qty=Decimal(cells[f'F{r}']['value'])
        line=qty*Decimal(price);amounts[status]+=line;priced.append(r)
        assert Decimal(cells[f'Q{r}']['value']).quantize(Decimal('0.01'))==line
assert len(priced)==14
assert amounts['Selected model']==Decimal('7450.40')
assert amounts['Conditional selection']==Decimal('6088.44')
assert amounts['Confirm reuse']==Decimal('600.27')
rv=after['Budget Review'][1]
assert Decimal(rv['F10']['value']).quantize(Decimal('0.01'))==Decimal('13538.84')
assert Decimal(rv['F12']['value']).quantize(Decimal('0.01'))==Decimal('14139.11')
assert rv['E14']['value']=='15'
for t in tables:assert t['filter'],t['name']
main=next(t for t in tables if t['name']=='ProcurementBOM')
assert main['ref']=='A8:V37'
assert main['headers'][10]=='Reference unit price (USD)'
assert main['headers'][16]=='Gross line estimate (USD)'
assert all(not re.search('[\u3400-\u9fff]',c['value']) for _,s in after.values() for c in s.values())
result={'sheets':list(after),'error_cells':errors,'priced_lines':len(priced),'unpriced_lines':29-len(priced),'selected_subtotal':str(amounts['Selected model']),'conditional_subtotal':str(amounts['Conditional selection']),'existing_replacement':str(amounts['Confirm reuse']),'known_new_item_subtotal':rv['F10']['value'],'all_known_subtotal':rv['F12']['value'],'inventory_and_order_inputs_still_blank':True,'untouched_sheets_preserved':True,'tables_have_filters':True,'file_bytes':(base/'397nm_Scheme_B_v5_BOM_EN.xlsx').stat().st_size}
(base/'bom_work'/'pricing_export_check.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
