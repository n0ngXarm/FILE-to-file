"""Build on Windows CI only; no developer machine dependency installation."""
import importlib.metadata
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
NAME = 'FILEtoFile'
DISPLAY_NAME = 'FILE-to-file'
ENTRY = 'app.py'
VERSION = '1.2.0'


def build(name, entry, windowed):
    command = [
        sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir', '--noupx',
        '--name', name,
        '--icon', 'assets/app.ico',
        '--additional-hooks-dir', 'packaging/hooks',
        '--runtime-hook', 'packaging/diagnostics_hook.py',
        '--version-file', 'packaging/version_info.txt',
        '--add-data', 'assets;assets',
        '--hidden-import', 'core.image_converter',
        '--hidden-import', 'core.pdf_doc',
        '--hidden-import', 'core.video_audio',
        '--hidden-import', 'core.gif_converter',
        '--hidden-import', 'core.conversion_support',
        '--hidden-import', 'core.ui_dialog',
        '--hidden-import', 'core.notify',
        '--hidden-import', 'core.utils',
        '--windowed' if windowed else '--console',
    ]
    subprocess.run(command + [entry], cwd=root, check=True)


if sys.platform != 'win32':
    raise SystemExit('Run this build on Windows CI')

version_tuple = tuple(int(x) for x in VERSION.split('.')) + (0,)
(root / 'packaging/version_info.txt').write_text(
    "VSVersionInfo(ffi=FixedFileInfo(filevers=" + repr(version_tuple)
    + ", prodvers=" + repr(version_tuple)
    + ", mask=0x3f, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)), "
    "kids=[StringFileInfo([StringTable('040904B0', ["
    "StringStruct('CompanyName','n0ngXarm'), "
    "StringStruct('FileDescription'," + repr(DISPLAY_NAME) + "), "
    "StringStruct('FileVersion'," + repr(VERSION) + "), "
    "StringStruct('ProductName'," + repr(DISPLAY_NAME) + "), "
    "StringStruct('ProductVersion'," + repr(VERSION) + ")])]), "
    "VarFileInfo([VarStruct('Translation',[1033,1200])])])",
    encoding='utf-8',
)

build(NAME, ENTRY, True)
stage = root / 'dist' / NAME
for document in ('LICENSE', 'README.md'):
    if (root / document).exists():
        shutil.copy2(root / document, stage / document)

source = root / 'dist/corresponding-source.zip'
subprocess.run(['git', 'archive', '--format=zip', '--output', str(source), 'HEAD'], cwd=root, check=True)
shutil.copy2(source, stage / 'corresponding-source.zip')

notices = [
    'Unsigned build. Windows SmartScreen reputation is not guaranteed.',
    'No firewall rules, antivirus exclusions or background services are installed.',
    'Python: ' + sys.version,
    'Application source: corresponding-source.zip',
    'Optional external converters (FFmpeg, LibreOffice, Poppler) are detected from PATH when installed.',
]
for package in ('Pillow',):
    try:
        dist = importlib.metadata.distribution(package)
        notices.append(f'{package} {dist.version}')
        for f in dist.files or []:
            if any(word in str(f).lower() for word in ('license', 'copying', 'notice')):
                src = Path(dist.locate_file(f))
                if src.is_file():
                    dest = stage / 'licenses' / package / str(f).replace('..', '_')
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dest)
    except importlib.metadata.PackageNotFoundError:
        pass

python_license = Path(sys.base_prefix) / 'LICENSE.txt'
if python_license.exists():
    (stage / 'licenses').mkdir(exist_ok=True)
    shutil.copy2(python_license, stage / 'licenses/Python-LICENSE.txt')

(stage / 'BUILD-NOTICES.txt').write_text('\n'.join(notices), encoding='utf-8')

compiler = Path(r'C:\Program Files (x86)\Inno Setup 6\ISCC.exe')
if not compiler.exists():
    raise SystemExit('Inno Setup 6 unavailable on CI runner')
subprocess.run([str(compiler), str(root / 'packaging/windows.iss')], cwd=root, check=True)
