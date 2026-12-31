import json, os, sys, tempfile, threading, unittest, time
from pathlib import Path
from unittest.mock import patch, Mock
import dell
from strategies import screening


class DellTest(unittest.TestCase):
    def test_universe(self):
        all_pairs = dell.candidates()
        self.assertTrue({'ZIL/USDT','GALA/USDT','SAGA/USDT'} <= all_pairs)
        symbols = [dict(baseAsset=p.split('/')[0],quoteAsset='USDT',status='TRADING',
                        isSpotTradingAllowed=True) for p in all_pairs]
        self.assertEqual(dell.select(all_pairs,symbols),sorted(all_pairs))
        self.assertFalse(dell.select(set(),symbols))
        symbols[0]['status']='BREAK'
        symbols[1]['isSpotTradingAllowed']=False
        self.assertEqual(len(dell.select(all_pairs,symbols)),len(all_pairs)-2)
        with self.assertRaises(ValueError):
            dell.compose([])

    def test_local_list(self):
        import coins
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for f in ['coins.txt','spot-review.json','candidates.json']:
                (folder/f).write_bytes((Path('config')/f).read_bytes())
            with patch.object(dell,'POOL',folder):
                old = dell.candidates()
                self.assertEqual(coins.add(['zil','btc','zztest','ZZTEST'],folder),['ZZTEST'])
                self.assertEqual(dell.candidates(),old | {'ZZTEST/USDT'})
                with self.assertRaises(ValueError):
                    coins.add(['OK','GALA/USDT'],folder)
                self.assertNotIn('OK/USDT',dell.candidates())
                self.assertFalse(dell.select(set(),[dict(baseAsset='ZZTEST',quoteAsset='USDT',
                                      status='TRADING',isSpotTradingAllowed=True)]))

    def test_compose(self):
        pairs = sorted(dell.candidates())
        services = dell.compose(pairs)['services']
        self.assertEqual(len(services),6)
        self.assertLess(sum(int(v['mem_limit'][:-1]) for v in services.values()),6400)
        for name,s in services.items():
            self.assertEqual(s['restart'],'unless-stopped')
            self.assertEqual(s['environment']['DELL_PAIRS'].split(','),pairs)
            if name=='dashboard':
                self.assertEqual(len([v for v in s['volumes'] if '-USDT:ro' in v]),5)
                continue
            self.assertEqual(s['environment']['OMP_NUM_THREADS'],'1')
            self.assertNotIn('TG_TOKEN',s['environment'])
            if name in dell.MODELS:
                self.assertIn('training:/training',s['volumes'])
                self.assertIn('--freqaimodel '+dell.MODELS[name],s['command'][0])

    def test_generated(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(screening,'CONFIG',Path(tmp)), \
                patch.object(screening,'OUTPUT',Path(tmp)/'out'), \
                patch.dict(os.environ,SCREEN_QUOTE='USDT',DELL_PAIRS='BTC/USDT,ETH/USDT'):
            for f in ['base.json','evidence.json']:
                (Path(tmp)/f).write_bytes((Path('config')/f).read_bytes())
            with self.assertRaises(SystemExit):
                screening.generate('LightGBM')
            row = dict(pair='BTC/USDT',decision='approved',scope='Binance Spot USDT',
                       source='https://example.invalid',reviewer='TEST',reason='fixture',
                       reviewed='2020-01-01',expires='2099-01-01',lawful_activity=True,
                       token_use_reviewed=True,no_interest=True,possession_confirmed=True,
                       no_excessive_uncertainty=True,conflicts_resolved=True)
            (Path(tmp)/'reviews.json').write_text(json.dumps([row]))
            for name in ['LightGBM','XGBoost','CatBoost','Trend','QLearning']:
                screening.generate(name)
                cfg = json.loads(screening.OUTPUT.read_text())
                self.assertEqual(cfg['exchange']['pair_whitelist'],['BTC/USDT'])
                self.assertTrue(cfg['dry_run'])
                self.assertEqual(cfg['trading_mode'],'spot')
                if name in ['Trend','QLearning']:
                    self.assertNotIn('freqai',cfg)
                else:
                    self.assertEqual(cfg['freqai']['train_period_days'],7)
            del os.environ['DELL_PAIRS']
            screening.generate('LightGBM')
            self.assertEqual(json.loads(screening.OUTPUT.read_text())['freqai']['train_period_days'],15)

    def test_serial(self):
        running = []
        counts = []
        class Fake:
            def train(self):
                running.append(1)
                counts.append(len(running))
                time.sleep(.03)
                running.pop()
        modules = {}
        for name in ('LightGBMRegressor','XGBoostRegressor','PaperCat'):
            key = name if name=='PaperCat' else 'freqtrade.freqai.prediction_models.'+name
            modules[key] = Mock(**{name:Fake})
        ns = {}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules,modules):
            exec(Path('dell/DellModels.py').read_text().replace('/training',tmp),ns)
            workers=[threading.Thread(target=ns[k]().train) for k in dell.MODELS.values()]
            for t in workers:
                t.start()
            for t in workers:
                t.join()
        self.assertEqual(counts,[1,1,1])


if __name__=='__main__':
    unittest.main()
