---
id: 002-03
title: Skriptausgaben regelmäßig aktualisiert anzeigen
status: umgesetzt
depends_on: [002-02]          # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/002-button-aktionen.md
covers: [A1, A5, A7, A8, A9, A10, A11, A12, A13, A16, A17, AK1, AK8, AK9, AK10, AK11, AK12, AK13, AK14, AK15, AK18, AK19, AK21] # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0002, ADR-0004, ADR-0005, ADR-0007, ADR-0008] # bei der Umsetzung zu beachten
base_commit: 641b83a          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-22
---

# 002-03: Skriptausgaben regelmäßig aktualisiert anzeigen

## Ergebnis

Ein Button zeigt die Ausgabe eines Skripts, etwa die CPU-Auslastung, und aktualisiert
sie im eingestellten Intervall und beim Antippen.

## Voraussetzungen

- 002-01 (über 002-02) liefert die Typzuordnung in `actions.py`, `ActionRunner` mit
  Abfrage-Timer und verständlichen Startfehlern sowie `ButtonActionEditor` mit `commit()`.
- 002-02 liefert `ActionController` mit `touch`, `execute`, `display_changed` und
  Status sowie `MainWindow.refresh_display`, das anzeigt, ohne zu speichern.

## Zuerst lesen

- Spec 002, vor allem A8 bis A13 und die Annahmen; ADR-0008.
- `src/openloupe/runner.py`, `action_controller.py`, `action_editor.py`, `actions.py`.
- `src/openloupe/rendering.py`: `render_button`, `foreground_color`, Textüberlauf.
- `src/openloupe/gui.py`, `text_editor.py`, `icon_editor.py`: Seitenleiste.

## Ausgangslage im Code

Der Runner verwirft Ausgaben und kennt kein Zeitlimit. Der Controller kennt nur
vorübergehende Überlagerungen. `render_button` stellt Text ohne Icon bereits mit
automatischer Größe, Umbruch und Zentrierung dar; eine Skriptausgabe lässt sich als
`ButtonAppearance` ohne Icon unverändert darüber darstellen.

## Lösungsweg

**Ausführung:** Standardausgabe und -fehler gehen in unbenannte temporäre Dateien
(`tempfile.TemporaryFile`) statt in Pipes. Der vorhandene Abfrage-Timer liest sie nach
Prozessende. So braucht es keine Lese-Threads, volle Pipes können Skripte nicht
anhalten, und von einem Skript gestartete Kindprozesse können das Lesen nicht blockieren.

**Zeitplan:** Ein `QTimer` je Ausgabe-Button. Fällt ein Takt in einen laufenden
Durchgang, entfällt er. Es entsteht keine Warteschlange.

**Anzeige:** Der letzte Ausgabestand ist ein weiterer Grundzustand im Controller,
unabhängig vom Gerät und nie gespeichert.

## Schnittstellen und Daten

### `actions.py`

`OutputAction`, `type: "output"`, mit `path: str = ""`, `arguments: str = ""` und
`interval: int = 5`. Gültig sind ganze Zahlen von 1 bis 86400, keine Booleschen Werte.
Nach ADR-0008 bleibt die Schema-Version 3.

### `runner.py`

- `ActionResult` erhält `output: bytes | None = None`.
- `OutputAction` startet wie ein Skript, zusätzlich mit erfasster Ausgabe und einem
  Zeitlimit von 10 Sekunden. Danach die gesamte Prozessgruppe mit `os.killpg` und
  `SIGKILL` beenden und den Prozess einsammeln; Meldung „Zeitüberschreitung nach
  10 Sekunden“.
- Überschreitet die Ausgabe 1 MiB, ebenso abbrechen, Meldung „Ausgabe ist zu groß“.
  Das schützt den temporären Speicher vor endlos schreibenden Skripten.
- Bei Exit-Code ungleich 0 die ersten 500 Zeichen der Fehlerausgabe an die Meldung anhängen.
- `forget` und `shutdown` beenden Ausgabe-Skripte samt Prozessgruppe. Mit „Skript
  starten“ gestartete Skripte laufen wie bisher weiter.

### `src/openloupe/script_output.py` (neu)

`parse_output(data: bytes) -> ScriptOutput` mit `text: str`, `background: str | None`,
`foreground: str | None` und `warnings: tuple[str, ...]`. Reine Funktion ohne Qt-Widgets:

- UTF-8 dekodieren, ungültige Bytes ersetzen, `\r\n` zu `\n`, Zeilenumbrüche am Ende entfernen.
- Ergibt die Ausgabe ein JSON-Objekt, gelten nur `text`, `background` und `foreground`.
  Alles andere, auch gültige JSON-Zahlen oder -Listen, ist wörtlicher Text. Auch
  `RecursionError` bei tief verschachtelter Ausgabe führt zu Klartext.
- Falsche Typen und ungültige Farben (`normalize_color`) wie fehlende Angaben behandeln
  und als Warnung nennen. Unbekannte Felder ohne Warnung ignorieren.

### `action_controller.py`

- Ausgabestand je Button: noch kein Ergebnis, letzter erfolgreicher `ScriptOutput` oder Fehler.
- `displayed_appearance(index, appearance) -> ButtonAppearance`:
  - keine Ausgabe-Aktion: Gestaltung unverändert
  - noch kein Ergebnis oder unvollständige Aktion: Hintergrund ohne Text und Icon
  - Ergebnis: Text und Farben des Skripts; fehlende Farben aus `appearance`. Bleibt
    `foreground` leer, richtet sich die Automatik nach dem gezeigten Hintergrund.
  - Fehler: Text „Fehler“ in den eingestellten Farben, bis ein Lauf gelingt
- Start des Zeitplans mit sofortigem ersten Lauf beim Programmstart und nach Änderung
  der Aktion. Eine Änderung verwirft den bisherigen Stand und beendet den laufenden
  Durchgang. Reine Farbänderungen lösen keinen Lauf aus, sondern nur neue Darstellung.
- `touch` und `execute` starten sofort, falls nichts läuft, und beginnen das Intervall
  neu. Die 3-Sekunden-Fehleranzeige aus 002-02 gilt nicht für Ausgabe-Aktionen.
- Status: Zeitpunkt des letzten Erfolgs oder Fehlerursache, dazu Warnungen. Nur die
  Statuszeile aktualisieren, damit laufende Eingaben in der Seitenleiste erhalten bleiben.

### `action_editor.py` und Seitenleiste

- Typ „Skriptausgabe anzeigen“ mit Pfad, Argumenten und Intervall als `QSpinBox`
  (1 bis 86400, Suffix „ s“, `keyboardTracking` aus).
- Bei diesem Typ Textfeld und Icon-Bereich ausblenden, Hintergrund und Schriftfarbe
  einschließlich Automatik bleiben. In `ButtonTextEditor` dafür den Textteil getrennt
  ausblendbar machen. Offene Icon-Dialoge vorher schließen.
- Passt die Ausgabe nicht auf den Button, erscheint der Hinweis in der Statuszeile. Der
  Hinweis am Textfeld bezieht sich weiter auf den gespeicherten Text.

## Umsetzungsschritte

1. `OutputAction` in `actions.py` samt Konfigurationstests.
2. Ausgabe, Zeitlimit und Gruppenabbruch in `runner.py`.
3. `script_output.py` mit `tests/test_script_output.py` (neu).
4. Ausgabestand und Zeitplan in `action_controller.py`; `refresh_display` nutzt
   `displayed_appearance`.
5. Editor und Seitenleiste erweitern.
6. README: Einrichtung, JSON-Format mit Beispiel, Zeitlimit, Fehlerverhalten und ein
   kurzes, unter macOS und Linux lauffähiges Beispielskript.

## Tests und Abnahme

- **A1, AK1:** GUI-Test über alle vier Typen: nur passende Felder sichtbar, andere
  Buttons unverändert, Klick auf die Vorschau startet nichts.
- **A5:** Startfehler aus 002-01 gelten auch für Ausgabe-Skripte.
- **A7, AK8:** Nach dem Schließen existiert der Prozess eines Ausgabe-Skripts samt
  Kindprozess nicht mehr; Programm und Skript laufen weiter.
- **A8, AK9, AK10:** Controller-Tests mit ersetzter Uhr oder direkt ausgelösten Takten:
  keine zweite Instanz, Antippen startet sofort, Grenzen des Intervalls. AK9 einmal
  manuell mit einem Uhrzeit-Skript bei 2 und 60 Sekunden.
- **A9, AK11:** Kachel der Ausgabe „CPU\n42 %“ ist identisch mit festem Text gleichen Inhalts.
- **A10, AK12:** `test_script_output.py` für JSON-Objekt, unvollständiges JSON, Zahl,
  Liste, falsche Typen, ungültige Farbe, leere Ausgabe, Umlaute und ungültiges UTF-8.
  Controller: Farben fallen beim nächsten Klartext zurück; Konfigurationsdatei bleibt gleich.
- **A11, AK13:** Icon und Text überstehen Umstellung, Neustart und Rückkehr zu „Keine“.
- **A12, AK14:** Exit-Code 1, fehlende Datei und Zeitüberschreitung (Limit im Test
  verkürzt) zeigen „Fehler“ mit Ursache; der nächste erfolgreiche Lauf ersetzt ihn. Der
  Abbruch erfasst einen Kindprozess mit.
- **A13, AK15:** Ohne Gerät ändern sich Vorschau und `tiles`. Der vorhandene Test für
  erneutes Verbinden belegt die vollständige Übertragung; einmal am Gerät prüfen.
- **A16, AK18:** „Jetzt ausführen“ für alle drei Typen mit Erfolg und Fehler.
- **A17, AK19:** Roundtrip aller Typen über einen Neustart der `MainWindow`.
- **AK21:** Während ein hängendes Skript läuft, verarbeitet die Ereignisschleife weiter
  Ereignisse, und ein anderer Button wird ausgeführt.
- Hinweis: Tests dürfen sich nicht auf `/bin/bash` oder `/usr/bin/env` verlassen, siehe
  002-01. Befehle wie dort; bekannte Altfehler stehen in der [Übersicht](README.md).

## Nicht Teil dieses Plans

App-Liste (002-04), Bilder oder Icons aus Skripten, einstellbares Zeitlimit und
mitgelieferte Systemwerte.

## Risiken

- `render_button` wandelt Pixel einzeln in Python um und läuft im GUI-Thread. Mit 15
  Ausgabe-Buttons bei 1 Sekunde Intervall die Bedienbarkeit prüfen. Stockt sie, zuerst
  `_rgb565` beschleunigen, nicht das Threading ändern. Bei unverändertem Ausgabestand
  gar nicht erst neu rendern.
