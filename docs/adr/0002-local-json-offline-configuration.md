---
status: accepted
date: 2026-12-16
---

# ADR-0002: Lokale JSON-Konfiguration als dauerhafter Sollzustand

## Context and Problem Statement

Farben sollen auch ohne angeschlossenes Gerät bearbeitet werden können und nach
einem Neustart wieder verfügbar sein. Im Projektgespräch wurde ausdrücklich eine
lokale JSON-Datei gewünscht. Eine dauerhafte Speicherung oder ein Rücklesen der
Konfiguration aus dem Live S wird nicht vorausgesetzt.

## Considered Options

* Eine lokale, versionierte JSON-Datei mit Bearbeitung unabhängig vom Gerät.
* Eine lokale Datenbank wie SQLite.
* Das Gerät als maßgeblichen Speicher verwenden und nur bei bestehender Verbindung bearbeiten.

## Decision Outcome

Chosen option: "Eine lokale, versionierte JSON-Datei mit Bearbeitung unabhängig vom Gerät",
because dies die explizite Formatvorgabe erfüllt und für eine Konfiguration mit
15 Farben ausreicht. Die Anwendung verwaltet den Sollzustand; das Gerät erhält
eine daraus abgeleitete Darstellung.

Das Schema enthält `version`, `device` und genau 15 Farben im Format `#RRGGBB`,
zeilenweise von oben links nach unten rechts. Farben werden normalisiert und beim
Laden validiert. Der Standardspeicherort folgt über `platformdirs` der Plattform;
`--config` erlaubt einen anderen Pfad. Änderungen werden automatisch gespeichert,
indem eine temporäre Datei im selben Verzeichnis atomar die Zieldatei ersetzt.

Der aktuelle Zustand liegt während der Bearbeitung im Arbeitsspeicher. Speicherung
und Geräteübertragung sind getrennte Vorgänge mit getrennten Statusanzeigen;
eine Gerätebestätigung bedeutet nicht, dass die Datei erfolgreich geschrieben wurde.
Beim Verbinden wird der vollständige aktuelle Sollzustand erneut übertragen.

### Consequences

* Good, because Offline-Bearbeitung und Wiederherstellung nach einem Neustart ohne Gerätespeicher funktionieren.
* Good, because das Format lesbar ist und das Versionsfeld spätere Schemaänderungen erkennbar macht.
* Good, because bei einem fehlgeschlagenen Dateiaustausch die vorherige Konfiguration erhalten bleibt.
* Bad, because kurze, noch nicht gespeicherte Änderungen bei einem Prozessabbruch verloren gehen können.
* Bad, because Schema-Migrationen noch nicht implementiert sind; unbekannte Versionen werden abgewiesen.
* Bad, because externe Dateiänderungen erst beim nächsten Start eingelesen werden
  und parallele Bearbeitung durch mehrere Instanzen nicht koordiniert wird.

### Confirmation

[config.py](../../src/openloupe/config.py) implementiert Validierung und Speicherung.
[test_config.py](../../tests/test_config.py) prüft fehlende Dateien, Roundtrip,
ungültige Konfigurationen und den Erhalt der alten Datei bei fehlgeschlagenem Austausch.
[test_gui.py](../../tests/test_gui.py) prüft Offline-Bearbeitung;
[test_device.py](../../tests/test_device.py) prüft das vollständige Senden nach erneutem Verbindungsaufbau.
Die atomare Ersetzung ist keine Zusage vollständiger Haltbarkeit bei jedem Stromausfallszenario.

## Pros and Cons of the Options

### Eine lokale, versionierte JSON-Datei mit Bearbeitung unabhängig vom Gerät

* Good, because sie direkt dem gewünschten Format und Offline-Verhalten entspricht.
* Bad, because Validierung, Schemaentwicklung und konkurrierende Schreibzugriffe selbst behandelt werden müssen.

### Eine lokale Datenbank wie SQLite

* Good, because Transaktionen und komplexere Datenbeziehungen unterstützt würden.
* Bad, because sie für den aktuellen Umfang zusätzliche Datenhaltungsstruktur einführt
  und die gewünschte JSON-Datei nicht unmittelbar bereitstellt.

### Das Gerät als maßgeblichen Speicher verwenden und nur bei bestehender Verbindung bearbeiten

* Good, because bei geeigneter Geräteunterstützung weniger lokale Zustandsverwaltung nötig wäre.
* Bad, because die verlangte Offline-Bearbeitung nicht erfüllt wird und entsprechende
  Gerätefunktionen im Prototyp weder implementiert noch nachgewiesen sind.

## More Information

Die Wahl von JSON und die Offline-Bearbeitung wurden im Projektgespräch ausdrücklich bestätigt.
[ADR-0004](0004-device-worker-and-state-synchronization.md) beschreibt die Synchronisation.
Bei mehreren Profilen, mehreren schreibenden Prozessen oder größeren Datenmodellen
sind Format und Zugriffsmodell neu zu bewerten.
