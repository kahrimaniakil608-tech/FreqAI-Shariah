"""Build a separate set of five paper workers per reviewed quote currency."""
import copy, json, sys
from pathlib import Path
sys.path.insert(0, "strategies")
import screening
screening.CONFIG = Path("config")
from urllib.request import urlopen
try:
    with urlopen("https://api.binance.com/api/v3/exchangeInfo",timeout=30) as response:
        symbols = json.load(response)["symbols"]
    active = {s['baseAsset']+'/'+s['quoteAsset'] for s in symbols
              if s['status']=='TRADING' and s.get('isSpotTradingAllowed') is True}
except Exception:
    sys.exit("Binance Spot nuk u verifikua. Mos përdor konfigurim të vjetër.")
candidates = {r['pair'] for r in json.loads(Path('config/candidates.json').read_text())}
approved = screening.approved()
print("Binance Spot / kandidatë për shqyrtim:", sorted(active & candidates))
print("Miratuar dhe aktivë:", sorted(active & approved))
if approved - active:
    sys.exit("Hiq çiftet joaktive nga miratimet: "+str(sorted(approved-active)))
quotes = sorted({p.split("/")[1] for p in approved & active})
if not quotes:
    sys.exit("Pa miratime të vlefshme. Kontrollo config/reviews.json.")
base = json.loads(Path("compose.yaml").read_text())
services = base["services"]
panel = services["dashboard"]
original = list(services.items())
for quote in quotes:
    if quote == "EUR":
        continue
    for key, template in original:
        if key == "dashboard":
            continue
        name = template["command"][0].splitlines()[0].split()[-1]
        bot = copy.deepcopy(template)
        new = key+"-"+quote.lower()
        bot["environment"]["SCREEN_QUOTE"] = quote
        bot["volumes"][-1] = new+":/freqtrade/user_data"
        services[new] = bot
        base["volumes"][new] = {}
        panel["volumes"].append(f"{new}:/db/{name}-{quote}:ro")
if "EUR" not in quotes:
    for key, _ in original:
        if key != "dashboard":
            del services[key]
Path("compose.manual.yaml").write_text(json.dumps(base,indent=2))
print("Valutat e kontrolluara:", *quotes)
