#!/usr/bin/env python3
"""Package the plugin as gison3dmap-<version>.zip, ready for QGIS "Install from ZIP"."""
import configparser
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = 'gison3dmap'
INCLUDE = ['*.py', '*.ui', 'metadata.txt', 'icons/*', 'help/*.resx', 'i18n/*', 'tools/*.py', 'processing_provider/*.py']
EXCLUDE = {'build.py'}

meta = configparser.ConfigParser()
meta.read(ROOT / 'metadata.txt', encoding='utf-8')
version = meta['general']['version']

out = ROOT / 'dist' / f'{NAME}-{version}.zip'
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for pattern in INCLUDE:
        for f in sorted(ROOT.glob(pattern)):
            if f.is_file() and f.name not in EXCLUDE:
                z.write(f, f'{NAME}/{f.relative_to(ROOT).as_posix()}')
print(out)
