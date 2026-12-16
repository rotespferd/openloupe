---
status: accepted
date: 2026-12-16
---

# ADR-0004: Ein Geräte-Thread mit Bestätigungen und aktuellen Farbständen

## Context and Problem Statement

Verbindungsaufbau, Geräteantworten und USB-Fehler dürfen die Farbauswahl und
Offline-Bearbeitung nicht blockieren. Der Farbwähler kann während einer laufenden
Übertragung weitere Änderungen erzeugen. Für statische Farben ist der neueste
Sollzustand entscheidend; jede kurzzeitig gewählte Zwischenfarbe muss nicht erscheinen.

## Considered Options

* Einen Geräte-Thread als alleinigen Besitzer der Verbindung mit zusammengefassten Farbständen verwenden.
* Synchrone Gerätezugriffe im GUI-Thread ausführen.
* Jede Farbänderung einzeln in eine vollständig abzuarbeitende Warteschlange aufnehmen.
* Einen separaten Geräteprozess mit Interprozesskommunikation verwenden.

## Decision Outcome

Chosen option: "Einen Geräte-Thread als alleinigen Besitzer der Verbindung mit zusammengefassten Farbständen verwenden",
because damit blockierende serielle Zugriffe von der GUI getrennt bleiben und
veraltete Zwischenstände keinen wachsenden Übertragungsrückstand erzeugen.

`DeviceWorker` läuft als `QThread` und verwaltet die Verbindung zu `LiveS`.
Die GUI übergibt unter einer `Condition` ein unveränderliches Farbtupel und eine
Revisionsnummer. Der Worker beendet die aktuelle Übertragung und verarbeitet
danach den zuletzt übergebenen Stand. Status und bestätigte Revisionen gelangen
über Qt-Signale zur GUI; der Worker verändert keine Widgets direkt.

Serielle Befehle werden nacheinander gesendet. Eine Antwort muss Befehl und
Transaktionsnummer entsprechen; fehlende Bestätigungen führen nach einem Timeout
zum Fehler und zu einem erneuten Verbindungsversuch. Nach jeder neuen Verbindung
wird der komplette Sollzustand gesendet. Die GUI meldet den aktuellen Stand erst
als übertragen, wenn dessen Revision bestätigt wurde. Regelmäßige Firmware-Abfragen
dienen auch der Erkennung einer unterbrochenen Verbindung.

### Consequences

* Good, because Gerätewartezeiten die GUI-Ereignisverarbeitung nicht belegen.
* Good, because nur ein Thread serielle Befehle absetzt und Antworten zuordnet.
* Good, because eine alte Bestätigung keinen neueren Farbstand als übertragen ausweist.
* Bad, because Thread-Lebenszyklus, Zustandsübergabe und Abbruch koordiniert werden müssen.
* Bad, because eine bereits begonnene Übertragung einen älteren Zustand noch kurz anzeigen kann.
* Bad, because dieses Zusammenfassen für zukünftige Aktionen, die genau einmal
  ausgeführt werden müssen, ungeeignet ist und dafür neu bewertet werden müsste.

### Confirmation

[device.py](../../src/openloupe/device.py) trennt den Worker von
[gui.py](../../src/openloupe/gui.py) und [protocol.py](../../src/openloupe/protocol.py).
[test_device.py](../../tests/test_device.py) prüft Änderungen während einer Übertragung
und vollständiges Senden nach erneutem Verbindungsaufbau.
[test_gui.py](../../tests/test_gui.py) prüft das Verwerfen veralteter Revisionsbestätigungen.
[test_protocol.py](../../tests/test_protocol.py) prüft Antwortzuordnung und Timeouts.

Die Worker-Tests rufen `run()` direkt auf und prüfen die Zustandslogik deterministisch;
sie belegen keine vollständige Abdeckung echter Thread-Rennen. Die stabile Anzeige
bei laufender Anwendung wurde zusätzlich am realen Gerät bestätigt.

## Pros and Cons of the Options

### Einen Geräte-Thread als alleinigen Besitzer der Verbindung mit zusammengefassten Farbständen verwenden

* Good, because I/O und UI getrennt sind, ohne einen zusätzlichen Prozess einzuführen.
* Bad, because Zwischenfarben bewusst ausgelassen werden können.

### Synchrone Gerätezugriffe im GUI-Thread ausführen

* Good, because keine Übergabe zwischen Threads nötig wäre.
* Bad, because Verbindungsaufbau und Antwort-Timeouts die Oberfläche blockieren würden.

### Jede Farbänderung einzeln in eine vollständig abzuarbeitende Warteschlange aufnehmen

* Good, because die Reihenfolge sämtlicher Zwischenstände erhalten bliebe.
* Bad, because schnelle Picker-Änderungen die Darstellung des neuesten Zustands verzögern könnten.

### Einen separaten Geräteprozess mit Interprozesskommunikation verwenden

* Good, because sich GUI und Geräteanbindung stärker voneinander isolieren ließen.
* Bad, because Prozessüberwachung, Zustandsaustausch und ein zusätzliches Kommunikationsprotokoll nötig wären.

## More Information

[ADR-0002](0002-local-json-offline-configuration.md) definiert den Sollzustand,
[ADR-0003](0003-direct-usb-serial-protocol.md) den Transport und
[ADR-0005](0005-foreground-process-lifecycle.md) den Verbindungslebenszyklus.
Die Entscheidung gilt für statische Darstellung, nicht automatisch für eine spätere Aktionsverarbeitung.
