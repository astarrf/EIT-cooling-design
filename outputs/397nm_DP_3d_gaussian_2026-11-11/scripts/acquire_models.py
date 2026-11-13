"""Read public manufacturer product records and download CAD/optical source files."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlparse
import json, hashlib, re, zipfile, io, datetime

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'sources'
OUT.mkdir(exist_ok=True)
STORE = 'Thorlabs-Website'
PARTS = ['POLARIS-K05S1', 'RSP05', 'LMR05', 'PAF2A-5A', 'CP08FP',
         'PH082E', 'TR1', 'CF125C', 'BA1S', 'ELL15', 'BSH05', 'PBS101',
         'LA4600-A', 'LA4327-A', 'C453TMD-A']

def get(url, payload=None):
    headers = {'User-Agent': 'Mozilla/5.0 (local optical design data retrieval)'}
    body = None
    if payload is not None:
        headers['Content-Type'] = 'application/json'
        body = json.dumps(payload).encode()
    with urlopen(Request(url, data=body, headers=headers), timeout=45) as r:
        return r.read(), dict(r.headers)

def query(q):
    data = json.loads(get('https://www.thorlabs.com/graphql', {'query': q})[0])
    if data.get('errors'):
        raise RuntimeError(json.dumps(data['errors'])[:1500])
    return data['data']

def acquire(part):
    dest = OUT / part
    dest.mkdir(exist_ok=True)
    record = {'part': part, 'product_url': 'https://www.thorlabs.com/item/' + part, 'downloads': []}
    try:
        hits = query('query { products(storeId:"%s", userId:"", currencyCode:"USD", cultureName:"en-US", query:%s, first:15) { items { id code name } } }' % (STORE, json.dumps(part)))['products']['items']
        hit = next((h for h in hits if h['code'].upper() == part.upper()), None)
        if hit is None:
            record['status'] = 'exact_part_not_found'
            record['hits'] = hits
            return record
        prod = query('query { product(storeId:"%s", currencyCode:"USD", cultureName:"en-US", id:%s) { id code name assets { id name url mimeType group description optiUrl } properties { name value } descriptions { reviewType content } } }' % (STORE, json.dumps(hit['id'])))['product']
        (dest/'product.json').write_text(json.dumps(prod,ensure_ascii=False,indent=2),encoding='utf-8')
        record['id'] = hit['id']
        record['name'] = hit['name']
        record['assets'] = prod['assets']
        for asset in prod['assets']:
            hint = ' '.join(str(asset.get(k) or '') for k in ['name','url','description','group']).lower()
            if not any(k in hint for k in ['step','zemax','cad pdf','cadpdf','autocadpdf','specsheet','spec sheet']):
                continue
            url = asset.get('optiUrl') or asset.get('url')
            if not url: continue
            url = urljoin('https://www.thorlabs.com/', url)
            filename = re.sub(r'[^A-Za-z0-9._-]+','_', Path(urlparse(url).path).name) or str(asset['id'])
            try:
                data,headers = get(url)
                if data.lstrip().lower().startswith((b'<!doctype html', b'<html')):
                    raise ValueError('HTML returned instead of CAD/document')
                target = dest/filename
                target.write_bytes(data)
                dl = {'asset_name': asset['name'], 'url':url,'file':str(target.relative_to(ROOT)), 'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'content_type':headers.get('Content-Type')}
                if zipfile.is_zipfile(io.BytesIO(data)):
                    dl['extracted'] = []
                    with zipfile.ZipFile(io.BytesIO(data)) as z:
                        for member in z.infolist():
                            if member.is_dir() or Path(member.filename).suffix.lower() not in ['.step','.stp','.zmx','.agf','.pdf']:
                                continue
                            safe = re.sub(r'[^A-Za-z0-9._-]+','_',Path(member.filename).name)
                            p = dest/safe
                            p.write_bytes(z.read(member))
                            dl['extracted'].append(str(p.relative_to(ROOT)))
                record['downloads'].append(dl)
            except Exception as e:
                record['downloads'].append({'asset_name':asset['name'],'url':url,'error':str(e)})
        record['status'] = 'metadata_retrieved'
    except Exception as e:
        record['status'] = 'error'
        record['error'] = str(e)
    return record

if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(acquire, PARTS))
    manifest={'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'records':results}
    (OUT/'manufacturer_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    for r in results:
        print(r['part'],r['status'],[(d.get('asset_name'),d.get('bytes'),d.get('error')) for d in r['downloads']])
        if not r['downloads']:
            print('assets',[(a['name'],a.get('group')) for a in r.get('assets',[])])
