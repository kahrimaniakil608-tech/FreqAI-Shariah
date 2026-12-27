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
 s.populate_entry_trend(df,{})
 s.populate_exit_trend(df,{})
 print('PASS',name,model,flush=True)

(d/'reviews.json').write_text('[]')
assert not s.confirm_trade_entry('BTC/EUR','long')
assert s.custom_exit('BTC/EUR',None,None,None,None)=='review_withdrawn'
print('PASS revoked')
