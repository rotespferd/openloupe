---
id: 001-01
title: Farben in der Seitenleiste bearbeiten und Konfiguration erweitern
status: umgesetzt
depends_on: []                # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/001-touch-button-gestaltung.md
covers: [A11, AK14]           # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0007] # bei der Umsetzung zu beachten
base_commit: 064db55          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-16
---

# 001-01: Farben in der Seitenleiste bearbeiten und Konfiguration erweitern

## Ergebnis

Nutzer bearbeiten die Hintergrundfarbe des ausgewählten Buttons rechts und können
bestehende Farbdateien ohne Verlust in der auf Gestaltung vorbereiteten Anwendung nutzen.

## Zuerst lesen

- Spec, die im Kopf genannten ADRs einschließlich
  [ADR-0007](../../adr/0007-button-appearance-config-and-icon-identities.md).
- `src/openloupe/config.py`: Validierung, Ladefehler und atomarer Dateiaustausch.
- `src/openloupe/app.py`: Laden vor Erzeugung des Hauptfensters.
- `src/openloupe/gui.py`: `MainWindow`, `select_key`, `open_picker`, `persist`, `closeEvent`.
- `tests/test_config.py`, `tests/test_gui.py`, `tests/conftest.py`: vorhandene Testmuster.
- `src/openloupe/device.py`: vorerst unveränderte Übergabe der Hintergrundfarben.

## Ausgangslage im Code

`load_config` liefert ein Tupel von 15 Farben; nur Version 1 ist gültig.
`MainWindow` hält dieses Tupel, ein Klick öffnet unmittelbar `QColorDialog`.
Der bisherige Editor liegt unter dem Deck. `set_color` übernimmt Live-Vorschau,
Revision, Worker-Übergabe und einen 150-ms-Speichertimer. Abbrechen stellt die
Ausgangsfarbe wieder her. Beim Schließen verhindert ein Speicherfehler das Beenden.
Es gibt keine bestehenden Implementationspläne oder uncommitteten Änderungen.

## Lösungsweg

Das Modell wird zuerst vollständig auf die geplante Gestaltung vorbereitet, ohne
bereits Text- und Icon-Bearbeitung anzubieten. So benötigen Folgeschritte keinen
zweiten Formatwechsel. Die GUI hält einen unveränderlichen Gesamtstand; Updates
ersetzen genau ein Objekt und erhalten dessen übrige Eigenschaften.

Deck und rechter Editor erhalten einen horizontalen Container. `DeckGridLayout`
und die physische Anordnung bleiben erhalten. Ein Klick ruft nur `select_key` auf.
Die Seitenleiste bietet in diesem Schritt Hintergrundfarbe mit HEX-Eingabe und
explizitem Farbwähler. Erst spätere Pläne ergänzen funktionsfähige weitere Felder;
es gibt keine scheinbar bedienbaren Platzhalter.

## Schnittstellen und Daten

In `config.py` eine unveränderliche Dataclass `ButtonAppearance` einführen:

| Feld | Python-Wert | Standard |
| --- | --- | --- |
| `background` | normalisiertes `str` in `#RRGGBB` | `#202020` |
| `text` | `str`, unverändert einschließlich Leerraum | `""` |
| `icon` | `str` oder `None` | `None` |
| `foreground` | normalisiertes `str` oder `None` | `None` für Automatik |
| `text_position` | `Literal["above", "below"]` | `"below"` |

- `DEFAULT_BUTTONS: tuple[ButtonAppearance, ...]`, genau 15 Einträge.
- `load_config(path) -> tuple[ButtonAppearance, ...]` liest v1 oder v2.
- `save_config(path, buttons) -> None` schreibt ausschließlich v2.
- `validate_buttons(value) -> tuple[ButtonAppearance, ...]` validiert Typen,
  Anzahl, Farben und Positionswerte. `normalize_color` und `validate_colors`
  für Import und bisherigen Transport erhalten.
- v2: `{"version": 2, "device": "loupedeck-live-s", "buttons": [...]}`.
  Jedes Objekt enthält alle fünf Felder. Fehlende Pflichtfelder, falsche Typen,
  boolesche Versionswerte und unbekannte Geräte/Versionen sind `ConfigError`.
  Unbekannte zusätzliche Felder in v2 ablehnen, damit sie beim Schreiben nicht
  stillschweigend verloren gehen.
- Icon-Kennungen sind entweder `null` oder `<bibliothek>:<name>` mit den
  Bibliotheken `phosphor` und `simple-icons`; der Name ist nicht leer und enthält
  nur Kleinbuchstaben, Ziffern und Bindestriche. Katalogexistenz ist keine
  Schema-Validierung. Keine Dateipfade aus Konfigurationen öffnen.
- v1: bisherige Validierung beibehalten, Farben der Reihe nach übernehmen,
  übrige Felder mit Defaults ergänzen. Laden schreibt niemals. Bei unveränderter
  vorhandener Datei bleibt `dirty` falsch, auch beim Schließen; eine fehlende Datei
  wird wie bisher automatisch angelegt. Erst eine tatsächliche Bearbeitung einer
  vorhandenen v1-Datei führt zum atomaren Schreiben von v2.
- `MainWindow(config_path, buttons)` erhält das neue Tupel und verwendet eine
  zentrale Methode `set_button(index, appearance)` für echte Änderungen.
  `set_color` kann als dünner Adapter für die bisherigen Farbdialoge bleiben.
  Vorerst erhält `DeviceWorker` die abgeleiteten 15 `background`-Werte;
  dessen Übergabe wird in 001-02 auf Bilder erweitert.

Diese Übergabe liefert dem nächsten Plan ein vollständiges Datenmodell,
`MainWindow.buttons_config` als Sollzustand und `set_button` als gemeinsamen
Mutationspfad. `MainWindow.buttons` bleibt die Liste der 15 GUI-Widgets.

## Umsetzungsschritte

1. `config.py` um Modell, Defaults, v1-Import, strikte v2-Validierung und v2-Speicherung
   erweitern. Temporärdatei, `os.replace` und Fehlerweitergabe erhalten.
2. `app.py` und `gui.py` auf das Modell umstellen. Konfigurationsfehler weiterhin
   vor dem Fensterstart melden. `set_button` bündelt Revision, dirty-Status,
   Speichertimer und Ableitung der Farben für den bisherigen Worker.
3. In `gui.py` den Farbeditor rechts platzieren, Buttonklicks zur Auswahl machen
   und beim Selektionswechsel Feldsignale während des Befüllens blockieren.
   Auswahl/Fokus sichtbar halten, Nummern nur als GUI-Orientierung belassen.
4. Dialogcallbacks an den beim Öffnen festgehaltenen Index und das betroffene
   Farbfeld binden. Bei Auswahlwechsel einen offenen Dialog zurückweisen;
   Abbrechen stellt nur seine Ausgangsfarbe wieder her und überschreibt keine
   anderen Objekteigenschaften. Bestehende Live-Vorschau und HEX-Validierung erhalten.
5. Konfigurations- und GUI-Tests aktualisieren und die README für Bedienung,
   v2-Schema, Import sowie die Grenze älterer Programmversionen anpassen.

## Tests und Abnahme

- **AK14:** Version-1-Datei mit 15 verschiedenen Farben laden; Positionen und
  fehlende Inhalte prüfen. Unverändertes Öffnen/Schließen lässt die Datei bytegleich;
  nach Farbänderung und erneutem Laden sind alle übrigen Farben unverändert.
- `tests/test_config.py`: v2-Roundtrip aller Felder einschließlich Unicode,
  Fehler bei falschen Typen/Anzahl/Kennungen/Versionen; vorhandene Datei bei Lade-
  und Austauschfehler bytegleich erhalten. Den bisherigen v2-Ablehnungstest auf
  eine tatsächlich unbekannte Version umstellen, v2 mit falscher Form bleibt ungültig.
- `tests/test_gui.py`: Klick öffnet keinen Farbdialog; Auswahl und Farbbearbeitung
  isoliert pro Button; ungültige HEX-Zwischenstände werden nicht übernommen;
  Dialogabbruch und Auswahlwechsel stellen nur die richtige Farbe wieder her.
  Größenänderung mit Seitenleiste erhält quadratische, getrennte Touchflächen.
- Offline-Fixture in `tests/conftest.py`/`test_gui.py` weiter ohne echte Geräte;
  `protocol.discover` bleibt im GUI-Test ersetzt.
- Befehle im Repository, jeweils mit RTK: `uv run pytest`, `uv run ruff check .`.
  Die bestehende Testkonfiguration setzt Qt bereits auf `offscreen`.
- Manuell unter macOS und NixOS/Sway prüfen: rechte Seitenleiste, Farbdialog,
  HEX-Eingabe, kleine Fenstergröße. Unter Nix: `nix build` und `nix run .`.

## Nicht Teil dieses Plans

Text-Rasterung, neue Pixelübergabe und Vordergrundbedienung folgen in 001-02;
Icon-Katalog und vollständige Seitenleiste in 001-03. Keine Aktionen auf Touch-Eingaben.

## Risiken

Die Mindestbreite wächst durch die Seitenleiste; das Deck darf bei kleinen
Fenstern nicht kollabieren. Nach der ersten Änderung ist v2 für alte Programmversionen
nicht lesbar. Dies muss in der README ausdrücklich stehen.


## Abnahmestand am 2026-12-16

Die Umsetzungsschritte sind implementiert und committet. Der Nutzer hat den Plan
am 2026-12-16 nach der Anpassung des Auswahlrahmens als erledigt abgenommen und
den Merge nach `main` freigegeben. Status: `umgesetzt`. Die nachstehend benannten
Grenzen der Plattformprüfung bleiben dokumentiert; sie blockieren den Abschluss
auf ausdrücklichen Nutzerwunsch nicht.

| Kriterium | Nachweis | Ergebnis |
| --- | --- | --- |
| A11 | `test_v1_import_keeps_positions_and_never_writes`, `test_existing_v1_is_unchanged_until_edit_and_preserves_positions` | Erfüllt: 15 Farben positionsgleich importiert, Text und Icon leer; unveränderte Datei bytegleich, v2 erst nach Bearbeitung. |
| AK14 | Dieselben Tests prüfen auch die 15 Hintergrundfarben am Worker; `test_full_frame_maps_each_key_and_blacks_margins` prüft die unveränderte Geräte-Rasterung. | Automatisch erfüllt; keine erneute Sichtprüfung am realen Gerät durchgeführt. |

Ausgeführte Prüfungen (jeweils über RTK):

- `uv run pytest`: 57 erfolgreich; Ausgangsstand: 27 erfolgreich, keine Altfehler.
- `uv run ruff check .`: erfolgreich.
- `uv run ruff format --check` für geänderte Python-Dateien außer dem unverändert
  formatierten `app.py`: erfolgreich.
- `QT_QPA_PLATFORM=cocoa uv run pytest tests/test_gui.py`: alle 12 GUI-Tests
  erfolgreich, offline ohne echte Geräteerkennung. In der Sandbox scheiterte
  Cocoa zunächst an „no screens available“; außerhalb erfolgreich.
- `uv build --out-dir /private/tmp/openloupe-dist`: Wheel und Quelldistribution
  erfolgreich gebaut. Der erste Versuch scheiterte am gesperrten DNS der Sandbox;
  nach Freigabe des Build-Abhängigkeitsdownloads erfolgreich.
- Kleine Fenstergröße anhand einer Offscreen-Aufnahme geprüft: unter dieser
  Qt-Konfiguration Mindestgröße 819 × 512, Touchflächen mindestens 76 × 76,
  rechte Seitenleiste vollständig sichtbar und vom Deck getrennt.
- Gesamtdiff gegen `main` geprüft, `git diff --check` erfolgreich.

Nicht durch diese Umsetzung nachgewiesene Plattformprüfungen:

- Manuelle Bedienprüfung unter macOS: Farbdialog einschließlich Live-Vorschau,
  Abbrechen, Auswahlwechsel, HEX-Eingabe und kleine Fenstergröße. Die erfolgreichen
  Cocoa-Tests ersetzen diese menschliche Bedienprüfung nicht.
- NixOS/Sway: `nix build`, Start über `nix run .` und dieselbe Bedienprüfung.
  Beide Nix-Befehle wurden versucht; auf diesem Mac ist `nix` nicht installiert.

Abweichungen und Abwägungen:

- Die bestehenden Deck-Widgets liegen in `src/openloupe/deck.py`,
  damit `gui.py` auf Fenster, Auswahl und Bearbeitung beschränkt bleibt.
  Der Lesehinweis in 001-02 ist angepasst; die zugesagten Mutationsschnittstellen
  bleiben wie geplant. Der Auswahlrahmen ist auf Nutzerwunsch dauerhaft weiß
  und 4 Pixel breit, auch bei Tastaturfokus. Die gerenderte Darstellung wurde
  auf vier Hintergrundfarben geprüft; alle 57 Tests und Ruff bleiben erfolgreich.
- ADR-0007 deckt Datenmodell, Migration und dauerhafte Icon-Kennungen bereits ab.
  Kein neuer ADR erforderlich; dessen Nachweisabschnitt wurde aktualisiert.
- Kein Remote eingerichtet: Branch von lokalem `main` bei `f2ad47e` angelegt.
- Commits mit ausdrücklicher Nutzerfreigabe unsigniert; Git-Signaturkonfiguration
  unverändert. Merge nach `main` vom Nutzer freigegeben; kein Push.
