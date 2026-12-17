# OpenLoupe

Ein kleiner Open-Source-Prototyp zur Gestaltung statischer Touch-Buttons auf dem
**Loupedeck Live S**, für macOS und Linux. Python, PySide6 / Qt Widgets, MIT-Lizenz.

Die GUI zeigt 15 Touchflächen in drei Zeilen und fünf Spalten, links zwei Drehregler
und eine Taste, rechts drei Tasten. Anklicken wählt eine Touchfläche aus; rechts
zeigt die Seitenleiste Hintergrundfarbe, Text und Vordergrundfarbe. Für Farben gibt
es HEX-Eingaben und einen Farbwähler (auf macOS den Systemdialog, unter Linux je
nach Qt-Plattformintegration). Gültige Änderungen werden sofort übertragen und
automatisch lokal gespeichert. „Abbrechen“ im Farbdialog stellt die ursprüngliche
Farbe wieder her. Auch der Wechsel zu einer anderen Touchfläche verwirft den
offenen Farbdialog und dessen Vorschaufarbe.

Das Textfeld unterstützt wörtlichen Klartext, Umlaute und manuelle Zeilenumbrüche.
Text wird automatisch umgebrochen, von 26 bis 10 Geräte-Pixeln eingepasst und
zentriert. Wörter mit bis zu acht Zeichen bleiben dabei zusammen: Zuerst wird
die Schrift verkleinert. Ab neun Zeichen darf auch innerhalb eines Wortes
umgebrochen werden. Passt der Text auch bei 10 Pixeln nicht, meldet das Textfeld die
unvollständige Anzeige; der vollständige Text bleibt gespeichert. Leerraum allein
erscheint als leere Farbfläche. Die Vordergrundfarbe wählt automatisch Schwarz
oder Weiß passend zum Hintergrund. Zum freien Wählen die Automatik ausschalten;
eine manuelle Farbe bleibt bei Hintergrundänderungen erhalten. Einschalten stellt
die Automatik wieder her. Auch beim Vordergrund stellt „Abbrechen“ nur die beim
Öffnen vorhandene Farbe wieder her.

Vorschau und Gerät verwenden dasselbe Layout auf einer 90×90-Fläche; eine größere
Vorschau ändert den Umbruch nicht. Die Vorschau zeichnet die Schriftkonturen in
Bildschirmauflösung, damit sie auch auf Retina-Displays scharf bleiben. Auswahl-
und Fokusrahmen bleiben auf die GUI begrenzt.
Nummern und Positionen stehen im Tooltip und in der zugänglichen Beschreibung.
Icons und ihre Kombination mit Text folgen im nächsten Schritt.
Drehregler, physische Tasten und Touch-Eingaben lösen
keine Aktionen aus; ihre RGB-Beleuchtung wird nicht verändert. Es gibt keine
Animationen, Profile, Hintergrunddienste oder Funktionszuweisungen.

## macOS

Python ≥ 3.11 und [uv](https://docs.astral.sh/uv/) installieren, dann:

```sh
uv sync --locked
uv run openloupe
```

Die offizielle Loupedeck-/Logi-Software inklusive ihres Hintergrunddienstes zuvor
beenden, damit sie den USB-Anschluss nicht belegt oder das Display überschreibt.
OpenLoupe beendet andere Programme nicht automatisch.

## NixOS mit Flakes und Sway

```sh
nix run .
```

Die Flake verwendet Nixpkgs-Pakete einschließlich Qt Wayland; keine fremden
PySide6-Linux-Wheels. Beim ersten Aufruf legt Nix die `flake.lock` an. Diese danach
für reproduzierbare Builds ins Repository aufnehmen.

Für die Entwicklung:

```sh
nix develop
python -m openloupe
pytest
ruff check .
```

Falls die serielle Schnittstelle nicht zugänglich ist, dieses Repository als
Flake-Input `openloupe` in die Systemkonfiguration einbinden und das Modul importieren:

```nix
imports = [ inputs.openloupe.nixosModules.default ];
users.users.DEIN_BENUTZER.extraGroups = [ "dialout" ];
```

Alternativ dieselbe Regel direkt in `configuration.nix` eintragen:

```nix
services.udev.extraRules = ''
  SUBSYSTEM=="tty", ATTRS{idVendor}=="2ec2", ATTRS{idProduct}=="0006", GROUP="dialout", MODE="0660", TAG+="uaccess"
'';
users.users.DEIN_BENUTZER.extraGroups = [ "dialout" ];
```

Nach `nixos-rebuild switch` neu anmelden und das Gerät erneut anschließen. Die Gruppe
`dialout` erlaubt den Zugriff auch bei einer Sway-Sitzung ohne passende Seat-ACL.
Die Anwendung selbst benötigt keine Root-Rechte. Falls nötig lässt sich der
Wayland-Modus explizit mit `QT_QPA_PLATFORM=wayland` auswählen.

## Konfiguration und Verbindung

- macOS: `~/Library/Application Support/openloupe/config.json`
- Linux: `${XDG_CONFIG_HOME:-~/.config}/openloupe/config.json`
- Alternativer Pfad: `openloupe --config /pfad/zur/config.json`

Die Datei verwendet Schema-Version 2:

```json
{
  "version": 2,
  "device": "loupedeck-live-s",
  "buttons": [
    {
      "background": "#FF0000",
      "text": "",
      "icon": null,
      "foreground": null,
      "text_position": "below"
    }
  ]
}
```

Das Beispiel zeigt einen Button; eine gültige Datei enthält **genau 15** solcher
Objekte, von oben links nach rechts, dann die mittlere und untere Zeile. Alle fünf
Felder sind Pflichtfelder; zusätzliche Felder werden abgewiesen. Farben werden als
`#RRGGBB` normalisiert. `foreground: null` steht für automatische Kontrastwahl,
`icon: null` für kein Icon. Icon-Kennungen haben die Form `phosphor:<name>` oder
`simple-icons:<name>` mit Kleinbuchstaben, Ziffern und Bindestrichen. Text bleibt
wörtlich einschließlich Leerraum erhalten; `text_position` ist `above` oder `below`.
Icon-Bearbeitung und -Darstellung sowie die kombinierte Textposition folgen im
nächsten Schritt. Bereits gespeicherte Kennungen und Positionen bleiben erhalten;
sie beeinflussen die Textdarstellung in diesem Stand noch nicht.

Bisherige Version-1-Dateien mit `colors` werden beim Laden verlustfrei übernommen:
Reihenfolge und alle 15 Farben bleiben gleich, Text und Icon zunächst leer.
Unverändertes Öffnen und Schließen lässt die vorhandene Datei bytegleich.
**Erst eine tatsächliche Bearbeitung schreibt Version 2; ältere OpenLoupe-Versionen
können diese Datei danach nicht mehr lesen.** Eine automatische Rückmigration gibt
es nicht. Eine fehlende Konfiguration wird mit Standardwerten als Version 2 angelegt.

Die Datei wird nach Änderungen atomar ersetzt. Defekte oder unbekannte
Konfigurationen werden beim Start gemeldet und nicht überschrieben. Externe
Dateiänderungen werden beim nächsten Programmstart eingelesen.

Ohne Gerät lässt sich die Konfiguration vollständig bearbeiten. OpenLoupe sucht
regelmäßig nach dem Live S (`2ec2:0006`). Beim Verbinden wird die vollständige
Gestaltung erneut übertragen. Ein Status zeigt Verbindung, Speicherung und bestätigte
Übertragung an. OpenLoupe sendet beim Beenden keinen Löschbefehl. **Das hier getestete
Live S (Firmware 0.1.4) wird nach dem Schließen der Verbindung trotzdem schwarz**,
auch ohne explizite Abschlussnachricht. Für sichtbare Inhalte muss OpenLoupe bei
diesem Gerät geöffnet bleiben. Es läuft kein unsichtbarer Hintergrunddienst weiter.
Die JSON-Datei bleibt erhalten; beim nächsten Start wird die Gestaltung wiederhergestellt.
Die Gestaltung wird nicht dauerhaft im Gerät gespeichert.

Die Anzeige nutzt RGB565 (16 Bit). Deshalb sind geringe Abweichungen zur RGB-Farbe
im Farbwähler zu erwarten; zusätzlich unterscheiden sich die Displays physikalisch.

## Protokoll und Grenzen

Die serielle Anbindung basiert auf der MIT-lizenzierten Protokollreferenz
[foxxyz/loupedeck](https://github.com/foxxyz/loupedeck), siehe
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). OpenLoupe implementiert nur den
kleinen benötigten Teil mit PySerial: Handshake, Firmware-Abfrage, RGB565-Framebuffer
und Display-Refresh. Jeder Befehl benötigt eine Gerätebestätigung; Zeitüberschreitungen
führen zur erneuten Verbindung. Es werden keine Firmware-Updates durchgeführt.

Unterstützt wird der **USB-Seriell-Transport**. Das hier angeschlossene Live S meldet
Firmware **0.1.4** und bietet diesen Transport an; die Versionsnummer allein ist
deshalb kein verlässliches Erkennungsmerkmal. Alte Geräte mit ausschließlich
Netzwerk-/WebSocket-Transport sind nicht implementiert. Die Referenzbibliothek meldet
Linux-Probleme mit Firmware 0.2.26 bei bestimmten Geräten; die tatsächliche
Kompatibilität muss am NixOS-Rechner geprüft werden. Ein Firmware-Downgrade gehört
nicht zu diesem Prototyp.

GUI, JSON und Gerätekommunikation sind getrennte Module. USB-Kommunikation läuft
in einem eigenen Thread und blockiert die Oberfläche nicht. Neue Gestaltungsstände
ersetzen ausstehende Zwischenstände; während einer Übertragung geänderte Inhalte werden danach
übertragen. Der Prototyp verwendet das erste gefundene Live S.

## Entwicklung und Tests

```sh
uv sync --locked --group dev
uv run pytest
uv run ruff check .
```

Für GUI-Tests ohne Bildschirm: `QT_QPA_PLATFORM=offscreen uv run pytest`.
Die Tests verwenden simulierte serielle Antworten und ändern kein echtes Gerät.
Hardwaretests erfordern zusätzlich eine Sichtprüfung der 15 Positionen, Farben,
Texte und Umbrüche. Die Tests für Text-Rasterung, Kontrast, Overflow, gemeinsame
Vorschau-/Gerätebytes und Reconnect verwenden simulierte Geräte. Die Textdarstellung
und Lesbarkeit bei 10 Pixeln sind am Live S unter macOS und NixOS/Sway noch manuell
zu prüfen; frühere Farbtests belegen diese neue Darstellung nicht.

Am angeschlossenen Live S unter macOS geprüft: Geräteerkennung, Handshake,
Firmware-Abfrage (0.1.4), bestätigte Übertragung des 15-Farben-Testbilds und
dauerhafte Anzeige bei geöffneter Anwendung (vom Benutzer bestätigt). Nach Beenden
wird das Display schwarz, sowohl mit als auch ohne Abschlussnachricht. Die Nix-Flake
ist auf diesem Mac mangels Nix nicht ausgewertet; der NixOS-/Sway-Hardwaretest steht aus.

PySide6/Qt und die übrigen Abhängigkeiten behalten ihre jeweiligen Lizenzen.

## Architekturentscheidungen

Die Architekturentscheidungen einschließlich Alternativen, Folgen und Prüfstand
sind unter [docs/adr](docs/adr/README.md) dokumentiert.
