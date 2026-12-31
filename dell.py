"""Generate an isolated, CPU-only Compose project for the Dell. Run from repo root."""
import json
from pathlib import Path
from urllib.request import urlopen

MODELS = {'lightgbm':'DellLight', 'xgboost':'DellXGB', 'catboost':'DellCat'}
POOL = Path('config')
OUT = Path('compose.dell.yaml')


def candidates():
    from coins import universe
    return {a+'/USDT' for a in universe(POOL) - {'USDT'}}


def select(approved, symbols):
    active = {s['baseAsset']+'/'+s['quoteAsset'] for s in symbols
              if s['status']=='TRADING' and s.get('isSpotTradingAllowed') is True}
    return sorted(candidates() & approved & active)


def compose(pairs):
    if not pairs or not set(pairs) <= candidates():
        raise ValueError('Expected active reviewed USDT pairs')
    spec = json.loads(Path('compose.yaml').read_text())
    spec['name'] = 'shariah-dell8'
    spec['volumes']['training'] = {}
    for key, svc in spec['services'].items():
        svc.update(restart='unless-stopped', init=True,
                   logging={'driver':'json-file','options':{'max-size':'5m','max-file':'2'}})
        # Limit glibc fragmentation after repeated training and model reloads.
        svc['environment'].update(MALLOC_ARENA_MAX='2', MALLOC_TRIM_THRESHOLD_='262144')
        if key == 'dashboard':
            svc['mem_limit'] = '192m'
            svc['volumes'] = ['./index.dell.html:/index.html:ro' if v.startswith('./index.html:')
                              else v for v in svc['volumes']]
            # The dashboard reads plain names. manual.monitor uses quote-suffixed paths.
            svc['volumes'] += [v.replace(':ro','-USDT:ro') for v in svc['volumes'] if ':/db/' in v]
            svc['environment']['DELL_PAIRS'] = ','.join(pairs)
            continue
        ai = key in MODELS
        svc.update(mem_limit='1450m' if ai else '900m', cpus=1.0, stop_grace_period='90s')
        env = svc['environment']
        for var in ('OMP_NUM_THREADS','LOKY_MAX_CPU_COUNT','OPENBLAS_NUM_THREADS',
                    'MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS'):
            env[var] = '1'
        env.update(SCREEN_QUOTE='USDT', DELL_PAIRS=','.join(pairs),
                   PYTHONPATH='/policy:/models:/freqtrade')
        svc['healthcheck'] = dict(test=['CMD','python','-c',
            'import os,time,sys; sys.exit(time.time()-os.stat("/freqtrade/user_data/heartbeat").st_mtime>600)'],
            interval='60s',timeout='10s',retries=3,start_period='15m')
        if ai:
            svc['volumes'] += ['./dell:/low:ro','training:/training']
            cmd = svc['command'][0]
            prefix, tail = cmd.split('--freqaimodel ',1)
            svc['command'] = [prefix+'--freqaimodel '+MODELS[key]+' --freqaimodel-path /low --db-url '+tail.split('--db-url ',1)[1]]
    return spec


def main():
    from strategies import screening
    screening.CONFIG = POOL
    OUT.unlink(missing_ok=True)
    with urlopen('https://api.binance.com/api/v3/exchangeInfo',timeout=30) as response:
        pairs = select(screening.approved('USDT'), json.load(response)['symbols'])
    print('Aktive dhe të miratuara:', len(pairs), 'nga', len(candidates()), 'çifte', *pairs)
    print('Të përjashtuara:', *sorted(candidates()-set(pairs)))
    if not pairs:
        raise SystemExit('Pa miratime aktive. Kontrollo config/reviews.json.')
    spec = compose(pairs)
    html = Path('index.html').read_text().replace('€','USDT')
    from html import escape
    info = ('<details><summary>Monedhat në nisjen e fundit</summary>'
            '<p>Çiftet e zgjedhura në nisje · '+escape(', '.join(pairs))+'</p>'
            '<p>Jashtë monitorimit në nisje · '+escape(', '.join(sorted(candidates()-set(pairs))))+'</p>'
            '<p>Për të shtuar simbol përdor <code>python3 coins.py add SIMBOLI</code> '
            'në kompjuter. Kërkohen verifikim dhe rinisje për sinjale.</p></details>')
    Path('index.dell.html').write_text(html.replace('</h1>', '</h1>'+info, 1))
    OUT.write_text(json.dumps(spec,indent=2))


if __name__ == '__main__':
    main()
