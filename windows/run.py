"""Native Windows supervisor. No account API, service or startup registration."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / 'state'
sys.path[:0] = [str(ROOT / sub) for sub in ('', 'strategies', 'models', 'dell')]
import dell
import screening

BOTS = {'LightGBM': 'DellLight', 'XGBoost': 'DellXGB', 'CatBoost': 'DellCat',
        'Trend': None, 'QLearning': None}
THREADS = ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS',
           'NUMEXPR_NUM_THREADS', 'LOKY_MAX_CPU_COUNT', 'BLIS_NUM_THREADS')


def configure():
    for key in list(os.environ):
        if key.upper().startswith(('FREQTRADE__', 'SHARIAH_', 'TG_', 'BINANCE_', 'PYTHONPATH')):
            os.environ.pop(key)
    for key in THREADS:
        os.environ[key] = '1'
    os.environ.update(SCREEN_QUOTE='USDT', PUBLISH_VOTES='1', MANUAL_SIGNALS='1',
                      SHARIAH_WINDOWS='1', SHARIAH_TRAIN_LOCK=str(STATE/'train.lock'),
                      MPLCONFIGDIR=str(STATE/'matplotlib'), JOBLIB_TEMP_FOLDER=str(STATE))
    dell.POOL = screening.CONFIG = ROOT / 'config'


def check():
    import talib, lightgbm, xgboost, catboost, freqtrade
    from DellModels import DellLight, DellXGB, DellCat
    from Alternatives import Trend, QLearning
    from ScreenedSpot import ScreenedSpot
    print('OK: 5 strategji,', len(dell.candidates()), 'çifte kandidate. Asnjë urdhër.')


def active():
    reviewed = screening.approved('USDT') & dell.candidates()
    if not reviewed:
        raise SystemExit('Pa miratime. Shiko WINDOWS.md dhe config/reviews.json. Asnjë bot nuk u nis.')
    with urlopen('https://api.binance.com/api/v3/exchangeInfo', timeout=25) as response:
        pairs = dell.select(reviewed, json.load(response)['symbols'])
    if not pairs:
        raise SystemExit('Asnjë çift i miratuar aktiv në Binance Spot.')
    return pairs


def telegram():
    values = {}
    for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
        key, _, val = line.partition('=')
        if key.strip() in ('TG_TOKEN','TG_CHAT'):
            values[key.strip()] = val.strip()
    return values


def arguments(name, folder):
    screening.OUTPUT = folder / 'paper.json'
    screening.generate(name)
    c = json.loads(screening.OUTPUT.read_text())
    exchange = c['exchange']
    if (c['dry_run'] is not True or c['trading_mode'] != 'spot' or c['stake_currency'] != 'USDT'
            or c.get('force_entry_enable') or c.get('add_config_files') or exchange['name'] != 'binance'
            or set(exchange) - {'name','pair_whitelist','pair_blacklist'}
            or not set(exchange['pair_whitelist']) <= screening.approved('USDT')):
        raise SystemExit('Lejohet vetëm simulim Spot pa çelësa.')
    model = BOTS[name]
    args = ['trade','--config',str(screening.OUTPUT),'--userdir',str(folder),
            '--strategy-path',str(ROOT/'strategies'),'--strategy','ScreenedSpot' if model else name,
            '--db-url','sqlite:///paper.sqlite']
    if model:
        args += ['--freqaimodel',model,'--freqaimodel-path',str(ROOT/'dell')]
    return args


def child(name):
    # Pairs are handed down only by this supervisor. Never trust approvals from env.
    if name == 'dashboard':
        os.environ.update(telegram())
        runpy.run_path(str(ROOT/'dashboard.py'),run_name='__main__')
        return
    folder = STATE / (name+'-USDT')
    folder.mkdir(exist_ok=True)
    os.chdir(folder)
    args = arguments(name,folder)
    from freqtrade.main import main
    main(args)


def supervise():
    import msvcrt
    with (STATE/'running.lock').open('a+b') as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            raise SystemExit('Një kopje po punon tashmë.')
        pairs = active()
        os.environ['DELL_PAIRS'] = ','.join(pairs)
        print('Vetëm simulim. Çiftet:', *pairs)
        if not all(telegram().get(k) for k in ('TG_TOKEN','TG_CHAT')):
            print('Telegram joaktiv. Plotëso .env vetëm nëse dëshiron njoftime.')
        print('Paneli lokal http://127.0.0.1:8787 · Ctrl+C ndalon të gjitha proceset.')
        children = {}
        attempts = {}
        names = ['dashboard', *BOTS]
        try:
            while True:
                if not screening.approved('USDT').intersection(pairs):
                    raise SystemExit('Miratimet skaduan. Monitorimi u ndal. Kontrollo pozicionet manualisht.')
                for name in names:
                    proc = children.get(name)
                    if proc and proc.poll() is None:
                        continue
                    if name == 'dashboard' and proc:
                        raise SystemExit('Paneli u ndal. Kontrollo portën 8787.')
                    now = time.monotonic()
                    attempts[name] = [t for t in attempts.get(name,[]) if now-t < 600]
                    if len(attempts[name]) >= 3:
                        raise SystemExit(f'{name} u ndal tri herë. Kontrollo memorien dhe mesazhet.')
                    attempts[name].append(now)
                    children[name] = subprocess.Popen(
                        [sys.executable,'-I','-X','utf8',str(Path(__file__).resolve()),name],cwd=ROOT)
                    time.sleep(5)
                time.sleep(10)
        finally:
            for proc in children.values():
                if proc.poll() is None:
                    proc.terminate()
            for proc in children.values():
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()


if __name__ == '__main__':
    if os.name != 'nt':
        raise SystemExit('Vetëm Windows x64.')
    configure()
    action = sys.argv[1]
    if action == 'check':
        check()
    elif action == 'start':
        try:
            supervise()
        except KeyboardInterrupt:
            print('Monitorimi u ndal.')
    elif action in BOTS or action == 'dashboard':
        child(action)
    else:
        raise SystemExit('Komandë e panjohur.')
