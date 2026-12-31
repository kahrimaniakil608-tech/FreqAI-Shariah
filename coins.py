"""One local watchlist for the Dell profile and the Binance status checker."""
import argparse
import json
from pathlib import Path
import re

CONFIG = Path(__file__).resolve().parent / 'config'


def symbol(value):
    value = value.strip().upper()
    if not re.fullmatch('[A-Z0-9]{2,32}', value):
        raise ValueError(f'Simbol i pavlefshëm: {value!r}. Shkruaj vetëm simbolin pa /USDT.')
    return value


def extras(folder):
    lines = (folder/'coins.txt').read_text(encoding='utf-8-sig').splitlines()
    return {symbol(line) for line in lines if line.strip() and not line.lstrip().startswith('#')}


def universe(folder=CONFIG):
    snapshot = json.loads((folder/'spot-review.json').read_text())
    base = {symbol(row['asset']) for row in snapshot['assets']
            if row['market'] in ('spot candidate','quote')}
    records = json.loads((folder/'candidates.json').read_text())
    pairs = {r['pair'] for r in records if r['pair'].endswith('/USDT')}
    if 'USDT' not in base or pairs != {a+'/USDT' for a in base - {'USDT'}}:
        raise ValueError('Listat bazë nuk përputhen.')
    return base | extras(folder)


def add(values, folder=CONFIG):
    new = sorted({symbol(v) for v in values} - universe(folder))
    if new:
        path = folder/'coins.txt'
        with path.open('a', encoding='utf-8') as f:
            f.write('\n' + '\n'.join(new) + '\n')
    return new


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['list','add'],nargs='?',default='list')
    parser.add_argument('symbols',nargs='*')
    args = parser.parse_args()
    try:
        if args.action == 'add':
            if not args.symbols:
                parser.error('Shembull: python3 coins.py add ZIL')
            print('Shtuar për shqyrtim:', *add(args.symbols))
        elif args.symbols:
            parser.error('Përdor add për të shtuar monedha.')
        assets = universe()
        print(len(assets), 'asete për kontroll, përfshirë USDT:', *sorted(assets))
        print('Lista nuk është miratim. Sinjalet kërkojnë verifikim të veçantë.')
    except (ValueError,OSError) as error:
        parser.error(str(error))
