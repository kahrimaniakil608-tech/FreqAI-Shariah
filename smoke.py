from pathlib import Path
import json,sys,os,subprocess,tempfile
import numpy as np,pandas as pd
from freqtrade.configuration import Configuration
from freqtrade.enums import RunMode
from freqtrade.resolvers import StrategyResolver
from freqtrade.resolvers.freqaimodel_resolver import FreqaiModelResolver
from freqtrade.configuration.config_validation import validate_config_consistency
from types import SimpleNamespace
sys.path.insert(0,str(Path.cwd()/"strategies"))
import screening
root=Path.cwd()
d=Path(tempfile.mkdtemp())
r=json.load(open('config/reviews.example.json'))[0]
r.update(pair='BTC/EUR',reviewer='fixture',reason='test',source='https://example.org',decision='approved',reviewed='2020-01-01',expires='2099-01-01')
for k in r:
 if r[k] is False:r[k]=True
(d/'reviews.json').write_text(json.dumps([r]))
(d/'base.json').write_bytes(Path('config/base.json').read_bytes())
(d/'evidence.json').write_bytes(Path('config/evidence.json').read_bytes())
screening.CONFIG=d
screening.OUTPUT=d/'paper.json'
for name,model in zip(['Trend','QLearning','ScreenedSpot','ScreenedSpot','ScreenedSpot'],['','','LightGBMRegressor','XGBoostRegressor','PaperCat']):
 print('START',name,model,flush=True)
 screening.generate({'LightGBMRegressor':'LightGBM','XGBoostRegressor':'XGBoost','PaperCat':'CatBoost'}.get(model,name))
 args=dict(config=[str(d/'paper.json')],strategy=name,strategy_path=str(root/'strategies'),user_data_dir=str(d),freqaimodel_path=str(root/'models'),command='trade')
 if model:args['freqaimodel']=model
 c=Configuration(args,RunMode.DRY_RUN).get_config()
 s=StrategyResolver.load_strategy(c)
 validate_config_consistency(c)
 s.bot_start()
 assert s.confirm_trade_entry('BTC/EUR','long') and not s.confirm_trade_entry('BTC/EUR','short') and not s.confirm_trade_entry('ETH/EUR','long')
 n=700
 v=100+np.random.default_rng(0).normal(size=n).cumsum()
 df=pd.DataFrame(dict(date=pd.date_range('2024',periods=n,freq='3min',tz='UTC'),open=v,close=v,high=v+1,low=v-1,volume=v))
 if model:
  m=FreqaiModelResolver.load_freqaimodel(c)
  s.freqai_info=c['freqai']
  df=s.feature_engineering_expand_all(df,10,{})
  df=s.feature_engineering_expand_basic(df,{})
  df=s.feature_engineering_standard(df,{})
  df=s.set_freqai_targets(df,{}).dropna()
  x=df.filter(regex='^%');y=df[['&-s_close']]
  data={k+'_'+a:b.iloc[sl] for k,sl in [('train',slice(None,-50)),('test',slice(-50,None))] for a,b in [('features',x),('labels',y),('weights',pd.Series(np.ones(len(x))))]}
  m.freqai_info['activate_tensorboard']=False
  f=m.fit(data,SimpleNamespace(pair='BTC/EUR',data_path=d))
  assert np.isfinite(f.predict(x.tail(50))).all()
  df['do_predict']=1
  df['&-s_close']=f.predict(x)
 else:df=s.populate_indicators(df,{})
 os.environ['PUBLISH_VOTES']='1'
 df=s.advise_entry(df,{'pair':'BTC/EUR'})
 df=s.advise_exit(df,{'pair':'BTC/EUR'})
 assert json.loads((d/'BTC-EUR.vote').read_text())['pair']=='BTC/EUR'
 (d/'BTC-EUR.vote').unlink()
 print('PASS',name,model,flush=True)

(d/'reviews.json').write_text('[]')
assert not s.confirm_trade_entry('BTC/EUR','long')
assert s.custom_exit('BTC/EUR',None,None,None,None)=='review_withdrawn'
print('PASS revoked')

from manual import decide, NAMES
def votes(buyers):
 return {n:dict(stamp=180,pair="ETH/USDC",close=100,buy=n in buyers,sell=n not in buyers) for n in NAMES}
v=votes({"Trend","LightGBM","CatBoost"})
assert decide("ETH/USDC",v,None,200)[1]==100
assert not decide("ETH/USDC",v,None,360)
assert not decide("ETH/USDC",votes({"Trend","QLearning","CatBoost"}),None,200)
assert "Stop Loss" in decide("ETH/USDC",v,105,200)[0]
assert "Take Profit" in decide("ETH/USDC",v,95,200)[0]
assert decide("ETH/USDC",votes(set()),100,200)[1] is None
def accept(pair):
 (d/'reviews.json').write_text(json.dumps([dict(r,pair=pair,scope='Binance Spot '+pair.split('/')[1])]))
 return pair in screening.approved()
assert accept('ETH/USDC') and not accept('SHIB/EUR') and not accept('ETH/DAI') and not accept('XYZ/EUR')
print('PASS consensus, expiry, exits, multi-quote and asset exclusions')

import manual
from io import BytesIO
from urllib.parse import parse_qs
messages=[]
def fake(url,data,timeout):
 messages.append(parse_qs(data.decode())['text'][0])
 return BytesIO(b'{"ok":true}')
class Clock:
 def time(self): return 200
 def sleep(self,seconds):
  if seconds==10: raise StopIteration
manual.time=Clock()
manual.urlopen=fake
assert accept('ETH/USDC')
def tick(v):
 for name, vote in v.items():
  folder=d/(name+'-USDC')
  folder.mkdir(exist_ok=True)
  (folder/'ETH-USDC.vote').write_text(json.dumps(vote))
 try: manual.monitor("fixture","fixture",d,str(d/'signals.db'))
 except StopIteration: pass
tick(v)
tick(v)
assert len(messages)==1 and 'BUY' in messages[0]
manual.time.time=lambda:381
tick({k:dict(a,stamp=360,close=104) for k,a in v.items()})
assert len(messages)==2 and 'SELL' in messages[1]
print('PASS manual Telegram routing, duplicate suppression and target')

# Resolve the low-memory profile against the actual Freqtrade image, offline.
sys.path.insert(0,str(root/'models'))
os.environ.update(SCREEN_QUOTE='USDT', DELL_PAIRS='BTC/USDT')
fixture=json.loads((root/'config/reviews.example.json').read_text())[0]
fixture.update(pair='BTC/USDT',scope='Binance Spot USDT',reviewer='fixture',reason='test',
               source='https://example.invalid',decision='approved',reviewed='2020-01-01',expires='2099-01-01')
for key in fixture:
 if fixture[key] is False: fixture[key]=True
(d/'reviews.json').write_text(json.dumps([fixture]))
screening.CONFIG=d
screening.OUTPUT=d/'paper.json'
for name,model in [('LightGBM','DellLight'),('XGBoost','DellXGB'),('CatBoost','DellCat')]:
 screening.generate(name)
 args=dict(config=[str(d/'paper.json')],strategy='ScreenedSpot',strategy_path=str(root/'strategies'),
           user_data_dir=str(d),freqaimodel_path=str(root/'dell'),freqaimodel=model,command='trade')
 c=Configuration(args,RunMode.DRY_RUN).get_config()
 s=StrategyResolver.load_strategy(c)
 validate_config_consistency(c)
 s.bot_start()
 assert FreqaiModelResolver.load_freqaimodel(c).__class__.__name__==model
print('PASS Dell model resolution')
