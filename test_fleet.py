import fleet as f, json, tempfile, sqlite3
from pathlib import Path
for name in f.NAMES:
    a=json.loads(f.compose(name,123))['services']
    assert list(a)==[name.lower()]
    cmd=a[name.lower()]['command']
    assert cmd[:3]==['guard','123',name] and cmd[3].startswith('freqtrade trade')
c=json.loads(Path('config/base.json').read_text())
c['exchange']['pair_whitelist']=['BTC/EUR']
f.validate(c)
for k,v in [('dry_run',False),('stake_currency','USDT'),('dry_run_wallet',5000),('trading_mode','futures')]:
    try: f.validate(dict(c,**{k:v}))
    except ValueError: continue
    raise AssertionError(k)
with tempfile.TemporaryDirectory() as t:
    p=Path(t)
    (p/'heartbeat').touch()
    with sqlite3.connect(p/'paper.sqlite') as db:
        db.executescript("""create table trades(id,amount,close_date,is_open,close_profit_abs);
        create table orders(ft_trade_id,ft_order_side,filled);
        insert into trades values(1,1,1,0,100),(2,1,2,0,-55),(3,1,null,1,null),(4,1,4,0,999);
        insert into orders values(1,'buy',1),(2,'buy',1),(3,'buy',1);""")
    r=f.snapshot(p)
    assert (r['pnl'],r['dd'],r['closed'],r['opened'])==(45,5,2,1)
    msg=f.report([r,None,None,None,None],r['pulse'],r['pulse']+f.WEEK)
    assert 'pa të dhëna' in msg and 'Fitimi ↓ · LightGBM' in msg
print('OK')
