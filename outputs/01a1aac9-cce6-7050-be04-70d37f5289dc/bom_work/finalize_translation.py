"""Translate XLSX sheet/table metadata without changing workbook data or styling.

The installed artifact-tool public help exposes no callable worksheet-rename API.
This narrow XML pass supplies that missing operation and verifies metadata.
"""
from pathlib import Path
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

work = Path(__file__).resolve().parent
out = work.parent / '397nm_Scheme_B_v5_BOM_EN.xlsx'
meta = json.loads((work / 'translation_metadata.json').read_text(encoding='utf-8'))
ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(out) as z:
    content = {i.filename: (i, z.read(i.filename)) for i in z.infolist()}

for name, (info, data) in list(content.items()):
    if not name.endswith('.xml'):
        continue
    text = data.decode('utf-8')
    for old, new in meta['sheetNames'].items():
        text = text.replace(f'name="{old}"', f'name="{new}"')
        text = text.replace(f"'{old}'!", f"'{new}'!")
        text = text.replace(f'{old}!', f"'{new}'!")
    if name.startswith('xl/tables/'):
        tree = ET.fromstring(text)
        headers = meta['headers'][tree.attrib['name']]
        cols = tree.findall('s:tableColumns/s:tableColumn', ns)
        assert len(cols) == len(headers)
        for col, new in zip(cols, headers):
            old = col.attrib['name']
            old_escaped = escape(old, {'"': '&quot;'})
            new_escaped = escape(new, {'"': '&quot;'})
            text = text.replace(f'name="{old_escaped}"', f'name="{new_escaped}"')
    assert not re.search(r'[\u3400-\u9fff]', text), f'Untranslated XML metadata in {name}'
    content[name] = (info, text.encode('utf-8'))

temp = work / 'english_metadata.tmp'
with zipfile.ZipFile(temp, 'w', compression=zipfile.ZIP_DEFLATED) as z:
    for name, (info, data) in content.items():
        z.writestr(info, data)
temp.replace(out)

summary = {'output': str(out), 'sheets': [], 'tables': [], 'cached_errors': []}
with zipfile.ZipFile(out) as z:
    tree = ET.fromstring(z.read('xl/workbook.xml'))
    summary['sheets'] = [e.attrib['name'] for e in tree.findall('s:sheets/s:sheet', ns)]
    assert summary['sheets'] == ['BOM Summary', 'Optical Positions', 'Open Items']
    for i in (1, 2, 3):
        tree = ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
        for c in tree.findall('.//s:c', ns):
            if c.attrib.get('t') == 'e':
                summary['cached_errors'].append([i, c.attrib['r']])
        assert tree.find('s:sheetViews/s:sheetView/s:pane', ns) is not None
    for name in z.namelist():
        if name.startswith('xl/tables/') and name.endswith('.xml'):
            tree = ET.fromstring(z.read(name))
            af = tree.find('s:autoFilter', ns)
            assert af is not None
            summary['tables'].append({'name': tree.attrib['name'], 'range': tree.attrib['ref'], 'filter': af.attrib['ref']})
    assert not summary['cached_errors']
(work / 'english_export_check.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps(summary, indent=2))
