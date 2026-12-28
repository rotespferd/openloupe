---
status: accepted
date: 2026-12-27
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
Die GUI übergibt unter einem Lock ein unveränderliches Tupel der Darstellungen und eine
Revisionsnummer. Der Worker beendet die aktuelle Übertragung und verarbeitet
danach den zuletzt übergebenen Stand. Status und bestätigte Revisionen gelangen
über Qt-Signale zur GUI; der Worker verändert keine Widgets direkt.

Serielle Befehle werden nacheinander gesendet. Eine Antwort muss Befehl und
Transaktionsnummer entsprechen; fehlende Bestätigungen führen nach einem Timeout
zum Fehler und zu einem erneuten Verbindungsversuch. Nach jeder neuen Verbindung
wird der komplette Sollzustand gesendet. Die GUI meldet den aktuellen Stand erst
als übertragen, wenn dessen Revision bestätigt wurde. Regelmäßige Firmware-Abfragen
dienen auch der Erkennung einer unterbrochenen Verbindung.

Berührungen nehmen seit [Spec 002](../specs/002-button-aktionen.md) einen getrennten Weg
in Gegenrichtung: Im Leerlauf liest der Worker fortlaufend vom Gerät, und auch während
laufender Befehle eingehende Berührungen bleiben erhalten. Jede wird als eigenes,
eingereihtes Qt-Signal an die GUI gemeldet und **nie zusammengefasst**, damit jede
Berührung ihre Aktion genau einmal auslöst. Nach einem Verbindungsverlust werden
Berührungen nicht nachgeholt. Vibrationswünsche dürfen dagegen zusammenfallen, da sie
nur eine Rückmeldung sind.

Seit [Spec 003](../specs/003-tastenkuerzel-ausfuehren.md) meldet der Worker auch das
**Ende einer Berührung** einzeln. Beginn und Ende laufen als eine geordnete Ereignisfolge
durch denselben Weg, damit ein kurzes Antippen nie als Ende vor Beginn ankommt. Das Ende
gehört zu der Fläche, auf der die Berührung begann. Endet die Verbindung, meldet der Worker
ersatzweise das Ende aller noch andauernden Berührungen, damit keine Taste gedrückt bleibt.

### Consequences

* Good, because Gerätewartezeiten die GUI-Ereignisverarbeitung nicht belegen.
* Good, because nur ein Thread serielle Befehle absetzt und Antworten zuordnet.
* Good, because eine alte Bestätigung keinen neueren Farbstand als übertragen ausweist.
* Bad, because Thread-Lebenszyklus, Zustandsübergabe und Abbruch koordiniert werden müssen.
* Bad, because eine bereits begonnene Übertragung einen älteren Zustand noch kurz anzeigen kann.
* Bad, because dieses Zusammenfassen für genau einmal auszuführende Aktionen ungeeignet
  ist und Berührungen deshalb einen eigenen Weg benötigen.
* Bad, because der Worker im Leerlauf auf Eingaben wartet und neue Darstellungen dadurch
  bis zu 50 ms später sendet.

### Confirmation

[device.py](../../src/openloupe/device.py) trennt den Worker von
[gui.py](../../src/openloupe/gui.py) und [protocol.py](../../src/openloupe/protocol.py).
[test_device.py](../../tests/test_device.py) prüft Änderungen während einer Übertragung
und vollständiges Senden nach erneutem Verbindungsaufbau sowie einzeln gemeldete
Berührungen im Leerlauf und während einer Übertragung und deren ersatzweise gemeldetes Ende
bei Lese- und Schreibfehlern sowie beim Stoppen.
[test_gui.py](../../tests/test_gui.py) prüft das Verwerfen veralteter Revisionsbestätigungen.
[test_protocol.py](../../tests/test_protocol.py) prüft Antwortzuordnung, Timeouts und
die Reihenfolge von Beginn und Ende einer Berührung.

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
Das Zusammenfassen gilt nur für die Darstellung, nicht für Berührungen und deren Aktionen.
