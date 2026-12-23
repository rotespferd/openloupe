---
id: 002-02
title: Aktionen am Gerät auslösen und rückmelden
status: in-arbeit
depends_on: [002-01]          # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/002-button-aktionen.md
covers: [A3, A6, A14, A15, AK3, AK7, AK16, AK17] # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0003, ADR-0004, ADR-0005, ADR-0008] # bei der Umsetzung zu beachten
base_commit: 641b83a          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-22
---

# 002-02: Aktionen am Gerät auslösen und rückmelden

## Ergebnis

Eine Berührung am Live S löst die zugewiesene Aktion genau einmal aus; der Button
leuchtet auf, das Gerät vibriert, und Fehler erscheinen kurz auf dem Button.

## Voraussetzungen

- 002-01 liefert `ActionRunner` in `runner.py` mit `run`, `is_running` und `finished`,
  `is_complete` in `actions.py`, `MainWindow.actions`, `set_action` und den
  Laufzeitstatus je Button sowie das gespeicherte Feld `vibration`.

## Zuerst lesen

- Spec 002, ADR-0003 und ADR-0004, besonders dessen Hinweis zu Aktionen.
- `src/openloupe/protocol.py`: `LiveS.command`, `_next_message`, `key_rectangle`.
- `src/openloupe/device.py`: Schleife in `DeviceWorker.run`.
- `src/openloupe/gui.py`: `set_button`, `synchronized`, `device_status`.
- `src/openloupe/rendering.py`: `render_button`, `_paint_content`.
- `tests/test_protocol.py` (`SerialSimulator`) und `tests/test_device.py`.
- Protokollreferenz [foxxyz/loupedeck](https://github.com/foxxyz/loupedeck):
  `constants.js` und `onTouch` in `device.js`.

## Ausgangslage im Code

`LiveS.command` liest nur, während es auf eine Bestätigung wartet, und verwirft alle
anderen Nachrichten. Im Leerlauf wartet der Worker auf seine `Condition` und liest
höchstens alle 3 Sekunden beim Verbindungstest. Berührungen kämen also spät an oder
gingen verloren. `MainWindow.tiles` entsteht direkt aus der gespeicherten Gestaltung;
eine vorübergehend andere Anzeige ist nicht vorgesehen.

## Lösungsweg

**Eingabe:** Der Geräte-Thread bleibt alleiniger Besitzer der Verbindung. `LiveS`
sammelt neue Berührungen auch während laufender Befehle in einer Liste. Der Worker
entnimmt sie und sendet je Berührung ein Qt-Signal. Eingereihte Signale fasst Qt nicht
zusammen; das Verfahren für Darstellungsstände aus ADR-0004 bleibt davon getrennt.

**Anzeige:** Gespeicherte und gezeigte Darstellung werden getrennt. Die Anzeige
entsteht aus Grundzustand und vorübergehender Überlagerung. Sie erhöht die Revision
und geht an den Worker, setzt aber niemals `dirty`.

**Zuständigkeit:** Ein eigener `ActionController` verbindet Berührung, Ausführung und
Überlagerungen, damit `gui.py` nicht zur Sammelstelle wird.

## Schnittstellen und Daten

### Protokoll, am Live S mit Firmware 0.1.4 geprüft

| Zweck | Befehl | Daten nach den drei Kopfbytes |
| --- | --- | --- |
| Berührung oder Bewegung | `0x4D` | Byte 0 Touch-ID, Byte 1–2 x, Byte 3–4 y (jeweils Big Endian), Byte 5 Messwert |
| Loslassen | `0x6D` | wie oben |
| Vibration | `0x1B` | ein Byte Muster, `0x01` für kurz |

Die Referenz liest Byte 5 als Touch-ID. Am Gerät ändert sich dieser Wert aber während
einer Berührung, vermutlich ist es Druck oder Kontaktfläche; zwei gleichzeitige Finger
unterscheiden sich in Byte 0. `0x1B` wird innerhalb von etwa 1 ms bestätigt.

Das Gerät sendet `0x4D` bei jeder Bewegung erneut. Nur das erste Paket einer noch nicht
aktiven Touch-ID gilt als Beginn; `0x6D` gibt sie frei. Bewegt sich der Finger auf eine
andere Fläche, löst diese nichts aus.

### `protocol.py`

- `key_at(x, y) -> int | None`: Umkehrung von `key_rectangle`; `None` außerhalb von
  x 15–464 und y 0–269.
- `LiveS.poll() -> None`: einmal lesen (höchstens das serielle Zeitlimit warten) und
  Nachrichten verarbeiten. Das serielle Zeitlimit auf 0,05 Sekunden senken.
- `LiveS.take_touches() -> list[int]`: gesammelte Berührungen entnehmen.
- `LiveS.vibrate() -> None`: sendet über `command`.
- `poll` und `command` verarbeiten Eingaben über dieselbe Methode. Zu kurze Pakete
  werden ignoriert. Aktive Touch-IDs beginnen je Verbindung leer.

### `device.py`

- `touched = Signal(int)`, `request_vibration() -> None`.
- Im Leerlauf ersetzt `device.poll()` das Warten auf die `Condition`. Neue
  Darstellungen werden dadurch bis zu 50 ms später gesendet, Berührungen sofort gelesen.
- Nach jedem `poll`, `draw`, `version` und `vibrate` die Berührungen entnehmen und melden.
- Mehrere noch nicht gesendete Vibrationswünsche ergeben eine Vibration. Beim Verbinden
  wird ein alter Wunsch verworfen; Berührungen werden nach Verbindungsverlust nicht nachgeholt.

### `rendering.py`

`render_button(..., highlighted: bool = False)`: legt über den fertigen Inhalt eine
Fläche in der Vordergrundfarbe mit 35 % Deckkraft. So ist das Aufleuchten auf hellen
und dunklen Buttons sichtbar, und Vorschau und Gerät bleiben gleich.

### `src/openloupe/action_controller.py` (neu)

`ActionController(QObject)` übernimmt `ActionRunner` und Laufzeitstatus aus `MainWindow`:

- `touch(index)`: bei „Keine“ oder unvollständiger Aktion nur den Hinweis im Status
  setzen, bei „Keine“ gar nichts. Sonst Aufleuchten, Vibration (falls eingeschaltet)
  und `execute`. Aufleuchten und Vibration erfolgen auch bei noch laufendem Skript.
- `execute(index)`: gemeinsamer Weg mit „Jetzt ausführen“, ohne Aufleuchten und Vibration.
- Signale `display_changed(int)` und `status_changed(int)`; Abfragen
  `display_error(index) -> bool`, `highlighted(index) -> bool`, `status(index) -> str`.
- Aufleuchten endet nach 200 ms, die Fehleranzeige nach 3 Sekunden. Ein erneutes
  Ereignis startet den jeweiligen Timer neu. Erfolgreiche Ausführung oder eine
  geänderte Aktion entfernt die Fehleranzeige sofort.

### `gui.py`

- `rendered` bleibt die Darstellung der gespeicherten Gestaltung und Grundlage der
  Hinweise in der Seitenleiste. Neu ist die gezeigte Darstellung, aus der
  `TouchButton`-Inhalt und `tiles` entstehen.
- `refresh_display(index)`: gezeigte Darstellung ermitteln, Vorschau setzen, Revision
  erhöhen, `worker.set_tiles`. Kein Speichern. `set_button` nutzt denselben Weg.
- Fehleranzeige: Text „Fehler“ ohne Icon in den Farben des Buttons.
- Die Übertragungszeile bezieht sich weiter auf Bearbeitungen: Die Revision der letzten
  Bearbeitung merken und ab einer Bestätigung `>=` dieser Revision als bestätigt melden.
  Laufzeitanzeigen ändern die Zeile nicht, sonst flackert sie.
- Schalter „Vibration beim Antippen“ in der Fußzeile; Änderung wird gespeichert.
- `closeEvent` stoppt zuerst den Controller, dann den Worker.

## Umsetzungsschritte

1. Mit einem temporären, nicht einzucheckenden Skript am Live S rohe Eingabepakete beim
   Tippen, Halten und Loslassen aufzeichnen und Befehl `0x1B` samt Bestätigung prüfen.
   Dafür den Nutzer um Mitwirkung bitten. Weicht das Gerät ab, die Tabelle oben anpassen.
   Ist kein Gerät verfügbar, nach Referenz umsetzen und AK3 und AK16 offen melden.
2. `protocol.py` um Eingaben und Vibration erweitern. `SerialSimulator` um Touch-Pakete
   ergänzen, auch mitten in einer Bestätigung.
3. `device.py` umstellen; Geräte-Attrappen in `test_device.py` um die neuen Methoden ergänzen.
4. `render_button` um `highlighted` erweitern.
5. `action_controller.py` anlegen, Runner und Status dorthin verschieben.
6. `gui.py`: Anzeige trennen, Vibrationsschalter, Verbindung der Signale.
7. README, Modul-Docstring in `protocol.py` und Hinweistexte der GUI aktualisieren.
   ADR-0003 (Eingaben und Vibration) und ADR-0004 (getrennter Weg für Berührungen,
   nichts wird zusammengefasst) samt Datum ergänzen, ohne deren Entscheidung zu ändern.

## Tests und Abnahme

- **A3, AK3:** `test_protocol.py`: mehrere `0x4D` mit gleicher ID ergeben eine
  Berührung, nach `0x6D` eine neue; Ereignisse während `command` gehen nicht verloren;
  Ecken und Ränder in `key_at`. `test_device.py`: zwei schnelle Berührungen ergeben zwei
  Signale, auch während einer Übertragung. Controller: „Keine“ löst nichts aus. Am Gerät
  Halten und Loslassen prüfen.
- **A6, AK7:** Zwei `touch`-Aufrufe während eines laufenden Skripts ergeben einen
  Start, nach dessen Ende ist ein weiterer möglich; ein anderer Button startet
  unabhängig. Am Gerät mit einem 30-Sekunden-Skript wiederholen.
- **A14, AK16:** Tests für Beginn und Ende des Aufleuchtens in Vorschau und Kachel,
  Vibration nur bei eingeschalteter Einstellung, Einstellung nach Neuladen erhalten.
  Am Gerät sehen und fühlen.
- **A15, AK17:** Fehlender Befehl und Exit-Code 1 zeigen „Fehler“; nach Ablauf sind die
  Pixel wieder identisch mit der Gestaltung. Ursache steht im Status.
- Laufzeitanzeigen setzen `dirty` nicht und lassen die Konfigurationsdatei bytegleich.
- Befehle wie in 002-01; bekannte Altfehler stehen in der [Übersicht](README.md).

## Nicht Teil dieses Plans

Skriptausgaben (002-03), App-Liste (002-04), Drehregler und runde Tasten.

## Risiken

- Bestätigt das Gerät Befehl `0x1B` nicht, läuft `command` in seine Zeitüberschreitung
  und trennt die Verbindung. Merkmal: Verbindungsfehler nach jeder Berührung. Dann
  Vibration ohne Warten auf Bestätigung senden und das in ADR-0003 festhalten.
- Eine laufende Vollbildübertragung verzögert die Reaktion. Sie tritt nur beim
  Verbinden auf; danach werden einzelne Flächen übertragen.
