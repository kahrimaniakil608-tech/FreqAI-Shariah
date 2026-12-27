"""Local Binance status report. Python 3.10+, no orders or transfers."""
import argparse, getpass, hmac, json, sys, time, warnings
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import HTTPError
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent
ASSETS = sorted(a['asset'] for a in json.loads((ROOT/'config/spot-review.json').read_text())['assets']
                if a['market'] in ('spot candidate','quote'))
if len(set(ASSETS)) != 28:
    sys.exit("Lista nuk përmban 28 simbole unike.")

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def get(path, key='', secret='', **params):
    headers = {}
    if key:
        params.update(timestamp=get('/api/v3/time')['serverTime'], recvWindow=5000)
        headers['X-MBX-APIKEY'] = key
    query = urlencode(params)
    if key:
        query += '&signature=' + hmac.digest(secret.encode(),query.encode(),'sha256').hex()
    req = Request('https://api.binance.com'+path+('?'+query if query else ''),headers=headers)
    with build_opener(NoRedirect()).open(req,timeout=25) as response:
        return json.load(response)

def report(key='', secret=''):
    markets = get('/api/v3/exchangeInfo')['symbols']
    pairs = sorted({(s['baseAsset'],s['quoteAsset']) for s in markets
                    if s['status']=='TRADING' and s.get('isSpotTradingAllowed') is True
                    and s['baseAsset'] in ASSETS and s['quoteAsset'] in ('EUR','USDT','USDC')})
    flags, coins = {}, {}
    if key:
        def signed(path, **kwargs):
            return get(path,key,secret,**kwargs)
        rights = signed('/sapi/v1/account/apiRestrictions')
        if rights.get('enableReading') is not True or any(
            v is True and k != 'enableReading' and (k.startswith('enable') or k.startswith('permits'))
            for k,v in rights.items()):
            raise PermissionError()
        account = signed('/api/v3/account', omitZeroBalances='true')
        flags = {k:account.get(k) is True for k in ('canTrade','canWithdraw')}
        del account
        for coin in signed('/sapi/v1/capital/config/getall'):
            if coin['coin'] in ASSETS:
                coins[coin['coin']] = [
                    dict(network=n['network'],minimum=n.get('withdrawMin'),fee=n.get('withdrawFee'))
                    for n in coin.get('networkList',[])
                    if coin.get('withdrawAllEnable') is True and n.get('withdrawEnable') is True
                    and not n.get('busy',False)]
    rows = {}
    for asset in ASSETS:
        markets_for_asset = ['/'.join(p) for p in pairs if asset in p]
        networks = coins.get(asset)
        status = 'UNKNOWN'
        if networks is not None:
            status = 'ENABLED' if flags['canWithdraw'] and networks else 'BLOCKED'
        rows[asset] = dict(spot=markets_for_asset,withdrawal=status,networks=networks)
    return dict(utc=datetime.now(timezone.utc).isoformat(),account=flags,assets=rows)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--private', action='store_true')
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    key = secret = ''
    if args.private:
        warnings.simplefilter('error',getpass.GetPassWarning)
        if not sys.stdin.isatty(): sys.exit('Përdor terminal privat.')
        key = getpass.getpass('API Key (hidden): ').strip()
        secret = getpass.getpass('Secret Key (hidden): ').strip()
        if not key or not secret: sys.exit('Mungojnë çelësat.')
    folder = Path.home()/'.freqai-local'
    folder.mkdir(mode=0o700,exist_ok=True)
    dest = folder/('private.json' if key else 'public.json')
    while True:
        try:
            data = report(key,secret)
            print(data['utc'],data['account'])
            for symbol,row in data['assets'].items():
                print(symbol, ','.join(row['spot']) or '-',row['withdrawal'],
                      ','.join(n['network'] for n in row['networks'] or []))
        except PermissionError:
            sys.exit('Çelësi duhet të ketë vetëm Enable Reading.')
        except Exception as exc:
            code = exc.code if isinstance(exc,HTTPError) else 'UNKNOWN'
            data = dict(utc=datetime.now(timezone.utc).isoformat(),error=code,assets={})
            print('Kontrolli dështoi. Status i panjohur.',code)
        temp = dest.with_suffix('.tmp')
        temp.write_text(json.dumps(data,indent=2))
        temp.replace(dest)
        print(dest,flush=True)
        if not args.watch or 'error' in data:
            return int('error' in data)
        time.sleep(900)

if __name__ == '__main__':
    sys.exit(main())
