# ContentCreation

**Kabinengeflüster** (@kabinen.gefluester): anonymer Fußball-Meme-Kanal für YouTube Shorts und Instagram Reels.

Das Programm `shortsbot` erledigt die Arbeit, die sich wiederholt:

1. **Rendern:** Aus einer Meme-Idee in `memes/ideas.yaml` entsteht ein fertiges Video im Format 9:16 (1080 × 1920). Es hat eine große Meme-Textbox, lizenzfreie Hintergrund-Clips von Pexels und optional deinen Kanalnamen als Wasserzeichen.
2. **Freigeben:** Du siehst dir die Videos auf einer Vorschauseite an und gibst sie mit einem Befehl frei. Das dauert ein paar Minuten pro Woche und schützt den Kanal vor den Regeln gegen massenhaft produzierte KI-Inhalte.
3. **Posten:** Freigegebene Videos gehen automatisch als Short auf YouTube und als Reel auf Instagram.
4. **Auswerten:** Abonnenten, Follower, Aufrufe pro Video und (sobald freigeschaltet) YouTube-Einnahmen landen in einem Dashboard.

Alles nutzt nur kostenlose Dienste und Schnittstellen.

## Installation

Du brauchst Python 3.10 oder neuer und ffmpeg.

- **Windows:** Python von python.org installieren (Haken bei "Add to PATH" setzen), ffmpeg mit `winget install ffmpeg`.
- **macOS:** `brew install python ffmpeg`.

Dann im Projektordner:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # Windows: copy .env.example .env
```

Danach `.env` öffnen und die Zugangsdaten eintragen (siehe unten). Die Datei `.env` wird nie zu GitHub hochgeladen.

## Täglicher Ablauf

```bash
python -m shortsbot list                               # alle Ideen und ihr Status
python -m shortsbot render                             # neue Ideen als Video erzeugen (mit @kabinen.gefluester)
#   -> output/review.html im Browser öffnen und Videos ansehen
python -m shortsbot approve kreisliga-joker tippspiel  # einzelne freigeben (oder: approve --all)
python -m shortsbot publish                            # 1 freigegebenes Video posten (--limit 2 für mehr)
python -m shortsbot stats                              # Zahlen abrufen -> output/dashboard.html
```

Neue Meme-Ideen schreibt Claude im Projekt direkt in `memes/ideas.yaml`. Du kannst sie dort auch selbst ergänzen.

Zum Ausprobieren ohne Zugangsdaten: `python -m shortsbot render --no-clips` erzeugt Videos mit Farbverlauf statt Clips.

## Zugangsdaten einrichten (einmalig, kostenlos)

### Pexels (Hintergrund-Clips)

1. Kostenloses Konto auf pexels.com anlegen und unter pexels.com/api einen API-Key anfordern.
2. Key in `.env` bei `PEXELS_API_KEY` eintragen.

Clips werden in `cache/clips` gespeichert und nicht doppelt geladen.

### YouTube

1. In der Google Cloud Console (console.cloud.google.com) mit dem Kanal-Google-Konto ein neues Projekt anlegen.
2. Unter "APIs & Dienste" die **YouTube Data API v3** und die **YouTube Analytics API** aktivieren.
3. "OAuth-Zustimmungsbildschirm" einrichten: Typ "Extern", Status "Testen", dich selbst als Testnutzer eintragen.
4. Unter "Anmeldedaten" eine **OAuth-Client-ID** vom Typ "Desktop-App" erstellen, als JSON herunterladen und als `client_secret.json` in den Projektordner legen.
5. Beim ersten `publish` oder `stats` öffnet sich der Browser zur Anmeldung. Danach liegt der Zugang in `token_youtube.json`.

**Wichtig:** Google stellt Videos aus nicht geprüften API-Projekten nur als **privat** ein. Damit Uploads öffentlich sein dürfen, muss das Projekt einmal über das kostenlose "YouTube API Services Audit"-Formular geprüft werden. Bis dahin kannst du YouTube-Videos von Hand hochladen (`publish --skip-youtube` postet dann nur auf Instagram) oder privat hochladen lassen und testen.

### Instagram

Voraussetzung: Der Kanal-Account ist in der Instagram-App auf **Creator** oder **Business** umgestellt.

1. Auf developers.facebook.com eine App vom Typ "Business" anlegen (kostenlos).
2. Das Produkt **Instagram** hinzufügen und "API-Einrichtung mit Instagram-Login" wählen.
3. Deinen Instagram-Account verknüpfen und einen Access-Token erzeugen, mit den Berechtigungen `instagram_business_basic`, `instagram_business_content_publish` und `instagram_business_manage_insights`.
4. Token bei `INSTAGRAM_ACCESS_TOKEN` und die angezeigte Konto-ID bei `INSTAGRAM_USER_ID` in `.env` eintragen.

Der Token läuft nach 60 Tagen ab und muss dann erneuert werden. Solange die App im Entwicklungsmodus ist und nur dein eigener Account sie nutzt, ist keine App-Prüfung durch Meta nötig.

## Regeln, damit der Kanal sicher bleibt

- **Keine Spielszenen aus TV-Übertragungen** (Bundesliga, Champions League, WM). Sie werden automatisch erkannt, und die Einnahmen gehen an den Rechteinhaber oder das Video wird gesperrt.
- **Keine realistischen KI-Bilder echter Spieler.**
- **Musik:** Die Videos haben eine stille Tonspur. Trend-Sounds sind nur über die Musikbibliothek in der App lizenziert, über die Schnittstelle geht das nicht. Wer Musik will, lädt das Video selbst hoch oder ergänzt sie später in der App.
- Neue Ideen immer kurz ansehen, bevor du sie freigibst.

## Aufbau

| Datei | Aufgabe |
| --- | --- |
| `memes/ideas.yaml` | Meme-Ideen: Text, Clip-Suchbegriff, Dauer, Caption, Hashtags |
| `shortsbot/render.py` | Video-Erzeugung mit Pillow und ffmpeg |
| `shortsbot/clips.py` | Pexels-Clips suchen, laden und zwischenspeichern |
| `shortsbot/queue.py` | Status je Video (gerendert, freigegeben, veröffentlicht) in `data/queue.json` |
| `shortsbot/review.py` | Vorschauseite `output/review.html` |
| `shortsbot/youtube.py` | Upload und Kennzahlen über die YouTube-Schnittstellen |
| `shortsbot/instagram.py` | Reel-Upload und Insights über die Instagram-Schnittstelle |
| `shortsbot/stats.py`, `dashboard.py` | Kennzahlen sammeln und `output/dashboard.html` bauen |

Tests: `python -m pytest`
