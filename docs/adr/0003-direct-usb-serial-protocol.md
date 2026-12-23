---
status: accepted
date: 2026-12-23
---

# ADR-0003: Direkte Geräteanbindung über USB-Seriell mit PySerial

## Context and Problem Statement

Der Prototyp soll statische Farben auf dem angeschlossenen Live S darstellen und
damit die tatsächliche Kommunikation unter macOS und später Linux erproben.
Die GUI soll dabei ohne die offizielle Loupedeck-/Logi-Software auskommen.
Für die erste Umsetzung werden nur Geräteerkennung, Verbindungsaufbau,
Firmware-Abfrage und Displayausgabe benötigt.

## Considered Options

* Einen begrenzten USB-Seriell-Protokolladapter in Python mit PySerial implementieren.
* Die bestehende Node.js-Bibliothek als zusätzliche Laufzeitkomponente einbinden.
* Die offizielle Herstellersoftware als notwendige Vermittlungsschicht verwenden.

## Decision Outcome

Chosen option: "Einen begrenzten USB-Seriell-Protokolladapter in Python mit PySerial implementieren",
because die benötigten Befehle innerhalb der gewählten Python-Anwendung umgesetzt
werden können und damit weder eine zweite Sprachlaufzeit noch die offizielle
Software zur Laufzeit erforderlich ist.

Die MIT-lizenzierte Bibliothek `foxxyz/loupedeck` dient als Protokollreferenz;
die übernommenen Grundlagen sind in den Fremdhinweisen ausgewiesen.
Die Erkennung beschränkt sich auf USB-Kennung `2ec2:0006`. Der Adapter implementiert
den WebSocket-artigen Handshake und die Rahmen über den seriellen Port, nicht
eine Netzwerk-WebSocket-Verbindung. Der erste Umfang ignorierte alle
Eingabeereignisse. Seit [Spec 002](../specs/002-button-aktionen.md) wertet der Adapter
Berührungen des Displays aus und sendet eine kurze Vibration; Drehregler und runde
Tasten bleiben ignoriert.

Das Display wird als RGB565-Framebuffer angesprochen. Die 15 Touchflächen sind
jeweils 90×90 Pixel groß; der erste sichtbare Bereich beginnt bei x=15 auf einem
480×270-Pixel-Display. Nach dem Verbindungsaufbau wird ein vollständiges Bild
geschrieben; spätere Änderungen können einzelne Flächen aktualisieren.

### Consequences

* Good, because die Gerätekommunikation in derselben Laufzeit wie die GUI bleibt.
* Good, because nur der für das aktuelle Modell benötigte Protokollumfang gepflegt wird.
* Bad, because Protokollparser und Firmware-Kompatibilität in OpenLoupe verantwortet werden müssen.
* Bad, because Geräte mit ausschließlich Netzwerktransport und andere Modelle nicht unterstützt werden.
* Bad, because RGB565 weniger Farbabstufungen als die RGB-Eingabe bietet.
* Bad, because ein von anderer Software belegter Port nicht gleichzeitig genutzt werden kann.

### Confirmation

[protocol.py](../../src/openloupe/protocol.py) und
[test_protocol.py](../../tests/test_protocol.py) belegen Erkennung, Framing,
Geometrie, Farbkonvertierung, fragmentierte Antworten, Bestätigungen und Fehlerfälle
an einem simulierten seriellen Gerät.

Am realen Live S unter macOS wurden Handshake, Firmware-Abfrage, vollständige
Farbübertragung und Aktualisierung einer einzelnen Fläche bestätigt. Das Gerät
meldet **0.1.4** und bietet trotzdem den seriellen Transport an. Die frühere Annahme,
USB-Seriell ausschließlich an Firmware 0.2.x zu erkennen, wurde dadurch widerlegt;
der Code sperrt Geräte nicht anhand dieser Versionsgrenze.
Diese Beobachtung bestätigt nicht pauschal andere Firmware-Versionen.

Am 2026-12-23 wurden am Live S mit Firmware 0.1.4 unter NixOS Verbindung, Bildausgabe
und rohe Touch-Pakete geprüft. `0x4D` meldet Beginn und jede Bewegung, `0x6D` das
Loslassen. Die Touch-ID steht abweichend von der Protokollreferenz in Datenbyte 0; der
dort als ID gelesene Wert in Byte 5 ändert sich während einer Berührung. Der
Vibrationsbefehl `0x1B` wird bestätigt und nutzt deshalb denselben Weg wie alle Befehle.

## Pros and Cons of the Options

### Einen begrenzten USB-Seriell-Protokolladapter in Python mit PySerial implementieren

* Good, because sich der Adapter unabhängig von Qt testen lässt.
* Bad, because zusätzliche Gerätefunktionen jeweils gezielt ergänzt und geprüft werden müssen.

### Die bestehende Node.js-Bibliothek als zusätzliche Laufzeitkomponente einbinden

* Good, because ein größerer bereits implementierter Geräteumfang verfügbar wäre.
* Bad, because die Python-Anwendung eine zusätzliche Laufzeit und eine Schnittstelle
  zwischen den Prozessen oder Laufzeiten benötigen würde.

### Die offizielle Herstellersoftware als notwendige Vermittlungsschicht verwenden

* Good, because Teile der Geräteanbindung gegebenenfalls beim Hersteller verblieben.
* Bad, because eine geeignete, auf beiden Zielplattformen verfügbare Schnittstelle
  im Projekt nicht nachgewiesen wurde und eine zusätzliche Laufzeitvoraussetzung entstünde.

## More Information

Siehe [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) zur Protokollreferenz.
Der blockierende `LogiPluginService` wurde für den autorisierten Hardwaretest beendet;
die Anwendung beendet konkurrierende Software nicht automatisch.
Bei weiteren Geräten oder einem erforderlichen anderen Transport ist die Adapterwahl neu zu bewerten.
