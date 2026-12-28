---
id: 003-02
title: Tastenkürzel halten, solange der Finger aufliegt
status: umgesetzt
depends_on: [003-01]          # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/003-tastenkuerzel-ausfuehren.md
covers: [A1, A6, A7, A8, A13, A14, AK1, AK7, AK8, AK9, AK15, AK16] # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0003, ADR-0004, ADR-0005, ADR-0008] # bei der Umsetzung zu beachten
base_commit: 259edb2          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-26
---

# 003-02: Tastenkürzel halten, solange der Finger aufliegt

## Ergebnis

Ein Button mit „Halten“ hält sein Tastenkürzel vom Berühren bis zum Abheben und lässt es
auch bei Verbindungsabbruch, Aktionswechsel und Schließen sicher los.

## Voraussetzungen

- 003-01 liefert `ShortcutAction` mit `mode` `once` und `hold` in `actions.py`,
  `Keyboard.press`, `release` und `tap` in `keyboard.py` sowie `ShortcutTrigger` mit
  `touch`, `test`, `forget` und `shutdown` in `shortcut_trigger.py`. Die Felder der
  Seitenleiste liegen in `ShortcutFields` in `shortcut_editor.py`.

## Zuerst lesen

- Spec 003, ADR-0003 und ADR-0004.
- `src/openloupe/protocol.py`: `LiveS._track_touch`, `take_touches`.
- `src/openloupe/device.py`: `DeviceWorker.run`, `_report_touches`.
- `src/openloupe/action_controller.py`: `_TemporaryState`, `touch`, `highlighted`.
- `src/openloupe/gui.py`: Verbindung der Worker-Signale, `closeEvent`.
- `tests/fake_device.py`, `tests/test_protocol.py`, `tests/test_device.py`.

## Ausgangslage im Code

`LiveS` liest `TOUCH_END` bereits, gibt damit aber nur die Touch-ID frei. `take_touches`
liefert die Indizes begonnener Berührungen, `DeviceWorker.touched` meldet sie einzeln.
Bewegungen auf andere Flächen lösen schon heute nichts aus.

## Lösungsweg

Beginn und Ende laufen als eine geordnete Ereignisfolge durch denselben Weg. Zwei
getrennte Listen könnten ein kurzes Antippen als Ende vor Beginn melden. Das Ende
gehört immer zu der Fläche, auf der die Berührung begann.

## Schnittstellen und Daten

- `protocol.py`: `TouchEvent(key: int, pressed: bool)` als `NamedTuple`;
  `LiveS.take_touches() -> list[TouchEvent]`. Aktive Touch-IDs merken sich ihre
  Startfläche, Berührungen aus dem Rand `None`. Liegen mehrere Finger auf derselben
  Startfläche, meldet jeder seinen Beginn wie bisher, das Ende erst der letzte.
- `device.py`: zusätzlich `released = Signal(int)`. Der Worker merkt sich berührte Flächen
  und meldet sie nach jedem Verbindungsende im `finally` von `run` als losgelassen, auch
  beim Stoppen.
- `ActionController.release(index)`, verbunden mit `worker.released`. Für andere
  Aktionen und „Einmal“ ohne Wirkung.
- `ShortcutTrigger.touch` ruft bei `hold` `Keyboard.press` auf. Ein erneuter Beginn auf
  einem schon gehaltenen Button ändert nichts. `release(index)` lässt los. `test` hält
  bei `hold` 1 Sekunde. Ein Loslassen am Gerät beendet keinen laufenden Test.
- **Aufleuchten:** `highlighted(index)` gilt, solange der Button gehalten wird, mindestens
  aber die üblichen 200 ms. Scheitert das Drücken, endet es sofort zugunsten der
  Fehleranzeige. Vibriert wird nur beim Beginn.
- **Reihenfolge beim Schließen:** `ActionController.shutdown()` lässt los und wartet auf das
  Ende des Tastatur-Threads, bevor der Worker stoppt. `closeEvent` ruft es heute schon
  zuerst auf.
- Ausgewählte Auslöseart im Editor als Auswahl „Einmal“ und „Halten, solange berührt“,
  Vorgabe „Einmal“. Ein Wechsel der Auslöseart ist ein Aktionswechsel und lässt los.

## Umsetzungsschritte

1. `protocol.py` und `tests/fake_device.py` auf `TouchEvent` umstellen, vorhandene
   Touch-Tests anpassen.
2. `device.py` um `released` und das Loslassen bei Verbindungsende erweitern.
3. `ShortcutTrigger` und `ActionController` um Halten und Aufleuchten erweitern.
4. `gui.py` verbinden, Auslöseart in der Seitenleiste ergänzen.
5. README ergänzen. ADR-0004 samt Datum ergänzen: Auch das Ende einer Berührung wird
   einzeln, in Reihenfolge und bei Verbindungsverlust ersatzweise gemeldet.

## Tests und Abnahme

- **AK1:** GUI-Test für sichtbare Felder und Vorauswahl „Einmal“.
- **AK7:** `test_protocol.py`: Bewegung auf eine andere Fläche ergibt nur Ende der
  Startfläche; kurzes Antippen in einem Lesevorgang ergibt Beginn vor Ende; Ereignisse
  während eines Befehls bleiben geordnet. Am Gerät wiederholen.
- **AK8:** `test_device.py`: Lese- und Schreibfehler sowie Stopp während einer Berührung
  melden `released` genau einmal. Controllertests für Aktionswechsel und Schließen.
  Am Gerät alle drei Fälle mit gehaltener Umschalttaste und einem Texteditor prüfen.
- **AK9:** Controllertest: Aufleuchten während des Haltens, eine Vibration, keine bei
  abgeschalteter Einstellung. Am Gerät ansehen und fühlen.
- **AK15:** Test mit verkürzten Zeiten für Countdown, Halten und Abbruch; manuell ohne
  Gerät in einem Texteditor.
- **AK16:** Roundtrip beider Auslösearten über Neustart; vorhandene Konfiguration ohne
  Änderung bytegleich.
- Zwei gleichzeitig gehaltene Buttons mit gemeinsamem Modifier: Er wird erst beim
  Abheben des letzten Fingers losgelassen.
- Befehle: `nix develop -c pytest`, `nix develop -c ruff check .`.

## Nicht Teil dieses Plans

Umschalten per Antippen (Nicht-Ziel der Spec), Aufnahme (003-03), macOS und Hex (003-04).

## Risiken

- **Ausbleibendes Ende-Paket:** Meldet das Gerät ein Abheben nicht, bliebe die Taste
  gedrückt. Deshalb am Gerät auch das Abheben am Rand, mit zwei Fingern und während
  laufender Skriptausgaben prüfen.
- **Verzögerung beim Kabelziehen:** Bemerkt der Worker den Abbruch erst beim
  Verbindungstest, dauert das Loslassen bis zu etwa 5 Sekunden. Dauert es länger, trägt
  der Lösungsweg nicht.
