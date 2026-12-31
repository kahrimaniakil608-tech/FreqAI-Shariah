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

for i in range(2,102):
 db.execute("insert into trades values(?, 'BTC/USDT',100,105,'2025',?,5,0,'exit',1)",(i,str(2000+i)))
 db.execute("insert into orders values(?,'buy',1)",(i,))
db.execute("insert into trades values(102,'BTC/USDT',100,null,'2025',null,null,1,null,1)")
db.execute("insert into orders values(102,'buy',1)")
db.commit()
small=snapshot('Trend',compact=True)
assert small['profit']==505 and len(small['trades'])==51
assert {t['id'] for t in small['trades']} == set(range(52,103))
print('PASS bounded dashboard history and lifetime profit')
