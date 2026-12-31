# FreqAI Shariah · Sinjale private për tregtim manual

## [Instalim direkt në Windows x64](WINDOWS.md)
Nxirr ZIP-in dhe përdor ` .\install-windows.cmd ` në dosjen e projektit. Pa Docker ose Ubuntu. Lexo [udhëzimet dhe kufizimet për 8 GB](WINDOWS.md) para nisjes.

## Monedhat e mia
Për Dell dhe kontrolluesin e Binance, hap [config/coins.txt](config/coins.txt).
Shkruaj një simbol shtesë në çdo rresht, pa /USDT. Lista shtesë nis me ZIL, SAGA
dhe GALA. Të tria janë në pritje, pa miratim. Për të hequr një shtesë fshi rreshtin.
Simbolet bazë ruhen veçmas te spot-review.json dhe candidates.json.

Nga dosja e projektit përdor `python3 coins.py list` për listën ose
`python3 coins.py add SIMBOLI` për shtesa. Në Windows përdor `py` në vend të
`python3`. Zëvendëso SIMBOLI me kodin e monedhës. Simbolet e dyfishta numërohen
një herë. Rinis kontrolluesin pas ndryshimit. Për Dell përdor `sh dell-start.sh`
pas shqyrtimit. Lista në panel tregon vetëm gjendjen në nisjen e fundit.

Lista shtesë nuk është leje tregtimi. Duhet treg aktiv Spot, evidencë pozitive
e verifikuar për të dy asetet në config/evidence.json dhe miratim i vlefshëm i
çiftit në config/reviews.json. Në mungesë të tyre nuk dërgohen sinjale.
Mos hiq një çift me pozicion të hapur pa kontrolluar më parë pozicionin.

## Dell OptiPlex 3050 Micro · i3-7100T · 8 GB
Profil opsional për Ubuntu Server 64-bit me Docker Engine, Compose v2 dhe Python 3.10+.
Përdor dosjen e projektit. Mos nis profilet e tjera paralelisht. Ky profil ka volume të
veçanta dhe nuk importon pozicione apo sinjale të mëparshme. Mbyll profilin e vjetër
përpara ndërrimit dhe ndiq manualisht çdo pozicion ekzistues.

1. Plotëso lokalisht `config/reviews.json` sipas udhëzimeve më poshtë. Pa miratime të
   vlefshme nisja bllokohet. Mos kopjo miratime të pa verifikuara.
2. Për Telegram vendos TG_TOKEN dhe TG_CHAT në .env privat. Pa to nuk ka mesazhe.
   Mos jep çelësa të bursës. Vetëm simulim Spot, 5 × 1000 USDT virtuale.
3. Nga rrënja e projektit ekzekuto `sh dell-start.sh`. Komanda kontrollon Binance,
   gjeneron konfigurimin, kontrollon importet dhe nis kontejnerët. Paneli lokal
   hapet në http://127.0.0.1:8787 . Për rinisje pas ndezjes duhet Docker aktiv në boot.
   Çaktivizo sleep dhe siguro internet të qëndrueshëm.
4. Kontrollo `docker compose -f compose.dell.yaml ps`, `docker stats --no-stream`
   dhe `docker compose -f compose.dell.yaml logs --tail 60`. Për ndalim përdor
   `docker compose -f compose.dell.yaml down` pa -v. Rinis skriptin pas ndryshimeve
   të miratimeve ose tregjeve. Gabimi gjatë verifikimit nuk ndal automatikisht
   një instalim të mëparshëm. Filtri i votave rikontrollon miratimet gjatë punës.

Lista fillestare për Dell ka 30 baza dhe USDT si kuotë. Vetëm çiftet aktive të miratuara me USDT
marrin pesë strategjitë. EUR dhe USDC si kuota nuk përfshihen. Lista aktive shfaqet
në nisje. Paneli dhe çdo strategji rifillojnë pas daljes së procesit. Kontrolli i
heartbeat shënon kontejnerët e ngecur si unhealthy, pa i rinisur automatikisht.
Kontrollo edhe datat e votave dhe sinjalet, pasi heartbeat nuk provon freskinë e tyre.

Paneli Dell kthen 50 mbylljet e fundit për strategji dhe pozicionet e hapura.
Historiku mbetet në SQLite. Totali përfshin të gjitha mbylljet. Profili kufizon
arenat e alokimit të glibc për të zvogëluar fragmentimin.

Kufijtë e RAM-it janë 3 × 1450 + 2 × 900 + 192 = 6342 MiB, pa sistemin dhe Docker.
Këto janë kufij, jo matje. Tejkalimi mund të shkaktojë rinisje dhe humbje sinjalesh.
Tri modelet përdorin një kyç të përbashkët Linux gjatë train(), një fije për model,
7 ditë histori dhe një zhvendosje veçorish. Rezultatet mund të ndryshojnë nga profili
standard. Ruhet ritrajnimi çdo 12 orë dhe intervali 3 minuta. Vonesat e trajnimit
mund të tejkalojnë intervalin. Për testet lokale pa Docker përdor `python3 test_dell.py`.

## Kontrollues lokal për listën aktuale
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
