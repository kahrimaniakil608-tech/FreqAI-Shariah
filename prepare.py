"""Build a separate set of five paper workers per reviewed quote currency."""
import copy, json, sys
from pathlib import Path
sys.path.insert(0, "strategies")
import screening
screening.CONFIG = Path("config")
quotes = sorted({p.split("/")[1] for p in screening.approved()})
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
