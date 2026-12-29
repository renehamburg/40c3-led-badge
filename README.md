# 40C3 LED-Badge

Nerdige Animationen und Sprueche fuer das FOSSASIA LED-Namensschilder mit 44x11 Pixeln: im Browser aussuchen,
als Vorschau ansehen, bis zu 8 Slots belegen und per USB oder Bluetooth uebertragen.

![Demo](docs/demo.gif)

> **Hinweis:** Dieses Projekt ist mit Hilfe von KI "schnell" am Abend des 28.12.2026 entstanden,
> weil mir die urspruengliche Software fuer den #40C3 nicht gereicht hat. Mehr als ein LED-Badge,
> das sich mit Grafiken bestuecken laesst, sollte man nicht erwarten: kein Support, keine Garantie,
> nur auf einem Badge (macOS) getestet.

## Was drin ist

| Rubrik | Anzahl | Beispiele |
|---|---|---|
| Animationen | 38 | Fairydust-Rakete, Matrix-Regen, Game of Life, Punktefresser, Regel 30 |
| Text & Symbole | 33 | `sudo rm -rf`, `HACK THE PLANET`, `BE EXCELLENT`, `0x40C3` |
| Buero | 30 | Social Battery, streikender Drucker, `YOU ARE MUTED`, `FEIERABEND` |
| Fuer Apple-Fans | 10 | Warte-Ball, Befehlstaste, `IT JUST WORKS`, `DONGLE LIFE` |
| Geburtstag | 14 | Torte, Kerzen auspusten, Anstossen, `HAPPY BIRTHDAY`, `ALLES GUTE` |

Dazu kommt eigener Text (z.B. dein Nickname) als Laufschrift.

## Voraussetzungen

- Ein Badge, das sich am USB als `0416:5020` meldet (getestet mit einem CH583-Modell)
- Ein USB-**Datenkabel** (reine Ladekabel funktionieren nicht) oder ein Badge mit Bluetooth
- Linux oder macOS mit Python 3.8 oder neuer
- Debian/Ubuntu: `sudo apt install python3 python3-venv libusb-1.0-0`

Getestet ist bisher macOS. Die Linux-Schritte sind vorbereitet, aber noch nicht auf einem Linux-Rechner gelaufen.

## Schnellstart

    git clone <dieses-repo> 40c3-badge
    cd 40c3-badge
    ./start.sh

Der erste Start braucht Internet: `start.sh` laedt das Upload-Tool von FOSSASIA nach `vendor/badge`
(wird nicht mit diesem Repo ausgeliefert), legt `.venv` an und installiert Pillow,
`bleak` (Bluetooth) sowie die USB-Bibliothek (Linux: `pyusb`, macOS: `hidapi`). Danach laeuft alles offline.
Die Oberflaeche oeffnet sich unter <http://127.0.0.1:8040> und ist nur vom eigenen Rechner erreichbar.

### Linux: USB-Rechte (einmalig)

    ./install-udev.sh

Fragt nach dem sudo-Passwort und erlaubt allen lokalen Benutzern den Zugriff auf genau dieses Geraet.
Danach das Badge ab- und wieder anstecken.

## Als App bauen (ohne Installation)

    ./build.sh

Auf dem Mac entsteht `dist/40C3-Badge.app` zum Doppelklicken, Python und alle Bibliotheken stecken darin.
Beendet wird sie ueber **App beenden** oder das Dock-Symbol. Eigene Designs liegen in `mydesigns.json` neben der App.
Das Ergebnis laeuft nur auf der Art von Rechner, auf der gebaut wurde (z.B. Mac mit Apple-Chip).
Hilfsdateien liegen beim Bauen in `.build` und werden danach geloescht. Unter Linux ist der Bau nicht getestet.
Die gebaute App enthaelt das FOSSASIA-Tool: beim Weitergeben gilt fuer sie die GPL-2.0.

## Bedienung

1. Design anklicken: Es landet im naechsten freien Slot.
2. Je Slot **Tempo** (1-8) und bei Karten und Text den **Effekt** waehlen. **Rahmen** laesst Punkte am Rand
   entlanglaufen (er liegt ueber den aeussersten Pixeln), **Blinken** laesst den ganzen Slot blinken.
3. Mit den Pfeilen umsortieren, mit `x` entfernen.
4. **Per USB uebertragen** klicken.
5. Kabel ziehen und die kleine Taste am Badge druecken, bis kurz `M1-8` erscheint.

Die Auswahl merkt sich der Browser. Die Speicheranzeige zeigt, wie voll das Badge wird:
Animationen brauchen viel Platz (6 Einheiten je Bild, insgesamt 738), Karten und Text wenig.

### Bluetooth

1. USB-Kabel abziehen und die kleine Taste am Badge druecken, bis das Bluetooth-Zeichen erscheint.
2. **Badge suchen** klicken und beim ersten Mal den Zugriff erlauben.
3. Das eigene Badge auswaehlen. Viele heissen gleich (`LSLED`): Am besten das Badge direkt neben den Rechner halten
   und das staerkste Signal nehmen, sonst landet das Design auf einem fremden Badge.
4. **Per Bluetooth uebertragen** klicken. Ein volles Badge dauert ein bis zwei Minuten.

## Fehlerhilfe

| Meldung oder Symptom | Abhilfe |
|---|---|
| Badge nicht gefunden | Anderes (Daten-)Kabel, Badge neu anstecken |
| Kein Zugriff aufs Badge (Linux) | `./install-udev.sh`, danach neu anstecken |
| Animation wandert seitlich | Badge erwartet eine andere Bildbreite: `STEP` und `-w` in `ui.py` auf 44 |
| Nur Slot 1 wird gezeigt | Kleine Taste druecken, bis `M1-8` erscheint |
| Kein Badge per Bluetooth gefunden | Taste druecken, bis das Bluetooth-Zeichen erscheint, sofort suchen; Handy-App schliessen |
| Bluetooth nicht erlaubt (Mac) | Systemeinstellungen > Datenschutz & Sicherheit > Bluetooth |
| Port 8040 belegt | Die UI laeuft schon; Adresse im Browser oeffnen |

## Ohne Oberflaeche

    ./upload.sh                    # Standard-Set aufs Badge
    NICK="dein name" ./upload.sh   # mit Nickname im ersten Slot
    ./upload.sh --preview          # nur Textvorschau, schreibt nichts

`upload.sh` nutzt die `.venv`, also vorher einmal `./start.sh` ausfuehren.

## Eigene Designs

### Mit dem Pixel-Editor

In der UI bei **Meine Designs** auf **Pixel-Editor** klicken (oder <http://127.0.0.1:8040/editor>).

- Ziehen malt; auf einem leuchtenden Pixel begonnen, loescht es.
- **Bild kopieren** haengt ein weiteres Bild an: kopieren, mit den Pfeilen verschieben, fertig ist die Bewegung.
- Ein Bild ergibt eine Karte (Effekt waehlbar), mehrere Bilder eine Animation (hoechstens 32).
- Jedes eingebaute Design laesst sich als Vorlage laden; gespeichert wird immer eine Kopie.

Die eigenen Designs stehen in `mydesigns.json` neben `ui.py`. Zum Mitnehmen auf einen anderen Rechner diese Datei kopieren.

### Mit Python

Eine Animation ist eine Funktion, die Bild fuer Bild die leuchtenden Pixel liefert
(x 0-43, y 0-10). In `designs.py` **oberhalb** der Zeile `CATALOG = {**ANIMS, **CARDS}` ergaenzen:

```python
@anim("Mein Punkt", 5)
def mein_punkt():
    for f in range(12):
        yield {(f * 3, 5)}
```

Eine Karte ist ein Symbol mit bis zu zwei Zeilen Text:

```python
card("moin", "Moin", "heart", "MOIN", "MOIN")
```

Zeichensatz der Karten: `A-Z 0-9 - $ _ / | ? % < > # . ! : '` und Leerzeichen (keine Umlaute).
`python designs.py`, `python office.py` und `python extras.py` pruefen die Designs.

## Aufbau

| Datei | Inhalt |
|---|---|
| `start.sh`, `fetch-tool.sh`, `install-udev.sh` | Einrichtung und Start |
| `ui.py` | Weboberflaeche (nur Python-Standardbibliothek plus Pillow) |
| `badge_ble.py` | Bluetooth-Upload |
| `test_badge.py` | Tests ohne echtes Badge: `.venv/bin/python -m unittest test_badge` |
| `badge_app.py`, `badge.spec`, `build.sh` | Fertige App bauen |
| `designs.py`, `office.py`, `extras.py` | Design-Katalog |
| `editor.py` | Pixel-Editor und Speicher fuer eigene Designs |
| `make_gfx.py`, `gfx/`, `upload.sh` | Standard-Set ohne Oberflaeche |
| `vendor/badge/` | USB-Upload-Tool von FOSSASIA, wird von `fetch-tool.sh` in festem Stand nachgeladen (nicht im Repo) |

## Lizenz und Drittcode

Das Upload-Tool [fossasia/led-name-badge-ls32](https://github.com/fossasia/led-name-badge-ls32)
(GPL-2.0) liegt **nicht** in diesem Repo. `start.sh` laedt es beim ersten Start von GitHub nach
`vendor/badge`; die Rechte daran liegen bei den dortigen Autoren. Pillow, bleak und hidapi/pyusb werden
per `pip` nachgeladen. Alle Designs in diesem Repo sind selbst gezeichnet.
Der Code dieses Repos steht unter der [MIT-Lizenz](LICENSE). Das Upload-Tool wird nur als eigenes Programm aufgerufen und bleibt unter seiner GPL-2.0.
