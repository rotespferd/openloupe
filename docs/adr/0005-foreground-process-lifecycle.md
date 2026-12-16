---
status: accepted
date: 2026-12-16
---

# ADR-0005: Geräteverbindung an den Lebenszyklus der Desktop-Anwendung binden

## Context and Problem Statement

Der erste Prototyp soll eine überschaubare Desktop-Anwendung zur Farbkonfiguration
sein. Im Projektgespräch wurde vereinbart, beim Beenden die zuletzt angezeigten
Farben stehen zu lassen, soweit das Gerät dies zulässt, ohne einen Hintergrundprozess
weiterzuführen. Der Hardwaretest zeigte anschließend, dass das konkrete Live S
nach dem Schließen der Verbindung schwarz wird.

## Considered Options

* Die Geräteverbindung nur während der geöffneten Desktop-Anwendung halten.
* Einen Hintergrunddienst oder eine weiterlaufende Tray-Anwendung für die Verbindung verwenden.
* Eine dauerhaft im Gerät gespeicherte Darstellung voraussetzen.

## Decision Outcome

Chosen option: "Die Geräteverbindung nur während der geöffneten Desktop-Anwendung halten",
because dies dem vereinbarten Prozessmodell entspricht und für den aktuellen
Kommunikationsprototyp keine zusätzliche Dienstverwaltung erfordert.

Beim regulären Schließen wird die Konfiguration gespeichert, der Worker gestoppt
und die serielle Verbindung freigegeben. Es wird kein Löschbild gesendet.
`LiveS.close()` sendet eine Abschlussnachricht und schließt den Port.
Ein weiterlaufender Dienst, Autostart oder Tray-Modus wird nicht eingerichtet.

Das Schwarzwerden nach Verbindungsende wird als beobachtete Gerätegrenze akzeptiert.
Das gewünschte Farbbild wird beim nächsten Start aus der lokalen Konfiguration
wiederhergestellt. Sichtbare Farben bei geschlossener Anwendung werden für dieses
Gerät nicht zugesichert.

### Consequences

* Good, because kein unsichtbarer Prozess nach dem Schließen die USB-Verbindung weiter belegt.
* Good, because keine separaten Lebenszyklen für Dienst und GUI koordiniert werden müssen.
* Bad, because die Anwendung auf dem getesteten Gerät für eine dauerhafte Anzeige geöffnet bleiben muss.
* Bad, because ein späterer Betrieb unabhängig von der GUI eine neue Architekturentscheidung erfordert.

### Confirmation

[MainWindow.closeEvent()](../../src/openloupe/gui.py),
[DeviceWorker.stop()](../../src/openloupe/device.py) und
[LiveS.close()](../../src/openloupe/protocol.py) implementieren das gemeinsame Beenden.

Im Hardwaretest unter macOS zeigte das Live S mit gemeldeter Firmware 0.1.4 die
Farben während der laufenden GUI dauerhaft an. Der Benutzer bestätigte das
Schwarzwerden sowohl nach dem regulären Protokollabschluss als auch nach dem
Beenden des Testprozesses ohne Abschlussnachricht. Damit reichte allein das
Weglassen der Abschlussnachricht bei diesem Test nicht zum Erhalt der Anzeige.

Diese Sichtbeobachtung ist kein allgemeiner Nachweis über alle Geräte oder
Firmware-Versionen. Ein simulierter serieller Port kann das tatsächliche Displayverhalten
nach Verbindungsende nicht bestätigen; dafür bleibt ein manueller Hardwaretest erforderlich.

## Pros and Cons of the Options

### Die Geräteverbindung nur während der geöffneten Desktop-Anwendung halten

* Good, because Start und Ende der Geräteverbindung für den Benutzer nachvollziehbar sind.
* Bad, because die Darstellung an die laufende Anwendung gebunden sein kann.

### Einen Hintergrunddienst oder eine weiterlaufende Tray-Anwendung für die Verbindung verwenden

* Good, because die Verbindung ohne sichtbares Hauptfenster erhalten werden könnte.
* Bad, because Installations-, Beendigungs- und gegebenenfalls IPC-Verhalten zusätzlich
  entworfen werden müssten und das vereinbarte Prozessmodell verändert würde.

### Eine dauerhaft im Gerät gespeicherte Darstellung voraussetzen

* Good, because bei entsprechender Unterstützung keine laufende Anwendung für die Anzeige nötig wäre.
* Bad, because eine solche Funktion im Projekt nicht nachgewiesen oder implementiert wurde.

## More Information

Die Zusage „Farben stehen lassen“ war ausdrücklich an die Fähigkeiten des Geräts
gebunden. Das beobachtete Schwarzwerden ist eine Folge und keine aktiv implementierte
Funktion zum Leeren des Displays.
Siehe [ADR-0002](0002-local-json-offline-configuration.md) zur lokalen Wiederherstellung.
Bei der Anforderung „Anzeige oder Aktionen auch bei geschlossener GUI“ ist diese
Entscheidung neu zu bewerten.
