import json, re, os
from pathlib import Path
from datetime import datetime, timezone

CONFIG = Path("/config")
OUTPUT = Path("/tmp/paper.json")

def approved(quote=None):
    try:
        rows = json.loads((CONFIG/'reviews.json').read_text())
        evidence = json.loads((CONFIG/'evidence.json').read_text())['assets']
        now = datetime.now(timezone.utc).date().isoformat()
        seen, allowed = set(), set()
        for r in rows:
            p = r['pair']
            if p in seen or not re.fullmatch('[A-Z0-9]{2,32}/[A-Z0-9]{2,18}', p):
                return set()
            seen.add(p)
            base, currency = p.split('/')
            if {base,currency} & {'MATIC','HNT','XMR','BUSD','TON'}:
                continue
            def positive(symbol):
                item = evidence.get(symbol, {})
                ratings = {item[k] for k in ('SRB','SC_MY') if k in item}
                return ratings == {'positive'}
            if not positive(base) or (currency != 'EUR' and not positive(currency)):
                continue
            if (r['decision']=='approved' and r['scope']=='Binance Spot '+p.split('/')[1] and (not quote or p.endswith('/'+quote))
                and all(r[k] is True for k in ('lawful_activity','token_use_reviewed',
                'no_interest','possession_confirmed','no_excessive_uncertainty','conflicts_resolved'))
                and r['source'].startswith('https://') and r['reviewer'].strip() and r['reason'].strip()
                and datetime.strptime(r['reviewed'],'%Y-%m-%d').date().isoformat() <= now
                < datetime.strptime(r['expires'],'%Y-%m-%d').date().isoformat()):
                allowed.add(p)
        return allowed
    except Exception:
        return set()

def generate(name):
    quote = os.getenv("SCREEN_QUOTE","EUR")
    pairs = sorted(approved(quote))
    if not pairs:
        raise SystemExit('Nuk ka çifte të miratuara. Kontrollo reviews.json.')
    c = json.loads((CONFIG/'base.json').read_text())
    c['exchange']['pair_whitelist'] = pairs
    c['stake_currency'] = quote
    c['bot_name'] = name
    c['freqai']['identifier'] = name + '-v1'
    if name in ('LightGBM','XGBoost'):
        c['freqai']['model_training_parameters']['n_jobs'] = 2
    if name in ('Trend','QLearning'):
        del c['freqai']
    if 'DELL_PAIRS' in os.environ:
        selected = sorted(set(os.environ['DELL_PAIRS'].split(',')) & set(pairs))
        if not selected or quote != 'USDT' or c['dry_run'] is not True or c['trading_mode'] != 'spot':
            raise SystemExit('No valid Dell Spot simulation pairs')
        c['exchange']['pair_whitelist'] = selected
        if 'freqai' in c:
            ai = c['freqai']
            ai.update(identifier=name+'-dell8-v1', train_period_days=7,
                      data_kitchen_thread_count=1, purge_old_models=1)
            ai['feature_parameters'].update(include_shifted_candles=1)
            if name in ('LightGBM','XGBoost'):
                ai['model_training_parameters']['n_jobs'] = 1
    OUTPUT.write_text(json.dumps(c))

if __name__ == '__main__':
    import sys
    generate(sys.argv[1])
