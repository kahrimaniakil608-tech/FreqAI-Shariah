import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from windows import install, run


class NativeTest(unittest.TestCase):
    def test_copy_only_distributed_files_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            private = root/'notes.txt'
            private.write_text('private')
            install.copy_new(install.SOURCE, root)
            self.assertFalse((root/'.env').exists())
            self.assertFalse((root/'config/reviews.json').exists())
            first = root/install.FILES[0]
            first.write_text('preserve')
            with self.assertRaises(FileExistsError):
                install.copy_new(install.SOURCE, root)
            self.assertEqual(first.read_text(), 'preserve')
            self.assertEqual(private.read_text(), 'private')

    def test_no_review_no_network(self):
        with patch.object(run.screening,'approved',return_value=set()), patch.object(run,'urlopen') as url:
            with self.assertRaises(SystemExit):
                run.active()
            url.assert_not_called()

    def test_five_workers(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {
                'FREQTRADE__DRY_RUN':'false','TG_TOKEN':'fake','BINANCE_API_KEY':'fake',
                'DELL_PAIRS':'BTC/USDT'}), patch.object(run.screening,'CONFIG',run.ROOT/'config'), \
                patch.object(run.screening,'OUTPUT',None), \
                patch.object(run.screening,'approved',return_value={'BTC/USDT'}):
            run.configure()
            self.assertFalse({'TG_TOKEN','FREQTRADE__DRY_RUN','BINANCE_API_KEY'} & set(os.environ))
            self.assertEqual(len(run.BOTS),5)
            for name in run.BOTS:
                folder=Path(temp)/name
                folder.mkdir()
                args=run.arguments(name,folder)
                cfg=json.loads((folder/'paper.json').read_text())
                self.assertTrue(cfg['dry_run'])
                self.assertEqual(cfg['trading_mode'],'spot')
                self.assertEqual(cfg['exchange']['pair_whitelist'],['BTC/USDT'])
                self.assertIn('sqlite:///paper.sqlite',args)
                if os.name == 'nt':
                    from freqtrade.configuration import Configuration
                    from freqtrade.configuration.config_validation import validate_config_consistency
                    from freqtrade.enums import RunMode
                    from freqtrade.resolvers import StrategyResolver
                    from freqtrade.resolvers.freqaimodel_resolver import FreqaiModelResolver
                    params=dict(command='trade',config=[str(folder/'paper.json')],user_data_dir=str(folder),
                                strategy=args[args.index('--strategy')+1],strategy_path=str(run.ROOT/'strategies'))
                    if run.BOTS[name]:
                        params.update(freqaimodel=run.BOTS[name],freqaimodel_path=str(run.ROOT/'dell'))
                    c=Configuration(params,RunMode.DRY_RUN).get_config()
                    s=StrategyResolver.load_strategy(c)
                    validate_config_consistency(c)
                    s.bot_start()
                    if run.BOTS[name]:
                        self.assertEqual(FreqaiModelResolver.load_freqaimodel(c).__class__.__name__,run.BOTS[name])
