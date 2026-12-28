"""Fujitsu 7 days. Run python3 fleet.py install user@pc2 ... user@pc8.
Use Linux systemd user services, SSH key login, Docker Compose v2 on nodes 2-6.
Never run another deployment on the same test. Only EUR dry-run accounts.
"""
import concurrent.futures as futures
import datetime as dt
import html, io, json, os, re, shlex, sqlite3, subprocess, sys, tarfile, time
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode

ROOT=Path(__file__).resolve().parent
STATE=Path.home()/".local/state/freq-seven"
NAMES=["LightGBM","XGBoost","CatBoost","QLearning","Trend"]
WEEK=7*86400
DATA=Path("/freqtrade/user_data")

def save(path,data):
    t=path.with_suffix(".tmp")
    t.write_text(data)
    t.replace(path)

def ssh(host,cmd,data=None,timeout=25):
    return subprocess.run(["ssh","-oBatchMode=yes","-oStrictHostKeyChecking=yes",
        "-oConnectTimeout=6",host,cmd],input=data or b"",capture_output=True,
        timeout=timeout,check=True).stdout

def validate(c):
    if not (c.get("dry_run") is True and c.get("trading_mode")=="spot"
        and c.get("stake_currency")=="EUR" and c.get("dry_run_wallet")==1000
        and c.get("stake_amount")==200 and c["exchange"]["name"]=="binance"
        and not any(c["exchange"].get(k) for k in ("key","secret","password"))
        and c["exchange"]["pair_whitelist"]
        and all(p.endswith("/EUR") for p in c["exchange"]["pair_whitelist"])):
        raise ValueError("Kërkohet simulim Spot EUR pa çelësa")

def guard(start,name,command):
    import screening
    end=start+WEEK
    def fresh():
        lease=Path("/config/lease")
        return lease.exists() and abs(time.time()-lease.stat().st_mtime)<150
    while time.time()<start:
        time.sleep(1)
    while time.time()<end:
        try:
            if not fresh(): raise ValueError("Koordinatori mungon")
            screening.generate(name)
            c=json.loads(screening.OUTPUT.read_text())
            validate(c)
            pairs=set(c["exchange"]["pair_whitelist"])
            p=subprocess.Popen(shlex.split(command))
            try:
                while time.time()<end and p.poll() is None and fresh() and pairs==screening.approved("EUR"):
                    time.sleep(min(3,max(0,end-time.time())))
            finally:
                if p.poll() is None:
                    p.terminate()
                    try: p.wait(15)
                    except subprocess.TimeoutExpired: p.kill(); p.wait()
        except (Exception,SystemExit) as e:
            print("Pauzë",type(e).__name__,flush=True)
        if time.time()<end: time.sleep(20)
    # Keep read-only inspection available after reboot without restarting trading.
    while True: time.sleep(3600)

def snapshot(folder):
    with sqlite3.connect(f"file:{folder}/paper.sqlite?mode=ro",uri=True) as db:
        rows=db.execute("""SELECT is_open,close_profit_abs FROM trades WHERE amount>0
          AND EXISTS (SELECT 1 FROM orders WHERE ft_trade_id=trades.id
          AND ft_order_side='buy' AND filled>0) ORDER BY close_date,id""").fetchall()
    pnl=dd=0.
    peak=1000.
    for opened,gain in rows:
        if not opened:
            pnl+=float(gain)
            peak=max(peak,1000+pnl)
            dd=max(dd,100*(peak-1000-pnl)/peak)
    o=sum(int(x[0]) for x in rows)
    return dict(closed=len(rows)-o,opened=o,pnl=round(pnl,4),dd=round(dd,4),
        pulse=int((folder/"heartbeat").stat().st_mtime),
        votes=[json.loads(v.read_text()) for v in folder.glob("*.vote")])

def compose(name,start):
    key=name.lower()
    svc=json.loads(Path("compose.yaml").read_text())["services"][key]
    command=svc["command"][0].splitlines()[1].removeprefix("exec ")
    svc.update(entrypoint=["python","-u","/fleet.py"],command=["guard",str(start),name,command],
               restart="unless-stopped",logging={"driver":"json-file","options":{"max-size":"8m","max-file":"2"}})
    svc["volumes"].append("./fleet.py:/fleet.py:ro")
    return json.dumps(dict(services={key:svc},volumes={key:{}}))

def parallel(fn,items):
    with futures.ThreadPoolExecutor(7) as pool: return list(pool.map(fn,items))

def install(hosts):
    if len(hosts)!=7 or len(set(hosts))!=7 or any(not re.fullmatch(r"[a-z_][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*",h) for h in hosts):
        sys.exit("Përdor python3 fleet.py install user@pc2 ... user@pc8")
    if (STATE/"run.json").exists(): sys.exit("Testi ekziston. Nuk rifillon automatikisht.")
    import screening
    screening.CONFIG=Path("config")
    pairs=screening.approved("EUR")
    if not pairs: sys.exit("Mungojnë miratimet EUR në config/reviews.json")
    reviews=json.loads(Path("config/reviews.json").read_text())
    finish=dt.datetime.now(dt.timezone.utc).date()+dt.timedelta(days=8)
    if any(r["pair"] in pairs and r["expires"]<finish.isoformat() for r in reviews):
        sys.exit("Kontrollo skadimin e miratimeve për gjithë javën")
    c=json.loads(Path("config/base.json").read_text())
    c["exchange"]["pair_whitelist"]=sorted(pairs)
    validate(c)
    with urlopen("https://api.binance.com/api/v3/exchangeInfo",timeout=25) as r:
        active={s['baseAsset']+'/'+s['quoteAsset'] for s in json.load(r)['symbols']
                if s['status']=='TRADING' and s.get('isSpotTradingAllowed') is True}
    if pairs-active: sys.exit("Çifte joaktive "+str(pairs-active))
    subprocess.run(["systemctl","--user","show-environment"],stdout=subprocess.DEVNULL,check=True)
    subprocess.run(["loginctl","enable-linger"],check=True)
    import secrets
    identity=STATE/"install-id"
    if not identity.exists(): save(identity,secrets.token_hex(16))
    key=identity.read_text().strip()
    if not re.fullmatch("[a-f0-9]{32}",key): raise ValueError("ID")
    def check(h):
        extra="systemctl is-enabled --quiet docker && docker info >/dev/null && docker compose version >/dev/null && " if h in hosts[:5] else ""
        result=ssh(h,f"(test ! -e freq-seven || grep -qx {key} freq-seven/.install-id) && "+extra+"cat /etc/machine-id && date +%s").split()
        if abs(int(result[-1])-time.time())>10: raise ValueError("Sinkronizo orën "+h)
        return result[0]
    if len(set(parallel(check,hosts)+[Path('/etc/machine-id').read_bytes().strip()]))!=8:
        sys.exit("Duhet nga një pajisje me machine-id unik")
    archive=io.BytesIO()
    with tarfile.open(fileobj=archive,mode="w:gz") as tar:
        for path in [Path(x) for x in ("Dockerfile","fleet.py","config/base.json","config/evidence.json","config/reviews.json")]+list(Path("models").glob("*.py"))+list(Path("strategies").glob("*.py")):
            if path.is_symlink(): raise ValueError(path)
            tar.add(path,recursive=False)
    def build(item):
        h,n=item
        ssh(h,f"umask 077; mkdir -p freq-seven && cd freq-seven && echo {key} > .install-id && tar xzf - && chmod 755 config strategies models && chmod 644 fleet.py config/*.json strategies/*.py models/*.py",archive.getvalue())
        ssh(h,"cd freq-seven && cat > compose.yaml && docker compose build",compose(n,0).encode(),1800)
        ssh(h,"cd freq-seven && docker compose run --rm --no-deps --entrypoint python "+n.lower()+" /policy/screening.py "+n,timeout=120)
    parallel(build,zip(hosts,NAMES))
    for h in hosts[5:]: ssh(h,f"mkdir -pm 700 freq-seven && echo {key} > freq-seven/.install-id")
    unit=Path.home()/".config/systemd/user/freq-seven.service"
    unit.parent.mkdir(parents=True,exist_ok=True)
    if any(x in str(ROOT) for x in '"%$\\\n'): sys.exit("Përdor rrugë të thjeshtë")
    unit.write_text(f"""[Unit]
Description=FreqAI EUR paper coordinator
[Service]
ExecStart=/usr/bin/python3 -u "{ROOT}/fleet.py" watch
Restart=on-failure
RestartSec=20
UMask=0077
[Install]
WantedBy=default.target
""")
    start=int(time.time())+120
    save(STATE/"run.json",json.dumps(dict(start=start,hosts=hosts)))
    for args in (["daemon-reload"],["enable","--now",unit.name]):
        subprocess.run(["systemctl","--user",*args],check=True)
    print("Afati UTC",dt.datetime.fromtimestamp(start+WEEK,dt.timezone.utc),STATE)

def read_node(item):
    h,n,start,done=item
    key=n.lower()
    try:
        marker=STATE/(key+".ready")
        if not done:
            rev=Path("config/reviews.json")
            payload=rev.read_bytes() if rev.exists() else b"[]"
            ssh(h,"cd freq-seven/config && cat > rev.tmp && chmod 644 rev.tmp && mv rev.tmp reviews.json && touch lease",payload)
        if not marker.exists() and not done:
            ssh(h,"cd freq-seven && cat > compose.yaml && docker compose up -d --no-build",compose(n,start).encode(),120)
            marker.touch()
        command="cd freq-seven && docker compose exec -T "+key+" python /fleet.py snapshot"
        return json.loads(ssh(h,command))
    except Exception: return None

def report(rows,now,end):
    lines=["FreqAI · 5 × 1 000 EUR virtuale", "Afati UTC "+str(dt.datetime.fromtimestamp(end,dt.timezone.utc)),
           "Kontrolluar UTC "+str(dt.datetime.fromtimestamp(now,dt.timezone.utc)),
           "Rezultati i realizuar · rënia maksimale mbi kapitalin e realizuar"]
    valid=[]
    for n,r in zip(NAMES,rows):
        if r is None:
            lines.append(n+" · pa të dhëna")
            continue
        recent=abs(min(now,end)-r["pulse"])<120
        lines.append(f"{n} · {r['pnl']:+.2f} € · DD {r['dd']:.2f}% · mbyllur {r['closed']} · hapur {r['opened']} · "+("aktiv" if recent and now<end else "ndalur" if recent else "kontrollo ndërprerjet"))
        if recent and r["closed"]: valid.append((n,r))
    for label,metric in [("Fitimi ↓",lambda x:-x[1]["pnl"]),("Rreziku DD ↑",lambda x:x[1]["dd"])]:
        lines.append(label+" · "+(" > ".join(x[0] for x in sorted(valid,key=metric)) or "pa renditje"))
    lines.append("Vetëm me pozita të mbyllura dhe puls të freskët. Pozitat e hapura përjashtohen.")
    return "\n".join(lines)

def backup(item):
    h,data,slot=item
    try:
        ssh(h,f"cd freq-seven && cat > temp && mv temp report-{slot}.txt",data)
        return True
    except Exception: return False

def watch():
    from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
    import threading
    cfg=json.loads((STATE/"run.json").read_text())
    hosts,start=cfg["hosts"],cfg["start"]
    end=start+WEEK
    env={}
    if Path(".env").exists():
        for l in Path(".env").read_text().splitlines():
            k,_,v=l.partition("=")
            if k in ("TG_TOKEN","TG_CHAT"): env[k]=v.strip().strip("'\"")
    def send(msg):
        if not all(env.get(k) for k in ("TG_TOKEN","TG_CHAT")): return True
        try:
            with urlopen("https://api.telegram.org/bot"+env["TG_TOKEN"]+"/sendMessage",
                    urlencode(dict(chat_id=env["TG_CHAT"],text=msg)).encode(),timeout=10) as r:
                return json.load(r)["ok"]
        except Exception:
            print("Telegram dështoi")
            return False
    import screening, manual
    screening.CONFIG=Path("config")
    signals=STATE/"signals.json"
    history=json.loads(signals.read_text()) if signals.exists() else {}
    path=STATE/"report.txt"
    class Panel(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path!="/": return self.send_error(404)
            body=path.read_text() if path.exists() else "Duke u lidhur"
            self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(('<meta name=viewport content="width=device-width"><meta http-equiv=refresh content=30><body style="background:#102336;color:#befeea;font:18px system-ui;white-space:pre-wrap">'+html.escape(body)).encode())
    server=ThreadingHTTPServer(("127.0.0.1",8788),Panel)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    while True:
        if (STATE/"complete").exists(): time.sleep(3600); continue
        now=int(time.time())
        done=now>=end+30
        rows=parallel(read_node,[(h,n,start,done) for h,n in zip(hosts,NAMES)])
        if start<=time.time()<end and env.get("TG_TOKEN") and env.get("TG_CHAT"):
            allowed=screening.approved("EUR")
            for pair in list(history):
                if pair not in allowed:
                    del history[pair]
                    save(signals,json.dumps(history))
            for pair in sorted(allowed):
                votes={n:v for n,r in zip(NAMES,rows) if r for v in r["votes"] if v["pair"]==pair}
                old,stamp=history.get(pair,[None,0])
                event=manual.decide(pair,votes,old,time.time())
                if event and event[2]>stamp and time.time()<end and send("SIMULIM · "+event[0]):
                    history[pair]=event[1:]
                    save(signals,json.dumps(history))
        msg=report(rows,now,end)
        slot=max(0,min(7,(now-start)//86400))
        copies=parallel(backup,[(h,msg.encode(),slot) for h in hosts[5:]])
        msg+="\nKopje raporti "+str(sum(copies))+"/2"
        save(path,msg)
        marker=STATE/f"sent-{slot}"
        if done:
            msg="Përfundimi i 7 ditëve\n"+msg
            save(STATE/"final.txt",msg)
            if not marker.exists() and send(msg): marker.touch()
            if marker.exists() and all(copies) and all(rows): (STATE/"complete").touch()
        elif 0<slot<7 and not marker.exists() and send(msg): marker.touch()
        time.sleep(300 if done else 30)

if __name__=="__main__":
    os.chdir(ROOT)
    sys.path.insert(0,str(ROOT/"strategies"))
    mode=sys.argv[1]
    if mode=="snapshot": print(json.dumps(snapshot(DATA)))
    elif mode=="guard": guard(int(sys.argv[2]),*sys.argv[3:])
    else:
        os.umask(0o077)
        STATE.mkdir(parents=True,exist_ok=True)
        if mode=="install": install(sys.argv[2:])
        elif mode=="watch": watch()
