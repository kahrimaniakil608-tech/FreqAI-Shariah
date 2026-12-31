import json, os, sqlite3, threading, time
from contextlib import closing
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen
from urllib.parse import urlencode

NATIVE = os.environ.get("SHARIAH_WINDOWS") == "1"
ROOT = Path(__file__).resolve().parent
DB = ROOT / 'state' if NATIVE else Path('/db')
token, chat = os.getenv("TG_TOKEN"), os.getenv("TG_CHAT")
names = ["LightGBM","XGBoost","CatBoost","QLearning","Trend"]

def snapshot(name, compact=False):
    folder = DB / (name+'-USDT' if NATIVE else name)
    pulse = folder / "heartbeat"
    active = pulse.exists() and time.time()-pulse.stat().st_mtime < 120
    result = dict(name=name, active=active, trades=[], profit=0, available=False)
    try:
        with closing(sqlite3.connect((folder/"paper.sqlite").resolve().as_uri()+"?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT id,pair,open_rate,close_rate,open_date,close_date,
                close_profit_abs,is_open,exit_reason FROM trades WHERE amount > 0
                AND (SELECT count(*) FROM orders WHERE ft_trade_id=trades.id
                AND ft_order_side='buy' AND filled>0)>0 ORDER BY id DESC""")
            if compact:
                # Keep the latest closed trades for the UI, but sum all history.
                import heapq
                recent = []
                for row in rows:
                    if row["is_open"]:
                        result["trades"].append(dict(row))
                    else:
                        result["profit"] += row["close_profit_abs"] or 0
                        key = (row["close_date"] or row["open_date"] or "", row["id"])
                        if len(recent) < 50:
                            heapq.heappush(recent, (key,dict(row)))
                        elif key > recent[0][0]:
                            heapq.heapreplace(recent, (key,dict(row)))
                result["trades"].extend(t for _, t in recent)
            else:
                result["trades"] = list(map(dict,rows))
                result["profit"] = sum(t["close_profit_abs"] or 0 for t in result["trades"] if not t["is_open"])
            result["available"] = True
    except sqlite3.Error:
        pass
    return result

def notify():
    with sqlite3.connect("/state/alerts.db") as db:
        db.execute("CREATE TABLE IF NOT EXISTS sent(k TEXT PRIMARY KEY)")
        while True:
            for name in names:
                events = []
                for t in snapshot(name)["trades"]:
                    events.append((t["open_date"],"BUY",t["open_rate"],t))
                    if t["close_date"] and not t["is_open"]:
                        events.append((t["close_date"],"SELL",t["close_rate"],t))
                for stamp,side,rate,t in sorted(events,key=lambda e:e[0]):
                    key = f"{name}/{t['id']}/{stamp}/{side}"
                    if db.execute("SELECT 1 FROM sent WHERE k=?", (key,)).fetchone():
                        continue
                    msg = f"SIMULIM • {side} {t['pair']} @ {rate} EUR\n{name} · {stamp} UTC"
                    if side == "SELL":
                        msg += f"\n{t['exit_reason']} · {t['close_profit_abs'] or 0:+.2f} EUR"
                    try:
                        with urlopen(f"https://api.telegram.org/bot{token}/sendMessage",
                                     urlencode(dict(chat_id=chat,text=msg)).encode(),timeout=8) as r:
                            if not json.load(r)["ok"]:
                                raise ValueError()
                    except Exception:
                        print("Telegram: dërgimi dështoi")
                        break
                    db.execute("INSERT INTO sent VALUES (?)",(key,))
                    db.commit()
                    time.sleep(1)
            time.sleep(12)

class Panel(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api":
            data = json.dumps([snapshot(n, compact="DELL_PAIRS" in os.environ) for n in names]).encode()
            mime = "application/json"
        elif self.path == "/":
            data = ((ROOT / "index.html").read_text(encoding="utf-8").replace("€","USDT").encode()
                    if NATIVE else Path("/index.html").read_bytes())
            mime = "text/html; charset=utf-8"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type",mime)
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(data)

if token and chat:
    if os.getenv("MANUAL_SIGNALS") == "1":
        from manual import monitor
        notify = (lambda: monitor(token, chat, DB, str(DB / "manual.sqlite"))) if NATIVE else (lambda: monitor(token,chat))
    threading.Thread(target=notify,daemon=True).start()
server = ThreadingHTTPServer(("127.0.0.1" if NATIVE else "0.0.0.0",8787),Panel)
server.serve_forever()
