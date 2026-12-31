"""Read-only candle signals. No exchange credentials or orders."""
import os, json, time, sqlite3
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen
from screening import approved

AI = {"LightGBM", "XGBoost", "CatBoost"}
NAMES = AI | {"Trend", "QLearning"}

def decide(pair, votes, entry, now):
    stamp = int(now // 180) * 180
    current = {n:v for n,v in votes.items() if n in NAMES and v["pair"]==pair
               and v["stamp"] == stamp and v["close"] > 0}
    if not current or len({v["close"] for v in current.values()}) != 1:
        return
    price = next(iter(current.values()))["close"]
    voters = {n for n,v in current.items() if v["sell" if entry else "buy"]}
    consensus = len(voters)>=3 and len(voters & AI)>=2
    currency = pair.split("/")[1]
    title = f"{pair} · Spot · {datetime.fromtimestamp(stamp,timezone.utc):%d.%m %H:%M} UTC"
    reason = ", ".join(sorted(voters))
    if entry:
        if price <= entry*.985:
            reason = "Stop Loss"
        elif price >= entry*1.03:
            reason = "Take Profit"
        elif not consensus:
            return
        return (f"🔴 SELL · Sinjal daljeje manuale\n{title}\n{reason}\n"
                f"Mbyllja {price:.10g} {currency} · {(price/entry-1)*100:+.2f}% nga sinjali\n"
                "Vetëm nëse ke blerë. Pa tarifa, asnjë urdhër real.", None, stamp)
    if consensus:
        return (f"🟢 BUY · Sinjal hyrjeje manuale\n{title}\nReferenca {price:.10g} {currency}\n"
                f"🎯 TP {price*1.03:.10g} (+3%)\n🛑 SL {price*.985:.10g} (−1.5%)\n"
                f"{reason}\nSkenar pa tarifa. Nivelet nuk janë urdhra. Asnjë blerje automatike.",price,stamp)

def monitor(token, chat, root=Path("/db"), state="/state/manual.sqlite"):
    def send(msg):
        data = urlencode(dict(chat_id=chat,text=msg)).encode()
        with urlopen("https://api.telegram.org/bot"+token+"/sendMessage",data,timeout=8) as r:
            if not json.load(r)["ok"]:
                raise ValueError()
        time.sleep(1.1)
    db = sqlite3.connect(state)
    db.execute("CREATE TABLE IF NOT EXISTS signals(pair TEXT PRIMARY KEY,entry REAL,stamp INTEGER)")
    while True:
        allowed = approved()
        if "DELL_PAIRS" in os.environ:
            allowed &= set(os.environ["DELL_PAIRS"].split(","))
        for pair, in db.execute("SELECT pair FROM signals WHERE entry IS NOT NULL").fetchall():
            if pair not in allowed:
                try:
                    send(f"⚠️ {pair} · Miratimi mungon ose ka skaduar. Monitorimi u ndal. Kontrollo manualisht.")
                    db.execute("UPDATE signals SET entry=NULL WHERE pair=?", (pair,))
                    db.commit()
                except Exception:
                    print("Review alert failed",pair)
        for pair in sorted(allowed):
            try:
                old = db.execute("SELECT entry,stamp FROM signals WHERE pair=?", (pair,)).fetchone()
                votes = {}
                for name in NAMES:
                    path = root/(name if pair.endswith("/EUR") else name+"-"+pair.split("/")[1])/(pair.replace("/","-")+".vote")
                    if path.exists():
                        votes[name] = json.loads(path.read_text())
                event = decide(pair,votes,old and old[0],time.time())
                if event and (not old or event[2]>old[1]) and pair in approved():
                    send(event[0])
                    db.execute("INSERT OR REPLACE INTO signals VALUES (?,?,?)",(pair,*event[1:]))
                    db.commit()
            except Exception:
                print("Signal unavailable",pair)
        time.sleep(10)
