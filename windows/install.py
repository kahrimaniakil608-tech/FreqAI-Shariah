"""Copy only the distributed code, never reviews, account files or credentials."""
from pathlib import Path
import os
import subprocess
import sys

SOURCE = Path(__file__).resolve().parents[1]
FILES = (
    'config/base.json', 'config/candidates.json', 'config/coins.txt', 'config/evidence.json',
    'config/reviews.example.json', 'config/spot-review.json', 'coins.py', 'dell.py',
    'dashboard.py', 'index.html', 'manual.py', 'models/PaperCat.py', 'dell/DellModels.py',
    'strategies/ScreenedSpot.py', 'strategies/Alternatives.py', 'strategies/screening.py',
    'windows/run.py', 'WINDOWS.md', 'LICENSE',
)


def copy_new(source, destination):
    for name in FILES:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as out:
            out.write((source / name).read_bytes())


def install():
    root = Path(os.environ['LOCALAPPDATA']) / 'FreqAI-Shariah'
    if os.name != 'nt' or Path.cwd() != root or root.resolve() != root:
        raise SystemExit('Start only from install-windows.cmd in a local folder.')
    copy_new(SOURCE, root)
    (root / 'state').mkdir()
    with (root / '.env').open('x') as f:
        f.write('TG_TOKEN=\nTG_CHAT=\n')
    subprocess.run([sys.executable, '-I', '-X', 'utf8', 'windows/run.py', 'check'], check=True)
    with (root / 'Start.cmd').open('x', encoding='ascii') as f:
        f.write('@echo off\nsetlocal DisableDelayedExpansion\ncd /d "%~dp0" || exit /b 1\n'
                '"env\\Scripts\\python.exe" -I -X utf8 windows\\run.py start\n'
                'if errorlevel 1 pause\n')


if __name__ == '__main__':
    install()
