---
id: 002-01
title: Befehle und Skripte zuweisen, speichern und testen
status: umgesetzt
depends_on: []                # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/002-button-aktionen.md
covers: [A2, A18, AK2, AK5, AK6, AK20] # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0001, ADR-0002, ADR-0005, ADR-0007, ADR-0008] # bei der Umsetzung zu beachten
base_commit: 641b83a          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-22
---

# 002-01: Befehle und Skripte zuweisen, speichern und testen

## Ergebnis

Nutzer weisen einem Button in der Seitenleiste „Keine“, „Programm starten“ (freier
Befehl) oder „Skript starten“ zu, die Zuweisung bleibt gespeichert, und „Jetzt
ausführen“ startet sie ohne Gerät mit sichtbarem Ergebnis.

## Zuerst lesen

- Spec 002, ADR-0008 (Dateiformat) und die im Kopf genannten ADRs.
- `src/openloupe/config.py`: strikte Validierung, Versionsimport, atomares Speichern.
- `src/openloupe/gui.py`: `MainWindow.set_button`, `select_key`, `persist`, `closeEvent`.
- `src/openloupe/icon_editor.py`: Muster für einen Editor mit `show_button` und Signalen.
- `tests/conftest.py`, `tests/test_config.py`, `tests/test_gui.py`: Testmuster.

## Ausgangslage im Code

`load_config` liefert ein Tupel aus 15 `ButtonAppearance`, `save_config` schreibt
Version 2 mit exakt fünf Feldern pro Button. `MainWindow` hält dieses Tupel in
`buttons_config`; `set_button` ist der einzige Weg für Änderungen und bündelt
Rendern, Revision, `dirty`, Speichertimer und Übergabe an den Worker. Es gibt bisher
keinen Code, der Prozesse startet.

## Lösungsweg

**Modell:** Gestaltung und Aktion bleiben im Arbeitsspeicher getrennt, damit Renderer
und vorhandene Editoren weiter nur `ButtonAppearance` kennen. Ein unveränderliches
`Configuration`-Objekt fasst beides zusammen; erst Laden und Speichern verbinden
Gestaltung und Aktion zum Button-Objekt der Datei.

**Prozesse:** Alle Starts laufen über `subprocess.Popen` mit `start_new_session=True`
in einem eigenen Modul. Ein `QTimer` fragt laufende Prozesse mit `poll()` alle 50 ms
ab und ruht, wenn keiner läuft. `QProcess` scheidet aus: Es beendet seinen Prozess beim
Zerstören, und `startDetached` liefert keinen Exit-Code. „Skript starten“ braucht
beides, Exit-Code und Weiterlaufen nach dem Schließen. `Popen` meldet zudem
Startfehler sofort als `OSError`.

**Eingaben:** Befehl, Pfad und Argumente werden erst nach abgeschlossener Eingabe
übernommen (`editingFinished`), nicht bei jedem Tastendruck. Sonst würde 002-03
Skripte mit halb getippten Argumenten ausführen.

## Schnittstellen und Daten

### `src/openloupe/actions.py` (neu)

Unveränderliche Dataclasses, jeweils mit fester Typkennung:

| Klasse | `type` | Felder und Standard |
| --- | --- | --- |
| `NoAction` | `none` | keine |
| `ProgramAction` | `program` | `app: str \| None = None`, `command: str = ""` |
| `ScriptAction` | `script` | `path: str = ""`, `arguments: str = ""` |

- `Action` ist die Vereinigung dieser Klassen. Eine Zuordnung von `type` zu Klasse ist
  die einzige Stelle, an der ein neuer Typ für Laden und Speichern eingetragen wird.
- `parse_action(value) -> Action` und `action_data(action) -> dict`. Falsche oder
  fehlende Felder und unbekannte Typen ergeben `ConfigError`. Damit kein Importzyklus
  entsteht, `ConfigError` bei Bedarf in ein kleines Modul verschieben und aus `config.py`
  weiter exportieren.
- `app` und `command` dürfen nicht beide gefüllt sein. `app` ist die Kennung für
  002-04 und gehört wegen der strikten Prüfung schon jetzt zum Format.
- Unvollständige Aktionen (leerer Befehl oder Pfad) sind gültig und speicherbar.
  `is_complete(action) -> bool` erkennt sie; `NoAction` ist nicht ausführbar.
- Ein nicht leerer `path` ist absolut. Existenz ist keine Schema-Prüfung.

### `src/openloupe/config.py`

- `Configuration(buttons, actions, vibration=True)`: je 15 Einträge, unveränderlich.
  `DEFAULT_CONFIGURATION` ergänzt das bestehende `DEFAULT_BUTTONS`.
- `load_config(path) -> Configuration`, `save_config(path, configuration) -> None`.
- Version 3 nach ADR-0008:

  ```json
  {
    "version": 3,
    "device": "loupedeck-live-s",
    "vibration": true,
    "buttons": [
      {
        "background": "#202020", "text": "", "icon": null,
        "foreground": null, "text_position": "below",
        "action": {"type": "script", "path": "/home/ich/backup.sh", "arguments": "--quick"}
      }
    ]
  }
  ```

- Versionen 1 und 2 importieren: alle Aktionen `NoAction`, `vibration` `True`. Laden
  schreibt nie; die `dirty`-Logik in `MainWindow` bleibt.
- `vibration` ist ein echter Boolescher Wert. Die Bedienung folgt in 002-02.

### `src/openloupe/runner.py` (neu)

```python
@dataclass(frozen=True)
class ActionResult:
    ok: bool
    message: str

class ActionRunner(QObject):
    finished = Signal(int, object, object)  # Button-Index, ausgeführte Action, ActionResult
    def run(self, index: int, action: Action) -> bool: ...
    def is_running(self, index: int) -> bool: ...
    def forget(self, index: int) -> None: ...
    def shutdown(self) -> None: ...
```

- `run` startet nicht und liefert `False`, wenn für diesen Button noch ein Skript
  läuft. Startfehler kommen ebenfalls über `finished`, nie als Ausnahme. Damit alle
  Ergebnisse denselben Weg nehmen, `finished` nicht vor der Rückkehr von `run` senden.
- Standardeingabe, -ausgabe und -fehler sind `DEVNULL`; Arbeitsverzeichnis ist das
  Home-Verzeichnis. Eine Pipe würde Skripte nach dem Schließen der Anwendung abbrechen.
- **Befehl und Argumente** mit `shlex.split` zerlegen, niemals `shell=True`. Offene
  Anführungszeichen ergeben ein Fehlerergebnis.
- **Programm:** Erfolg heißt „gestartet“. Der Prozess wird weiter abgefragt, damit
  keine Zombies entstehen; sein Exit-Code wird nicht gemeldet und blockiert keinen
  weiteren Start. Ein gesetztes `app` ergibt bis 002-04 „Anwendung nicht verfügbar“.
- **Skript:** läuft bis zum Ende; Exit-Code 0 ist Erfolg, alles andere
  „Exit-Code N“, bei einem Signal dessen Nummer.
- `forget` löst einen laufenden Skriptprozess vom Button, wenn sich dessen Aktion
  ändert: Er läuft weiter, sein Ergebnis wird verworfen, der Button ist wieder frei.
- `shutdown` stoppt die Abfrage und lässt alle Prozesse laufen.

Verständliche Startfehler, deutsch und mit Pfad:

| Ursache | Meldung |
| --- | --- |
| Datei fehlt oder ist keine reguläre Datei | Skriptdatei nicht gefunden |
| kein Ausführrecht | Skript ist nicht ausführbar |
| `ENOEXEC` | Skript hat keine gültige Shebang-Zeile |
| `FileNotFoundError`, obwohl die Datei existiert | Interpreter der Shebang-Zeile nicht gefunden |
| Befehl nicht im `PATH` | Programm nicht gefunden |

Der vierte Fall ist unter NixOS üblich, etwa bei `#!/bin/bash`.

### `src/openloupe/action_editor.py` (neu)

`ButtonActionEditor(QWidget)` mit `action_edited = Signal(int, object)` und
`run_requested = Signal(int)`:

- Auswahlfeld für den Typ, darunter nur die Felder des gewählten Typs: Befehl
  beziehungsweise Skriptpfad mit „Skript auswählen …“ (`QFileDialog`) und Argumente.
- „Jetzt ausführen“, deaktiviert bei „Keine“ und unvollständiger Aktion, dazu eine
  Statuszeile (`PlainText`, umbrechend) für Hinweis, „Läuft …“, Erfolg oder Fehler.
- `show_button(index, action, status)` befüllt die Felder mit blockierten Signalen.
- `commit()` übernimmt eine noch nicht abgeschlossene Eingabe für den bisherigen Index.
  Aufruf vor Auswahlwechsel, vor „Jetzt ausführen“ und in `closeEvent`.
- Pfadeingaben mit `~` werden beim Übernehmen aufgelöst, relative Pfade abgelehnt.

### `src/openloupe/gui.py`

- Konstruktor `MainWindow(config_path, configuration)`. `buttons_config` bleibt das
  Tupel der Gestaltungen, neu sind `actions` und `vibration`.
- `set_action(index, action)` ist der einzige Weg für Aktionsänderungen: nur bei echter
  Änderung `runner.forget`, alten Status verwerfen, `dirty` setzen, Speichertimer
  starten. Die Gestaltung wird dafür weder gerendert noch übertragen.
- Laufzeitstatus je Button liegt nur im Arbeitsspeicher. Ergebnisse, deren Aktion nicht
  mehr der aktuellen entspricht, werden ignoriert.

## Umsetzungsschritte

1. `actions.py` mit Modell und Validierung anlegen, dazu `tests/test_actions.py` (neu).
2. `config.py` auf `Configuration` und Version 3 erweitern; `app.py`,
   `tests/conftest.py` und bestehende Tests auf die neue Übergabe umstellen.
3. `runner.py` mit `tests/test_runner.py` (neu) umsetzen.
4. `action_editor.py` anlegen und in der Seitenleiste oberhalb der Gestaltung einbinden.
   Die Überschrift „Gestaltung“ an den erweiterten Inhalt anpassen.
5. `set_action`, Ausführen, Status und `closeEvent` in `gui.py` verbinden.
6. README: Bedienung, Schema 3, Import, Grenze älterer Versionen, Anforderungen an
   Skripte und Hinweis, fremde Konfigurationen wie fremde Skripte zu behandeln. Den
   Nachweisabschnitt von ADR-0008 aktualisieren.

## Tests und Abnahme

- **A2, AK2:** `test_config.py` prüft Roundtrip aller Typen und die Ablehnung eines
  unbekannten `type` mit unveränderter Datei. README dokumentiert das Format.
- **A18, AK20:** Dateien der Versionen 1 und 2 mit unterschiedlichen Werten laden,
  Gestaltung und Reihenfolge vergleichen, alle Aktionen `NoAction`. Öffnen und
  Schließen lässt beide bytegleich; nach einer Änderung steht dort Version 3.
- **AK5:** `test_runner.py` startet ein temporäres Skript als freien Befehl mit
  `"zwei Worte" && x`; die geschriebene Argumentliste enthält `zwei Worte`, `&&` und `x`.
- **AK6:** Argumente kommen an; geänderter Dateiinhalt wirkt beim nächsten Lauf;
  je ein Test für fehlende Datei, fehlendes Ausführrecht, fehlende Shebang-Zeile und
  fehlenden Interpreter.
- Weiterlaufen nach `shutdown()`: Ein Skript schreibt erst danach eine Datei.
- GUI: Aktionswechsel ändert nur den ausgewählten Button und nicht dessen Text oder
  Icon. Tippen ohne Abschluss ändert nichts; Auswahlwechsel und Schließen übernehmen
  die Eingabe für den richtigen Button.
- Testskripte zur Laufzeit in `tmp_path` erzeugen und als Shebang `sys.executable`
  verwenden, da `/bin/bash` in der Nix-Sandbox fehlt. Mit Zeitlimit auf Ergebnisse
  warten, nicht mit festen Pausen.
- Befehle unter NixOS: `nix develop -c pytest`, `nix develop -c ruff check .`.
  Unter macOS: `uv run pytest`, `uv run ruff check .`. Bekannte Altfehler stehen in der
  [Übersicht](README.md).

## Nicht Teil dieses Plans

Touch-Eingaben, Anzeige auf dem Button und Bedienung der Vibration folgen in 002-02,
„Skriptausgabe anzeigen“ in 002-03, die App-Liste in 002-04. „Skriptausgabe anzeigen“
und die App-Auswahl werden hier noch nicht angeboten.

## Risiken

- Unter Nix enthält die Umgebung des Starters gesetzte Qt- und Python-Variablen, die
  gestartete Programme erben. Unter NixOS mit `nix run .` ein Qt-Programm und ein
  Python-Skript starten. Zeigen sich Fehler, die betroffenen Variablen im Runner
  gezielt entfernen.
