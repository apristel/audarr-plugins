"""Deterministic, universal extension packages; no third-party Python dependencies."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parent
def build(plugin):
    source=ROOT/plugin;manifest=json.loads((source/'manifest.json').read_text(encoding='utf-8'))
    assert manifest['id']==plugin
    name='audarr-'+plugin+'-'+manifest['version']+'.zip'
    output=ROOT/'dist';output.mkdir(exist_ok=True)
    target=output/name
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_STORED) as archive:
        for filename in ('manifest.json','plugin.py'):
            info=zipfile.ZipInfo(filename,date_time=(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            archive.writestr(info,(source/filename).read_text(encoding='utf-8').replace('\r\n','\n').encode())
    return {**manifest,'filename':name,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}

if __name__=='__main__':
    catalog={'schema':1,'plugins':[build(name) for name in ('lyrics','fingerprint')]}
    (ROOT/'catalog.json').write_text(json.dumps(catalog,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
    print(json.dumps({p['id']:p['sha256'] for p in catalog['plugins']}))
