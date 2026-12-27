import tempfile,sqlite3
from pathlib import Path
p=Path(tempfile.mkdtemp())
(p/'Trend').mkdir()
(p/'Trend/heartbeat').touch()
db=sqlite3.connect(p/'Trend/paper.sqlite')
db.executescript("""create table trades(id,pair,open_rate,close_rate,open_date,close_date,close_profit_abs,is_open,exit_reason,amount);
create table orders(ft_trade_id,ft_order_side,filled);
insert into trades values(1,'BTC/EUR',100,105,'2025','2026',5,0,'exit',1);
insert into orders values(1,'buy',1);""")
exec(Path('dashboard.py').read_text().split('if token and chat:')[0].replace('/db',str(p)).replace('/state',str(p)))
assert snapshot('Trend')['profit']==5 and snapshot('Trend')['active']
token=chat='fixture'
sent=[]
from io import BytesIO
def fake(url,data,timeout):
 sent.append(data)
 return BytesIO(b'{"ok":true}')
urlopen=fake
def stop(t):
 if t==12:raise StopIteration
time.sleep=stop
for _ in range(2):
 try:notify()
 except StopIteration:pass
assert len(sent)==2 and b'BUY' in sent[0] and b'SELL' in sent[1]
print('PASS snapshot and mocked Telegram dedup')
