# FreqAI Shariah · Sinjale private për tregtim manual
## Kontrollues lokal për 28 asete
Në kompjuterin tënd me Python 3.10+, nga dosja e projektit përdor `py check28.py --watch` (Windows). Pa llogari, shfaq çiftet Spot EUR/USDC/USDT, edhe kur aseti është valuta kuotuese. UNKNOWN = tërheqja nuk u verifikua.
Vetëm për pronarin e një llogarie të pranueshme, në pajisjen e tij private, `py check28.py --private --watch` kërkon çelës HMAC vetëm me Enable Reading në terminal. Mos vendos çelësa në kompjuter të huaj, Docker, chat, GitHub ose .env. Nuk ruan kredenciale në skedar. Kërkesa e llogarisë mund të kthejë bilance në memorien e procesit. Raporti mban vetëm lejet e llogarisë, çiftet dhe rrjetet me tarifë/minimum në ~/.freqai-local/. Mbroje si raport privat.
Përsëritje çdo 15 minuta, Ctrl+C ndalon. Pa --watch kryhet vetëm një herë. Në gabim procesi ndalet, kontrollo kohën UTC. ENABLED = llogaria dhe të paktën një rrjet lejojnë tërheqje sipas API në atë çast. BLOCKED = kushti nuk plotësohet. Nuk bëhet transaksion, verifikim adrese, prove e bilancit të mjaftueshëm, posedimit ose vlerësim fetar. Raporti është i pavarur nga sinjalet dhe nuk shkruan miratime.

Asnjë urdhër real. Nuk ka lidhje me llogarinë Binance. Nuk ka miratime të paracaktuara ose certifikim fetar. Modelet nuk e dinë çmimin më të mirë të ardhshëm.

1. Në dosjen e projektit krijo config/reviews.json nga shembulli. Për çdo çift aktiv në Binance Spot duhen prova të veçanta për të dy asetet dhe kushtet e këmbimit. Për një çift me USD përdor scope “Binance Spot USD”, sipas të njëjtit model për valutat e tjera. Gjatë përgatitjes kontrollo listimin dhe likuiditetin. Nuk ka miratim automatik të stablecoins. Përdor kapital dhe madhësi urdhri virtual të përshtatshme për njësinë e kuotimit nëse analizon edhe performancën.
   Plotëso vetëm pas shqyrtimit nga specialisti i financave islame. Shëno reviewer, reason, source HTTPS, reviewed dhe expires në format YYYY-MM-DD UTC. Vetëm decision "approved" me të gjashtë kriteret true lejohet. Autenticiteti i burimeve nuk kontrollohet automatikisht.
2. Krijo .env privatisht me TG_TOKEN dhe TG_CHAT. Sekretet GitHub nuk kopjohen në PC. Për sinjale mos përdor të njëjtin bot në shumë instalime.
3. Me Python 3 dhe Docker Desktop në dosjen e projektit ekzekuto:
```
python prepare.py
docker compose -f compose.manual.yaml up -d --build --remove-orphans
```
Riekzekuto të dy komandat dhe shto --force-recreate pas ndryshimeve të listës. Kontrollo log-et për çifte të pambështetura. Çdo valutë shton pesë procese. Paneli lokal pasqyron vetëm llogaritë virtuale EUR. Në konfigurimin bazë pa prepare.py përpunohen vetëm çiftet EUR.
4. Sinjalet përdorin mbylljet 3-minutëshe, pavarësisht kufijve të portofolit virtual. Kërkohen 3 nga 5 vota duke përfshirë 2 modele FreqAI. Pas BUY ruhet çmimi referencë, jo një blerje personale. SELL vjen me konsensus daljeje ose mbyllje në/përtej +3% apo −1.5%. Këta janë pragje eksperimentale, jo kthime të parashikuara ose mbrojtje nga humbja. Pa të dhëna të freskëta nuk ka alarm. Ndalja e PC-së ndal monitorimin. Pas revokimit kontrollo vetë pozicionin. Vetëm një marrës, pa publikim në komunitet.

## Evidenca e aseteve
config/evidence.json përmban 41 asete historike nga tabela e rivlerësimeve SRB dhe lista SC Malaysia. 33 kanë vlerësim pozitiv nga të paktën njëri burim pa kundërshtim në këto dy tabela. Kjo nuk përjashton mospajtime të tjera. SC_MY mbulon bursat e rregulluara në Malajzi. Datat assessment janë të vlerësimit fillestar SRB. Për DOT kontrollo veçmas kushtet për crowdloans. Mos barazo automatikisht MATIC me POL ose simbolet e vjetra me asete të reja.

config/candidates.json është listë pune me çifte të raportuara nga CoinPaprika (EUR, USDT dhe USDC). config/spot-review.json mbulon të 33 asetet. prepare.py kërkon statusin TRADING dhe Spot aktiv nga Binance para gjenerimit. Ky kontroll nuk konfirmon kufizimet e llogarisë ose pronësinë. Mos përdor konfigurim të vjetër nëse dështon. Kopjo vetëm çiftet e verifikuara në config/reviews.json. Vlerësimi pozitiv për aset nuk aktivizon asnjë sinjal. Filtri kërkon vlerësim pozitiv për të dy kriptoasetet, pastaj miratim të dokumentuar për çiftin. Në rast konflikti, pezullo menjëherë miratimin. Evidenca është statike, rishiko burimet përpara përdorimit.

## Simulimi në sfond
## Metoda
Pesë llogari të ndara nga 1000 EUR virtuale, 200 EUR për pozicion, maksimumi tre për llogari. LightGBM, XGBoost dhe CatBoost përdorin FreqAI me 15 ditë trajnim, ritrajnim pas 12 orësh dhe prag hyrjeje 1% në parashikimin mesatar. QLearning është algoritëm tabelor i personalizuar në Freqtrade, me gjendje sipas momentumit, kosto 0.1% për ndryshim, i rillogaritur mbi dritaren e qirinjve. Trend krahason EMA20/80. Dy të fundit nuk përdorin FreqAI. Parametrat janë eksperimentalë. Mos përdor listën e sotme si miratim historik.

Paneli tregon aktivitetin e ciklit, jo garanci për trajnim. Fitimi përfshin vetëm pozicione të mbyllura. Nuk ka afat automatik ndalimi.

## Burimi
GPL-3.0, shih LICENSE. Përshtatur nga [Freqtrade 2026.11](https://github.com/freqtrade/freqtrade/tree/5defb92b6064de80c19c197f7d7668015118f4ba), freqtrade/templates/FreqaiExampleStrategy.py dhe config_examples/config_freqai.example.json. U hoqën short dhe futures dhe u shtua kontrolli i miratimeve. Imazhi stable_freqai ndryshon me kohën. Kontrolloni përputhshmërinë para përditësimeve.

## Prova pa Binance dhe pa sekrete
Në dosjen e projektit, në PowerShell me Docker Desktop:
```powershell
docker compose config -q
docker build -t paper-check .
docker run --rm --network none -e LOKY_MAX_CPU_COUNT=2 -e OMP_NUM_THREADS=2 -v "${PWD}:/check:ro" -w /check --entrypoint python paper-check smoke.py
docker run --rm --network none -v "${PWD}:/check:ro" -w /check python:3.12-slim python panel_smoke.py
```
Prova përdor të dhëna sintetike dhe dosje të përkohshme. Kontrollon ngarkimin e strategjive, trajnimin dhe parashikimin bazë, refuzimet, revokimin, leximin SQLite dhe njoftimet e vjetra të imituara. Nuk mat fitime ose lidhjen me bursën.
