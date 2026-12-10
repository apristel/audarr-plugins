"""Publish only the package selected by the validated release tag."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

tag=os.environ['RELEASE_TAG']
catalog=json.loads(Path('catalog.json').read_text())
plugin=next((p for p in catalog['plugins'] if tag==p['id']+'-v'+p['version']),None)
if not plugin:raise SystemExit('Tag does not match a catalogue version')
package=Path('dist')/plugin['filename']
assert hashlib.sha256(package.read_bytes()).hexdigest()==plugin['sha256']
checksum=Path('dist')/'SHA256SUMS.txt';checksum.write_text(plugin['sha256']+'  '+package.name+'\n',encoding='utf-8')
subprocess.run(['gh','release','create',tag,str(package),str(checksum),'--title',plugin['title']+' '+plugin['version'],
                '--notes',plugin['description']+'\n\nRequires Audarr '+plugin['min_core']+' or newer. Install or update from Plugins → Browse plugins.','--latest=false'],check=True)
