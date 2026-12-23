---
id: 002-04
title: Installierte Anwendungen suchen und starten
status: umgesetzt
depends_on: [002-02]          # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/002-button-aktionen.md
covers: [A4, AK4]             # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0001, ADR-0006, ADR-0008]    # bei der Umsetzung zu beachten
base_commit: 641b83a          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-22
---

# 002-04: Installierte Anwendungen suchen und starten

## Ergebnis

Nutzer wählen für „Programm starten“ eine installierte Anwendung aus einer
durchsuchbaren Liste und starten sie per Berührung, unter macOS wie unter Linux.

## Voraussetzungen

- 002-01 (über 002-02) liefert `ProgramAction` mit `app` und `command`, von denen
  höchstens eines gefüllt ist, `ActionRunner` und das Befehlsfeld in `ButtonActionEditor`.
- 002-02 liefert die Auslösung am Gerät, die AK4 verlangt.

## Zuerst lesen

- Spec 002 (A4 und Annahmen) und ADR-0008 zu Anwendungskennungen.
- `src/openloupe/runner.py`, `action_editor.py`, `actions.py`.
- `src/openloupe/icon_picker.py` und `tests/test_icon_picker.py`: Muster für
  Auswahldialog mit Suche.
- [Desktop Entry Specification](https://specifications.freedesktop.org/desktop-entry-spec/latest/),
  Abschnitte zu Desktop-Datei-ID und `Exec`.

## Ausgangslage im Code

`ProgramAction.app` wird bereits gespeichert, der Runner meldet dafür aber nur
„Anwendung nicht verfügbar“, und der Editor bietet ausschließlich den freien Befehl an.

## Lösungsweg

Ein Modul liefert die Liste und löst eine Kennung erst beim Start in ein Kommando auf.
So bleiben Zuweisungen gültig, wenn sich Programmpfade ändern, was unter NixOS bei jedem
Update geschieht. Die `.desktop`-Auswertung erfolgt selbst mit der Standardbibliothek:
Hilfsprogramme wie `gtk-launch` oder `gio` sind auf dem Zielsystem mit NixOS nicht
vorhanden, und der benötigte Umfang ist klein.

## Schnittstellen und Daten

### `src/openloupe/applications.py` (neu)

```python
@dataclass(frozen=True)
class Application:
    id: str
    name: str

@dataclass(frozen=True)
class LaunchCommand:
    argv: tuple[str, ...]
    cwd: Path | None

def installed_applications() -> tuple[Application, ...]: ...    # nach Name sortiert
def find_application(app_id: str) -> Application | None: ...
def launch_command(app_id: str) -> LaunchCommand: ...           # ApplicationError mit Meldung
```

**Linux**

- `applications/` rekursiv in `$XDG_DATA_HOME` (Standard `~/.local/share`), dann in
  `$XDG_DATA_DIRS` (Standard `/usr/local/share:/usr/share`). Die Kennung ist der relative
  Pfad mit `-` statt `/`, samt Endung `.desktop`. Der erste Fund gewinnt, auch wenn er
  die Anwendung mit `Hidden=true` ausblendet.
- Nur `Type=Application` mit `Exec`. Ausblenden bei `NoDisplay`, `Hidden`, nicht
  auffindbarem `TryExec` sowie unpassendem `OnlyShowIn` oder `NotShowIn` zu
  `$XDG_CURRENT_DESKTOP`. Eine bereits zugewiesene Anwendung mit `NoDisplay` bleibt startbar.
- Anzeigename aus `Name` in der Sprache des Systems, sonst `Name` ohne Sprachangabe.
- `Exec` nach Spezifikation zerlegen. `%f %F %u %U` und veraltete Codes entfernen, `%%`
  wird `%`, `%c` der Name, `%k` der Dateipfad, `%i` wird `--icon` mit Wert, falls vorhanden.
- `Terminal=true`: über `xdg-terminal-exec` starten, falls vorhanden. Sonst Fehler
  „Anwendung benötigt ein Terminal“ mit Hinweis auf den freien Befehl.
- `Path` aus dem Eintrag ist Teil der Startdefinition und bestimmt das
  Arbeitsverzeichnis. Fehlt es, gilt das Home-Verzeichnis.
- Einzelne defekte oder unlesbare Einträge überspringen, nie die gesamte Liste.

**macOS**

- `.app`-Bundles in `/Applications`, `~/Applications` und `/System/Applications` samt
  Unterordnern, ohne in Bundles abzusteigen.
- Kennung ist `CFBundleIdentifier` aus `Contents/Info.plist` (`plistlib`), Name ist
  `CFBundleDisplayName`, `CFBundleName` oder der Dateiname. Bundles ohne Kennung entfallen.
- Start über `open -b <Kennung>`.

### Runner, Editor und Dialog

- `runner.py`: Bei `app` das Kommando auflösen und wie einen Befehl starten. Da `open`
  Fehler über seinen Exit-Code meldet, diesen unter macOS nur für `open` auswerten.
- `src/openloupe/app_picker.py` (neu): Dialog mit Suchfeld, Liste, „Auswählen“ und
  „Abbrechen“. Groß- und Kleinschreibung spielt keine Rolle, alle Suchwörter müssen
  vorkommen, fehlende Treffer werden gemeldet. Erst Auswählen ändert die Zuweisung. Die
  Liste wird bei jedem Öffnen neu gelesen.
- `action_editor.py`: „Anwendung auswählen …“ neben dem freien Befehl. Eine Auswahl
  leert den Befehl, ein eingegebener Befehl entfernt die Anwendung. Die gewählte
  Anwendung erscheint mit Namen; ist sie nicht mehr installiert, erscheint die Kennung
  mit Hinweis, und die Zuweisung bleibt gespeichert.

## Umsetzungsschritte

1. `applications.py` für Linux mit `tests/test_applications.py` (neu).
2. macOS-Zweig, mit nachgebildeten Bundles auch unter Linux testbar.
3. Auflösung im Runner.
4. `app_picker.py` und Editor mit GUI-Tests.
5. README um Auswahl, Quellen der Liste und Terminal-Anwendungen ergänzen.

## Tests und Abnahme

- **A4:** `test_applications.py` mit eigenen `XDG_*`-Verzeichnissen in `tmp_path`:
  Vorrang gleicher Kennungen, Ausblenden, Sprachwahl, Anführungszeichen und Feldcodes
  in `Exec`, defekter Eintrag, `Path`, `Terminal` mit und ohne Starter. macOS:
  Bundle-Suche und Befehlszeile. Auflösen erst beim Start: `Exec` nach der Zuweisung
  ändern, der neue Befehl wird ausgeführt.
- GUI: Suche, keine Treffer, Abbrechen ohne Änderung, gegenseitiges Ersetzen von
  Anwendung und Befehl, nicht mehr installierte Anwendung.
- **AK4 manuell am Gerät:** Unter NixOS mit `nix run .` eine Qt-Anwendung, eine andere
  Anwendung und, falls vorhanden, eine Flatpak-Anwendung suchen, zuweisen und
  antippen. Unter macOS eine Anwendung aus `/Applications` und eine aus `/System/Applications`.
- Befehle wie in 002-01; bekannte Altfehler stehen in der [Übersicht](README.md).

## Nicht Teil dieses Plans

Programmsymbole in der Liste, automatische Übernahme von Name oder Icon auf den Button,
Öffnen von Dateien mit einer Anwendung und Aktivierung über D-Bus.

## Risiken

- Einträge, die nur über D-Bus startbar sind und kein `Exec` haben, fehlen in der
  Liste. Sie sind selten; der freie Befehl bleibt als Ausweg.
