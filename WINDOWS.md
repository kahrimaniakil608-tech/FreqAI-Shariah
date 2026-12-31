# FreqAI Shariah në Windows x64

Windows lokal me përditësime sigurie, internet dhe së paku 15 GB të lirë për instalim.
Për punë të vazhdueshme lër më shumë hapësirë për historikun. Në një kompjuter me
dokumente të rëndësishme ruaj një kopje rezervë të verifikuar jashtë pajisjes.
Windows 10 1903 nuk merr më përditësime sigurie. Përditëso sistemin përpara përdorimit.
Nuk kërkohet Docker, WSL, Ubuntu, Python paraprak ose ekzekutim si administrator.

1. Shkarko ZIP-in nga GitHub, zgjidh **Extract All** dhe hape dosjen ku ndodhet
   **install-windows.cmd**. Në shiritin e adresës të File Explorer shkruaj **cmd** dhe shtyp Enter.
2. Ekzekuto një komandë në terminalin e zakonshëm 64-bit.

```powershell
.\install-windows.cmd
```

Komanda kontrollon Windows-in dhe diskun. Në një version të vjetër shfaqet
paralajmërim. Zgjidh N për të ndaluar. Shkarkon uv të verifikuar me SHA-256 nga
PyPI, Python 3.12 lokal dhe paketa binare nga PyPI. Nuk ndryshon PATH-in e sistemit,
politikat e PowerShell, ndarjet e diskut, firewall-in ose nisjen automatike.
Instalimi vendos programin në %LOCALAPPDATA%\FreqAI-Shariah. Nuk është një sandbox.
Proceset kanë lejet e përdoruesit. Windows dhe mjetet e instalimit mund të shkruajnë
skedarë të përkohshëm. Nëse dosja ekziston, instalimi ndalet. Në rast dështimi ruaj
mesazhin e gabimit. Mos fshi dosje ekzistuese. Për riprovim riemërto vetëm dosjen e
krijuar nga kjo tentativë, pasi ta kesh kontrolluar. Mos çaktivizo antivirusin.

## Pas instalimit

Shtyp Win+R dhe hap `%LOCALAPPDATA%\FreqAI-Shariah`. Të gjitha rrugët më poshtë
janë brenda kësaj dosjeje. Mos i ruaj këto të dhëna në kopjen publike të kodit.

- Listën shtesë e gjen te `config\coins.txt`. Një simbol në rresht.
- Instalimi nuk sjell miratime apo fjalëkalime. Përdor `config\reviews.example.json`
  si format për `config\reviews.json`. Vendos vetëm shqyrtime reale të vlefshme me
  evidencën përkatëse te `config\evidence.json`. Pa çift të miratuar Spot me USDT,
  programi ndalon përpara lidhjes me Binance. Mos shpik miratime për ta nisur.
- Për Telegram plotëso lokalisht skedarin `.env` me TG_TOKEN dhe TG_CHAT.
  Pa këto vlera paneli punon pa njoftime. Nuk duhen çelësa të Binance.
- Kliko dy herë **Start.cmd**. Paneli hapet manualisht në http://127.0.0.1:8787 .
  Vetëm simulim. Pesë strategjitë ndajnë kyçin e trajnimit. Baza, modelet dhe votat
  shkruhen në `state`. Mbaj terminalin hapur. Ctrl+C ndalon proceset.
- Windows nuk zbaton kufijtë e RAM-it të Docker. Me 8 GB, pesë proceset mund
  ta ngadalësojnë kompjuterin. Shiko Memory te Task Manager. Mos e lër pa mbikëqyrje
  para verifikimit. Në sleep ose pas rindezjes sinjalet ndalen. Nis sërish Start.cmd.
- Nëse del gabim për DLL, kontrollo paketën Microsoft Visual C++ x64 te Microsoft.
  Instaluesi nuk ndryshon vetë komponentët e sistemit.
