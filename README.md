# OpenLoupe

Ein kleiner Open-Source-Prototyp zur Gestaltung und Belegung der Touch-Buttons auf dem
**Loupedeck Live S**, für macOS und Linux. Python, PySide6 / Qt Widgets, MIT-Lizenz.

Die GUI zeigt 15 Touchflächen in drei Zeilen und fünf Spalten, links zwei Drehregler
und eine Taste, rechts drei Tasten. Anklicken wählt eine Touchfläche aus; rechts
zeigt die Seitenleiste Aktion, Hintergrundfarbe, Text, Icon, Vordergrundfarbe und
Textposition. Bei wenig Fensterhöhe lässt sich die Seitenleiste scrollen. Für Farben
gibt es HEX-Eingaben und einen Farbwähler (auf macOS den Systemdialog, unter Linux je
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
Text und Icon sind unabhängig optional. „Icon auswählen …“ öffnet den offline
verfügbaren Browser mit **1.512 Phosphor-Bold-Symbolen (2.1.1)** und
**3.478 Simple-Icons-Logos (16.41.0)**. „Alle“, „Symbole“ und „Marken“ filtern
beide Kataloge; die gemeinsame Suche findet englische Namen und mitgelieferte
Tags beziehungsweise Aliase. Groß-/Kleinschreibung, Bindestriche und Unterstriche
spielen bei der Suche keine Rolle. Alle Suchwörter müssen vorkommen. Eine leere
Suche zeigt den gewählten Katalog vollständig; fehlende Treffer werden gemeldet.
Erst „Auswählen“ oder das Aktivieren eines Eintrags ändert die Zuweisung.
„Abbrechen“ lässt sie bestehen, „Icon entfernen“ erhält Text und Farben.

Ein Icon allein füllt proportional die 78×78-Innenfläche. Mit Text nutzt es eine
40×40-Fläche; der Text steht wahlweise darüber oder darunter mit 4 Pixeln Abstand
und höchstens 34 Pixeln Höhe. Beide verwenden dieselbe Vordergrundfarbe, auch
Markenlogos werden einfarbig dargestellt. Die Vorschau und das Gerät verwenden
denselben Aufbau. Alle Katalogdaten und SVGs gehören zur Installation; Start,
Bearbeitung und Build benötigen keine Internetverbindung für Icons.
Nicht im mitgelieferten Stand vorhandene Logos können nicht importiert werden.
Drehregler und physische Tasten lösen keine Aktionen aus; ihre RGB-Beleuchtung wird
nicht verändert. Es gibt keine Animationen, Profile oder Hintergrunddienste.

## Aktionen

Jede Touchfläche hat genau eine Aktion: „Keine“, „Programm starten“, „Skript
starten“, „Skriptausgabe anzeigen“ oder „Tastenkürzel ausführen“. Antippen am Gerät
startet sie beim Berühren, nicht erst beim Loslassen. Halten und Wischen lösen nicht
erneut aus; nur Tastenkürzel lassen sich [halten](#tastenkürzel). „Jetzt ausführen“ in der Seitenleiste startet dieselbe Aktion auch ohne Gerät; ein Klick auf eine Touchfläche in der Anwendung wählt
sie nur aus. OpenLoupe muss dafür geöffnet oder minimiert sein.

Beim Antippen leuchtet der Button kurz auf, und das Gerät vibriert. Das gilt auch, wenn
sein Skript noch läuft und deshalb nicht erneut startet. „Vibration beim Antippen“
unter den Touchflächen schaltet die Vibration für alle Buttons ab. Touchflächen ohne
Aktion oder ohne ausgewähltes Programm, Skript oder Tastenkürzel reagieren nicht. Schlägt
der Start oder das Auslösen fehl, zeigt der Button 3 Sekunden lang „Fehler“ und danach wieder seine
Gestaltung. Ergebnis oder
Fehlerursache stehen in der Seitenleiste unter „Jetzt ausführen“.

Befehl, Pfad, Argumente und Intervall gelten erst nach abgeschlossener
Eingabe, also mit der Eingabetaste, beim Verlassen des Felds, beim Wechsel der
Touchfläche, bei „Jetzt ausführen“ oder beim Schließen. Ein Wechsel der Aktion
verwirft deren bisherige Einstellungen, erhält aber Text, Icon und Farben.

- **Programm starten:** eine [installierte Anwendung](#installierte-anwendungen) oder ein
  freier Befehl mit Argumenten, etwa `notify-send "Pause machen"`. Eines ersetzt das
  andere. Anführungszeichen halten Argumente zusammen. Es gibt für Befehle
  keine Shell: Pipes, `&&`, Variablen und `~` werden nicht ausgewertet. Gemeldet wird
  nur, ob der Start gelang.
- **Skript starten:** eine vorhandene Datei, optional mit Argumenten. Gespeichert wird
  der absolute Pfad, nicht der Inhalt; Änderungen an der Datei wirken beim nächsten
  Lauf. Ein Exit-Code ungleich 0 gilt als Fehler. Solange das Skript läuft, startet
  derselbe Button keine zweite Instanz.
- **Skriptausgabe anzeigen:** ein Skript, dessen Ausgabe auf dem Button erscheint und
  regelmäßig aktualisiert wird, siehe [unten](#skriptausgaben).
- **Tastenkürzel ausführen:** drückt Tasten, als kämen sie von der Tastatur, siehe
  [unten](#tastenkürzel).

Skripte müssen ausführbar sein (`chmod +x skript.sh`) und in der ersten Zeile ihren
Interpreter nennen. Unter NixOS fehlt `/bin/bash`; `#!/usr/bin/env bash` funktioniert
dort und unter macOS. Programme und Skripte laufen mit den Rechten des Nutzers im
Home-Verzeichnis. Mit „Programm starten“ und „Skript starten“ gestartete laufen nach dem
Schließen von OpenLoupe weiter, ihre Ausgaben werden verworfen.

### Installierte Anwendungen

„Anwendung auswählen …“ öffnet eine durchsuchbare, nach Namen sortierte Liste. Alle
Suchwörter müssen im Namen vorkommen, Groß- und Kleinschreibung spielt keine Rolle. Der
Tooltip nennt die Kennung und unterscheidet gleichnamige Anwendungen. Erst „Auswählen“
oder das Aktivieren eines Eintrags ändert die Zuweisung. Die Liste wird bei jedem Öffnen
neu gelesen:

- **Linux:** `.desktop`-Einträge aus `applications` unter `$XDG_DATA_HOME` und
  `$XDG_DATA_DIRS`, einschließlich Flatpak- und Nix-Anwendungen, sofern deren
  Verzeichnisse dort stehen. Einträge, die auch das Anwendungsmenü ausblendet, und solche
  ohne Startbefehl (`Exec`) fehlen.
- **macOS:** Anwendungen aus `/Applications`, `~/Applications` und
  `/System/Applications` samt Unterordnern.

Gespeichert wird nur die Kennung; der Startbefehl wird bei jedem Start neu ermittelt und
übersteht so Updates. Eine nicht mehr installierte Anwendung bleibt zugewiesen und
erscheint mit ihrer Kennung und einem Hinweis. Unter Linux gilt ein im Eintrag genanntes
Arbeitsverzeichnis statt des Home-Verzeichnisses.

**Terminal-Anwendungen** wie `htop` benötigen unter Linux `xdg-terminal-exec`. Fehlt es,
meldet OpenLoupe das beim Start. Alternativ das Terminal als freien Befehl angeben, etwa
`konsole -e htop`.

### Skriptausgaben

Das Skript läuft beim Start von OpenLoupe, nach jeder Änderung seiner Einstellungen und
danach im eingestellten Intervall von 1 Sekunde bis 24 Stunden, auch ohne Gerät. Antippen
und „Jetzt ausführen“ aktualisieren sofort. Läuft das Skript noch, entfällt der
Durchgang. Beim Schließen von OpenLoupe wird ein laufendes Ausgabe-Skript beendet.

Ein Beispiel für macOS und Linux zeigt den belegten Speicherplatz, ab 90 % auf Rot:

```sh
#!/bin/sh
used=$(df -P "$HOME" | awk 'NR == 2 { sub("%", "", $5); print $5 }')
if [ "$used" -ge 90 ]; then
  printf '{"text": "Disk\\n%s %%", "background": "#C00000"}\n' "$used"
else
  printf 'Disk\n%s %%\n' "$used"
fi
```

Als Datei speichern, mit `chmod +x` ausführbar machen und als Skriptdatei auswählen.

Die Standardausgabe erscheint als Text wie eine feste Beschriftung ohne Icon. Ist sie ein
**JSON-Objekt**, gelten daraus diese Felder, alle optional:

| Feld | Bedeutung |
| --- | --- |
| `text` | angezeigter Text |
| `background` | Hintergrundfarbe als `#RRGGBB` |
| `foreground` | Schriftfarbe als `#RRGGBB` |

Fehlende Farben kommen aus der Seitenleiste; die automatische Schriftfarbe richtet sich
nach dem angezeigten Hintergrund. Ungültige Werte gelten als fehlend und werden in der
Seitenleiste genannt, unbekannte Felder ignoriert. Jede andere Ausgabe, auch
unvollständiges JSON, erscheint wörtlich. Mehr als 2.000 Zeichen werden gekürzt. Nichts
davon verändert die gespeicherte Konfiguration. Fester Text und Icon des Buttons sind
währenddessen ausgeblendet und erscheinen nach einem Wechsel der Aktion wieder.

Lässt sich das Skript nicht starten, endet es mit einem Exit-Code ungleich 0, läuft es
länger als **10 Sekunden** oder schreibt es mehr als 1 MiB, zeigt der Button „Fehler“, bis
ein späterer Durchgang gelingt. Bei Überschreitung bricht OpenLoupe das Skript samt seinen
Kindprozessen ab. Die Seitenleiste nennt die Ursache, bei einem Exit-Code auch den Anfang
der Fehlerausgabe.

### Tastenkürzel

Ein Tastenkürzel besteht aus beliebig vielen Modifiern und höchstens einer weiteren Taste,
etwa „Meta links + L“, „F13“ oder „Alt rechts“ allein. Unter macOS heißen die Modifier
Control, Option, Umschalt und Command. Angeboten werden nur Tasten, die das System kennt:
Unter macOS fehlen F21 bis F24 sowie Medientasten und Lautstärke, die dort keine
gewöhnlichen Tasten sind. Ein Kürzel aus einer Konfiguration von Linux mit einer solchen
Taste bleibt erhalten, meldet beim Auslösen aber einen Fehler. Kürzel werden zwischen den
Systemen nicht umgerechnet, etwa von Strg zu Command. Es lässt sich auf zwei Wegen festlegen:

- **Aufnehmen:** „Tastenkürzel aufnehmen“ anklicken und das Kürzel drücken. Eine Taste
  schließt die Aufnahme mit den gehaltenen Modifiern ab; Modifier allein werden beim
  Loslassen übernommen. Ein erneuter Klick oder ein Wechsel in ein anderes Feld bricht ab
  und behält das bisherige Kürzel.
- **Zusammenstellen:** Modifier ankreuzen und die Taste aus der Liste wählen; durch Tippen
  lässt sich darin suchen. Das geht auch mit Kürzeln, die der Desktop abfängt, bevor sie
  OpenLoupe erreichen, und mit Tasten, die auf der eigenen Tastatur fehlen.

Es wirkt auf das Programm im Vordergrund und auf globale Tastenkürzel, auch
bei minimiertem OpenLoupe. Die **Auslöseart** bestimmt, wie lange es gedrückt wird:

- **Einmal** (Vorgabe): Beim Berühren wird es genau einmal gedrückt und sofort
  losgelassen, auch wenn der Finger länger aufliegt.
- **Halten, solange berührt:** Es bleibt gedrückt, bis der Finger abhebt, auch wenn er auf
  eine andere Touchfläche gleitet. Solange leuchtet der Button; vibriert wird nur zu Beginn.
  Halten mehrere Buttons dieselbe Taste, lässt erst der letzte sie los.

Ein gehaltenes Kürzel wird auch losgelassen, wenn die Verbindung zum Gerät abbricht, die
Aktion oder ihre Auslöseart geändert oder OpenLoupe geschlossen wird. Bemerkt OpenLoupe den
Verbindungsabbruch nicht sofort, dauert das bis zu etwa 5 Sekunden. Nach einem Absturz kann
eine Taste gedrückt bleiben.

„Jetzt ausführen“ löst erst nach einem Countdown von 3 Sekunden aus, damit man in das
Zielprogramm wechseln kann, und hält das Kürzel bei „Halten“ 1 Sekunde lang. Eine Änderung
der Aktion bricht beides ab.

Gemeint ist immer die **Position einer Taste**, nicht das Zeichen. Bezeichnet wird sie unter
Wayland und macOS nach dem eingestellten Tastaturlayout, also danach, was sie ohne Modifier
erzeugt. Tottasten erscheinen als ihr Akzent. Sind unter Wayland mehrere Layouts
eingerichtet, zählt das erste; unter macOS zählt das gerade gewählte.
Ein geändertes Layout wird übernommen, sobald die Einstellungen für Tastenkürzel erneut
erscheinen, etwa nach einem Wechsel der Aktion. Lässt sich das Layout nicht lesen, gelten
die Bezeichnungen einer US-Tastatur, und die Seitenleiste weist darauf hin: Auf einer
deutschen Tastatur steht dann „Z“ für die Taste mit der Aufschrift „Y“.

**Umgebungen:** Tastenkürzel funktionieren unter macOS und unter Linux in
Wayland-Sitzungen, deren Desktop das RemoteDesktop-Portal für Tastaturen anbietet, also KDE
und GNOME. Unter Sway, Hyprland und X11 nennt die Seitenleiste die fehlende Unterstützung;
alle anderen Aktionen funktionieren dort weiterhin.

So lässt sich etwa das Diktierprogramm [Hex](https://github.com/kitlangton/Hex) bedienen:
dessen Tastenkürzel zuweisen, als Auslöseart „Halten, solange berührt“ wählen, und Hex
nimmt auf, solange der Finger aufliegt.

**Freigabe unter Linux:** Sobald ein Button „Tastenkürzel ausführen“ erhält, fragt das
System einmal, ob OpenLoupe Eingaben steuern darf. Administratorrechte sind nicht nötig.
Die Seitenleiste zeigt den Stand und bietet bei fehlender Freigabe „Freigabe anfragen“ an.
OpenLoupe bittet das System, sie über Neustarts hinweg beizubehalten, und stellt sie beim
nächsten Start wieder her. Dafür liegt ein Token in
`${XDG_STATE_HOME:-~/.local/state}/openloupe/keyboard-portal-token`.

- Das System bindet die Freigabe an die Anwendung, als die es OpenLoupe erkennt. Das hängt
  vom Startweg ab: Nach einem Wechsel zwischen Terminal und Starter kann der Dialog erneut
  erscheinen.
- KDE zeigt bei jeder wiederhergestellten Freigabe eine Benachrichtigung und währenddessen
  ein Symbol in der Kontrollleiste. Das lässt sich in OpenLoupe nicht abschalten. Wird die
  Steuerung dort beendet, melden Tastenkürzel einen Fehler, bis die Freigabe erneut
  angefragt wird.

**Freigabe unter macOS:** OpenLoupe braucht die Freigabe unter Systemeinstellungen →
Datenschutz & Sicherheit → Bedienungshilfen. Sobald ein Button „Tastenkürzel ausführen“
erhält, oder über „Freigabe anfragen“ in der Seitenleiste, öffnet macOS einen Hinweis, der
dorthin führt. Beim Start prüft OpenLoupe nur und fragt nicht. Eine erteilte Freigabe wirkt
innerhalb einer Sekunde, ohne Neustart und ohne neue Zuweisung. Bis dahin zeigt ein
berührter Button „Fehler“, und die Seitenleiste nennt den Weg zur Freigabe.

- macOS bindet die Freigabe an das Programm, das OpenLoupe gestartet hat. Bei einem Start
  aus dem Terminal steht dort das Terminal, das damit selbst Tasten auslösen darf.
- Unter Nix ändert sich der Pfad des Programms mit jedem Build. Danach kann die Freigabe
  verloren sein: Den alten Eintrag unter Bedienungshilfen entfernen und neu erteilen.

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

Die Datei verwendet Schema-Version 3:

```json
{
  "version": 3,
  "device": "loupedeck-live-s",
  "vibration": true,
  "buttons": [
    {
      "background": "#FF0000",
      "text": "",
      "icon": null,
      "foreground": null,
      "text_position": "below",
      "action": {
        "type": "script",
        "path": "/home/ich/backup.sh",
        "arguments": "--quick"
      }
    }
  ]
}
```

Das Beispiel zeigt einen Button; eine gültige Datei enthält **genau 15** solcher
Objekte, von oben links nach rechts, dann die mittlere und untere Zeile. Alle
Felder sind Pflichtfelder; zusätzliche Felder werden abgewiesen. Farben werden als
`#RRGGBB` normalisiert. `foreground: null` steht für automatische Kontrastwahl,
`icon: null` für kein Icon. Icon-Kennungen haben die Form `phosphor:<name>` oder
`simple-icons:<name>` mit Kleinbuchstaben, Ziffern und Bindestrichen. Text bleibt
wörtlich einschließlich Leerraum erhalten; `text_position` ist `above` oder `below`.
Die sechs Simple-Icons-Slugs mit Unterstrich werden in OpenLoupe-Kennungen mit
Bindestrich geschrieben, etwa `simple-icons:backstage-casting`; die originalen
Upstream-Slugs stehen im Ressourcen-Katalog. Unbekannte oder nicht mehr verfügbare
Kennungen bleiben gespeichert. Die Seitenleiste meldet das fehlende Icon; Text
und Hintergrund bleiben sichtbar. Ein anderes Icon wird nur ausdrücklich gewählt.

`action` nennt in `type` ausdrücklich den Aktionstyp und enthält genau dessen Felder:

| `type` | Weitere Felder |
| --- | --- |
| `none` | keine |
| `program` | `app`: Anwendungskennung oder `null`; `command`: Befehl. Höchstens eines davon ist gefüllt. |
| `script` | `path`: absoluter Pfad oder leer; `arguments`: Argumente als Text |
| `output` | wie `script`, zusätzlich `interval`: ganze Sekunden von 1 bis 86400 |
| `shortcut` | `keys`: Liste der Tasten; `mode`: `once` oder `hold` |

`vibration` schaltet die Vibration beim Antippen für alle Buttons. `app` enthält unter
Linux die ID der Desktop-Datei, etwa `org.kde.kate.desktop`, unter macOS die Bundle-ID,
etwa `com.apple.TextEdit`. Kennungen sind nicht zwischen beiden übertragbar.

`keys` enthält Tastennamen nach
[KeyboardEvent.code](https://www.w3.org/TR/uievents-code/), etwa
`["ControlLeft", "ShiftLeft", "KeyK"]`: jede Taste höchstens einmal und höchstens eine, die
kein Modifier ist. Alle Namen stehen in `src/openloupe/keys.py`. `once` löst das Kürzel
einmal aus, `hold` hält es während der Berührung. Weitere
Aktionstypen können hinzukommen, ohne vorhandene Belegungen zu ändern. Dateien mit
unbekanntem Typ werden abgelehnt und nicht überschrieben.

**Eine Konfiguration enthält auszuführende Befehle. Fremde Konfigurationsdateien sind
deshalb wie fremde Skripte zu behandeln und vor der Verwendung zu prüfen.**

Dateien der Versionen 1 und 2 werden beim Laden verlustfrei übernommen: Reihenfolge
und Gestaltung bleiben gleich, alle Aktionen stehen auf „Keine“. Bei Version 1 mit
`colors` sind Text und Icon zunächst leer.
Unverändertes Öffnen und Schließen lässt die vorhandene Datei bytegleich.
**Erst eine tatsächliche Bearbeitung schreibt Version 3; ältere OpenLoupe-Versionen
können diese Datei danach nicht mehr lesen.** Eine automatische Rückmigration gibt
es nicht. Eine fehlende Konfiguration wird mit Standardwerten als Version 3 angelegt.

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
kleinen benötigten Teil mit PySerial: Handshake, Firmware-Abfrage, RGB565-Framebuffer,
Display-Refresh, Berührungen und Vibration. Jeder Befehl benötigt eine
Gerätebestätigung; Zeitüberschreitungen führen zur erneuten Verbindung. Es werden keine Firmware-Updates durchgeführt.

Unterstützt wird der **USB-Seriell-Transport**. Das hier angeschlossene Live S meldet
Firmware **0.1.4** und bietet diesen Transport an; die Versionsnummer allein ist
deshalb kein verlässliches Erkennungsmerkmal. Alte Geräte mit ausschließlich
Netzwerk-/WebSocket-Transport sind nicht implementiert. Die Referenzbibliothek meldet
Linux-Probleme mit Firmware 0.2.26 bei bestimmten Geräten; die tatsächliche
Kompatibilität muss am NixOS-Rechner geprüft werden. Ein Firmware-Downgrade gehört
nicht zu diesem Prototyp.

GUI, JSON, Prozessstart, Tastenauslösung und Gerätekommunikation sind getrennte Module.
USB-Kommunikation und Tastenauslösung laufen in je einem eigenen Thread und blockieren die
Oberfläche nicht. Neue Gestaltungsstände
ersetzen ausstehende Zwischenstände; während einer Übertragung geänderte Inhalte werden danach
übertragen. Beginn und Ende von Berührungen werden dagegen einzeln und in Reihenfolge
weitergegeben und nach einer unterbrochenen Verbindung nicht nachgeholt; noch andauernde
Berührungen gelten mit ihr als beendet. Der Prototyp verwendet das erste gefundene Live S.

## Entwicklung und Tests

```sh
uv sync --locked --group dev
uv run pytest
uv run ruff check .
```

Für GUI-Tests ohne Bildschirm: `QT_QPA_PLATFORM=offscreen uv run pytest`.
Die Tests verwenden simulierte serielle Antworten und ändern kein echtes Gerät. Sie lösen
auch keine echten Tasten aus und fragen keine Freigabe an.
Hardwaretests erfordern zusätzlich eine Sichtprüfung der 15 Positionen, Farben,
Texte, Icons, Textpositionen und Umbrüche. Die Tests für Rasterung, Kontrast,
Overflow, Browser, gemeinsame Vorschau-/Gerätebytes und Reconnect verwenden
simulierte Geräte. Alle 4.990 SVGs werden auf Gültigkeit und Prüfsummen geprüft.
Die Text-/Icon-Darstellung, Bold-Lesbarkeit und Schriftuntergrenze bei 10 Pixeln
sind am Live S unter macOS und NixOS/Sway noch manuell zu prüfen; frühere Farbtests
belegen diese neue Darstellung nicht. Die Sway-Bedienung steht ebenfalls aus.

Icon-Ressourcen bewusst aktualisieren: Die in
`src/openloupe/resources/icons/manifest.json` verzeichneten npm-Archive lokal
bereitstellen und `uv run python scripts/import_icons.py phosphor.tgz simple-icons.tgz`
ausführen. Das Skript prüft feste SHA-256-Werte und benötigt nur für Phosphors
Metadatenexport ein funktionierendes Node. Node ist keine Anwendungs- oder
Build-Abhängigkeit. Bei einer Aktualisierung Versionen, Prüfsummen und dauerhafte
Kennungen einschließlich erforderlicher Alias-Zuordnungen prüfen. Die vollständigen
Upstream-Metadaten einschließlich vorhandener einzelner Logo-Lizenzen und Quellen
bleiben im Katalog erhalten; siehe [Fremdhinweise](THIRD_PARTY_NOTICES.md).

Am angeschlossenen Live S unter macOS geprüft: Geräteerkennung, Handshake,
Firmware-Abfrage (0.1.4), bestätigte Übertragung des 15-Farben-Testbilds und
dauerhafte Anzeige bei geöffneter Anwendung (vom Benutzer bestätigt). Nach Beenden
wird das Display schwarz, sowohl mit als auch ohne Abschlussnachricht.

Am Live S (0.1.4) unter NixOS mit KDE/Wayland geprüft: Nix-Build, Verbindung, Auslösen
beim Berühren und Halten, Aufleuchten, abschaltbare Vibration und Fehleranzeige; außerdem die vom Gerät bestätigte
Übertragung offline ermittelter und danach laufend aktualisierter Skriptausgaben. Ebenso
Tastenkürzel: Zusammenstellen und Auslösen von Meta+L, genau ein Zeichen bei langem
Berühren, ein globales Kürzel bei minimiertem OpenLoupe und ein erneuter Programmstart ohne
Freigabedialog. Das Halten von Tastenkürzeln samt Loslassen hat der Benutzer dort ebenfalls
bestätigt. Die Bezeichnungen nach deutschem und US-Layout wurden mit KWin 6.8.4 in einer
Sitzung ohne Bildschirm geprüft; das Aufnehmen mit echter
Tastatur unter KDE hat der Benutzer bestätigt. Die Meldung zur fehlenden Unterstützung wurde in einer Sway-Sitzung ohne
Bildschirm geprüft. Offen sind Tastenkürzel unter GNOME und die Freigabe nach einem
Neustart des Rechners. Unter Sway steht der Hardwaretest aus.

Am Live S unter macOS hat der Benutzer Tastenkürzel geprüft: Control + Umschalt + K, eine
einzelne Taste, die rechte Option-Taste allein und F13 kommen als genau diese Tasten an. Hex
nimmt mit „Halten“ auf, solange der Finger aufliegt, auch 30 Sekunden lang. Bei fehlender
Freigabe fragt der Start nicht, ein berührter Button zeigt „Fehler“, das Einrichten eines
Kürzels zeigt den Hinweis von macOS, und eine danach erteilte Freigabe wirkt ohne Neustart.
**Bekannter Fehler:** Bei minimiertem OpenLoupe kommen unter macOS keine Kürzel an, weder im
Vordergrundprogramm noch global; vermutlich drosselt App Nap das Programm. Offen sind dort
außerdem das Aufnehmen mit echter Tastatur und ein Neustart mit erteilter Freigabe.

PySide6/Qt und die übrigen Abhängigkeiten behalten ihre jeweiligen Lizenzen.

## Architekturentscheidungen

Die Architekturentscheidungen einschließlich Alternativen, Folgen und Prüfstand
sind unter [docs/adr](docs/adr/README.md) dokumentiert.
