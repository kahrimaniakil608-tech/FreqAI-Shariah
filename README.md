# FreqAI Shariah | Laborator simulimi
Vetëm Binance Spot EUR, pa çelësa burse. Projekt eksperimental pa certifikim fetar. Modeli nuk jep fetva. Asnjë çift i miratuar paraprakisht. Nuk është provuar në Docker ose në treg real.

## Nisja në Windows x64
1. Instalo Docker Desktop me Linux containers. Shkarko Code → Download ZIP dhe shpaketoje. Hap PowerShell në dosjen me compose.yaml.
2. Kopjo config/reviews.example.json si config/reviews.json. Mbaje privat. Vendos një objekt për çdo çift, pa dublime. Me specialist të financave islame dokumento aktivitetin dhe përdorimin e tokenit, interesin, pasigurinë e tepërt, pronësinë dhe tërheqjen, konfliktet mes burimeve dhe kushtet konkrete të Binance Spot EUR. Mos transfero miratimin nga një bursë tjetër. Plotëso burimin HTTPS, shqyrtuesin, arsyen dhe datat YYYY-MM-DD UTC. Vetëm pas konfirmimit vendos decision në approved dhe kriteret e konfirmuara në true. Filtri kontrollon fushat, jo autenticitetin e dëshmive. Pa listë të vlefshme botët ndalojnë.
3. Opsionale për Telegram, krijo bot privat te @BotFather, shtyp Start dhe dërgoji një mesazh. Merr message.chat.id lokalisht me metodën getUpdates të Telegram Bot API për botin tënd të ri. Kopjo .env.example si .env dhe plotëso TG_TOKEN dhe TG_CHAT. Mos i publiko. Mos ripërdor një bot me webhook aktiv.
4. Ekzekuto docker compose up -d --build dhe shiko docker compose logs -f. Hap http://127.0.0.1:8787 në PC. Paneli nuk ka login, mbaje lokal. Për ndalim përdor docker compose down pa -v që të ruash historikun. Pas ndryshimit të .env përdor docker compose up -d.
5. Për revokim vendos decision në revoked gjatë punës. Kontrolli para hyrjes bllokon hyrjet e reja dhe custom_exit sinjalizon daljen nga pozicionet e hapura. Kontrollo urdhrat në pritje dhe prit mbylljen para rinisjes. Skedari i pavlefshëm mund të shkaktojë dalje për të gjitha pozicionet. Për shtime rinis botët.

## Metoda
Pesë llogari të ndara nga 1000 EUR virtuale, 200 EUR për pozicion, maksimumi tre për llogari. LightGBM, XGBoost dhe CatBoost përdorin FreqAI me 15 ditë trajnim, ritrajnim pas 12 orësh dhe prag hyrjeje 1% në parashikimin mesatar. QLearning është algoritëm tabelor i personalizuar në Freqtrade, me gjendje sipas momentumit, kosto 0.1% për ndryshim, i rillogaritur mbi dritaren e qirinjve. Trend krahason EMA20/80. Dy të fundit nuk përdorin FreqAI. Parametrat janë eksperimentalë. Mos përdor listën e sotme si miratim historik.

Paneli tregon aktivitetin e ciklit, jo garanci për trajnim. Fitimi përfshin vetëm pozicione të mbyllura. Telegram dërgon BUY/SELL të simuluara nga databaza çdo rreth 12 sekonda pas ekzekutimit, jo rekomandime paraprake. Aktivizimi i vonuar mund të dërgojë edhe historikun. Dështimet riprovohen dhe mund të ketë dublime. Nuk ka afat automatik ndalimi.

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
Prova përdor të dhëna sintetike dhe dosje të përkohshme. Kontrollon ngarkimin e strategjive, trajnimin dhe parashikimin bazë, refuzimet, revokimin, leximin SQLite dhe njoftimet e imituara. Nuk mat fitime ose lidhjen me bursën.
