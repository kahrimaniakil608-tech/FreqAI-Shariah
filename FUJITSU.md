# Test virtual EUR për tetë Fujitsu

Përdor Ubuntu Server 24.04 LTS x86-64 me systemd, orë të sinkronizuar dhe adresë të rezervuar DHCP për çdo pajisje. Lidhi të tetë kompjuterët dhe ruterin në një switch gigabit me të paktën 9 porta, p.sh. 16. Telefoni lidhet në Wi-Fi të të njëjtit ruter. Mos hap porta në internet.

| IP shembull | Roli |
|---|---|
| 192.168.1.101 | Koordinatori, paneli dhe Telegrami |
| .102 / .103 / .104 | LightGBM / XGBoost / CatBoost |
| .105 / .106 | QLearning / Trend |
| .107 / .108 | Dy kopje të raporteve ditore |

## Përgatitja një herë

Përdor llogarinë tënde Linux në vend të ora. Aktivizo rikthimin pas ndërprerjes së energjisë në BIOS (Restore AC Power Loss → Power On) dhe çaktivizo gjumin automatik. Mos nis compose.yaml ose Seven.sh paralelisht me këtë test.

Në të tetë kompjuterët instalo SSH dhe Python.

    sudo apt update && sudo apt install -y openssh-server python3 && sudo systemctl enable --now ssh

Vetëm në 2–6, në një instalim të ri të Ubuntu me paketat e distribucionit, instalo Docker me Compose v2.

    sudo apt install -y docker.io docker-compose-v2 && sudo systemctl enable --now docker && sudo usermod -aG docker "$USER"

Grupi docker jep privilegje të nivelit root. Përdor vetëm llogari të besuara. Hyr përsëri dhe kontrollo docker info dhe docker compose version. Lejo lidhjen HTTPS me Binance dhe shkarkimin e imazheve. Nëse Docker është instaluar tashmë me Compose v2, ruaje instalimin.

Në PC 1 përdor dosjen e projektit të shkarkuar nga GitHub. Mos përdor sudo për fleet.py. Konfiguro SSH me çelës individual për këtë rrjet privat. Nëse ke çelës ekzistues të përshtatshëm mos e mbishkruaj. Për rinisje pa ndërhyrje shërbimi duhet të ketë qasje te çelësi edhe pa agjent interaktiv. Verifiko shenjat e çelësave të hosteve në secilin PC përpara pranimit.

    ssh-keygen -t ed25519
    for i in {102..108}; do ssh-copy-id ora@192.168.1.$i; done
    for i in {102..108}; do ssh -o BatchMode=yes ora@192.168.1.$i hostname; done
    sudo loginctl enable-linger "$USER"

Plotëso config/reviews.json sipas README vetëm me miratime reale të dokumentuara EUR të vlefshme për gjithë javën. Evidenca e projektit nuk mjafton vetë. Dokumentet e shqyrtimit kopjohen në 2–6. Mbaji këta kompjuterë privatë. Mos përdor çelësa Binance. Mos ndrysho çiftet gjatë provës. Heqja e një miratimi sinkronizohet në ciklin vijues kur rrjeti punon. Pas rreth 150 sekondave pa rifreskim punëtori nis ndalimin e procesit.

Për mesazhe private në Telegram vendos TG_TOKEN dhe TG_CHAT në .env në PC 1, nga një rresht KEY=value dhe ekzekuto chmod 600 .env. Përdor një bot të veçantë dhe nis bisedën me të. Pa këto vlera raportet mbeten lokale. Mos publiko .env ose reviews.json.

## Nisja me një komandë në PC 1

    python3 fleet.py install ora@192.168.1.102 ora@192.168.1.103 ora@192.168.1.104 ora@192.168.1.105 ora@192.168.1.106 ora@192.168.1.107 ora@192.168.1.108

Përdor adresat reale sipas rendit. Instaluesi ndërton imazhet, verifikon konfigurimin dhe cakton nisjen dy minuta më vonë. Afati është 168 orë kalendarike, përfshirë ndërprerjet dhe trajnimin. Nuk verifikon paraprakisht trajnimin e suksesshëm. Çdo robot ka 1 000 EUR virtuale. Konsensusi manual 3/5 mbetet i ndarë nga llogaritë virtuale.

## Kontrolli dhe telefoni

    systemctl --user status freq-seven
    journalctl --user -u freq-seven -n 40
    cat ~/.local/state/freq-seven/report.txt
    ssh ora@192.168.1.102 'cd freq-seven && docker compose logs --tail 40'

Kontrollo log-et e secilit nga 2–6 për trajnim, gabime dhe të dhëna. Pulsi tregon aktivitetin e ciklit. Paneli në PC 1 hapet në http://127.0.0.1:8788. Në Android përdor klient SSH me local port forwarding, p.sh. në Termux me openssh, dhe lëre lidhjen hapur.

    ssh -N -L 8788:127.0.0.1:8788 ora@192.168.1.101

Hape të njëjtën adresë lokale në shfletuesin e telefonit. Paneli përditësohet çdo 30 sekonda. Raporti përfundimtar ruhet te ~/.local/state/freq-seven/final.txt. Kopjet në ~/freq-seven/report-7.txt në PC 7 dhe 8 janë raporte, jo databaza dhe as rezervë automatike e koordinatorit. Telegrami dërgon raportet ditore dhe përfundimin nëse është konfiguruar. Nëse një punëtor mungon raporti fillestar mund të jetë i pjesshëm. Kontrollo skedarin e fundit pas rikthimit.

Renditjet përdorin fitimin e realizuar dhe rënien maksimale nga kulmi i kapitalit pas mbylljeve. Nuk llogariten luhatjet e pozicioneve të hapura. Ato nuk mbyllen me forcë në fund. Krahaso vetëm periudha me mbulim të ngjashëm.

## Ndalimi

    systemctl --user stop freq-seven
    for i in {102..106}; do ssh ora@192.168.1.$i 'cd freq-seven && docker compose stop'; done

Pas javës ndalet tregtimi virtual. Proceset mbikëqyrëse qëndrojnë për lexim të raportit. Për fikje të plotë përdor komandat e ndalimit dhe systemctl --user disable freq-seven. Mos fshi volumet. Për rikthim brenda afatit përdor docker compose start në dosjen freq-seven të secilit punëtor dhe systemctl --user start freq-seven në PC 1. Skadimi mbetet i njëjtë.
