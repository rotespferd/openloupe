---
status: accepted
date: 2026-12-16
---

# ADR-0007: Versionierte Button-Gestaltung mit dauerhaften Icon-Kennungen

## Context and Problem Statement

[Spec 001](../specs/001-touch-button-gestaltung.md) erweitert den gespeicherten
Sollzustand von 15 Farben um Text, Icon, Vordergrundfarbe und Textposition.
Die bisherige Anwendung kennt ausschließlich Schema-Version 1 und weist andere
Versionen zurück. Vorhandene Farbkonfigurationen müssen nutzbar bleiben; ausgewählte
Icons dürfen bei Katalogupdates nicht durch geänderte Reihenfolgen vertauscht werden.

Die lokale JSON-Datei und ihre Rolle aus
[ADR-0002](0002-local-json-offline-configuration.md) bleiben erhalten. Diese Entscheidung
ergänzt dessen vorgesehenen Mechanismus der Schemaentwicklung und löst keinen ADR ab.

## Considered Options

* Schema-Version 2 mit je einem Gestaltungsobjekt pro Button, Import von Version 1
  und bibliotheksbezogenen dauerhaften Icon-Kennungen.
* Version 1 um optionale, parallele Listen für Text und Icons erweitern.
* Fertige Button-Bilder anstelle der bearbeitbaren Gestaltung speichern.

## Decision Outcome

Chosen option: „Schema-Version 2 mit je einem Gestaltungsobjekt
pro Button, Import von Version 1 und bibliotheksbezogenen dauerhaften Icon-Kennungen“,
because damit Versionsgrenzen und die Zuordnung aller Eigenschaften ausdrücklich
bleiben und die Gestaltung nach einem Neustart weiter bearbeitbar ist.

- Das Dokument enthält `version: 2`, `device: "loupedeck-live-s"` und `buttons`
  mit genau 15 Objekten in der bisherigen Reihenfolge.
- Jedes Objekt enthält `background`, `text`, `icon`, `foreground` und
  `text_position`. `icon: null` bedeutet kein Icon, `foreground: null` die
  Kontrastautomatik. Textpositionen heißen `above` und `below`.
- Ein Icon wird als `phosphor:<name>` oder `simple-icons:<slug>` referenziert,
  niemals als Listenindex, absoluter Dateipfad oder Unicode-Codepunkt.
  Die Anwendung liefert einen festen Katalogstand mit; Stil und Bibliotheksversion
  gehören zum Ressourcenmanifest, nicht in jede Button-Konfiguration.
- Gültige Version-1-Dateien werden beim Laden verlustfrei im Arbeitsspeicher
  in diese Objekte übersetzt. Erst eine tatsächliche Änderung schreibt Version 2
  über den bestehenden atomaren Speichervorgang. Reines Öffnen und Schließen
  einer unveränderten Version-1-Datei migriert die Datei nicht.
- Unbekannte Schema-Versionen und strukturell ungültige Daten bleiben Fehler ohne
  Überschreiben der Datei. Eine syntaktisch gültige, aber im Katalog fehlende
  Icon-Kennung bleibt erhalten: Text und Hintergrund bleiben darstellbar, die
  Oberfläche weist auf das fehlende Icon hin. Kein stiller Austausch oder Verlust.
- Bei späteren Katalogupdates werden umbenannte Kennungen durch dokumentierte
  Zuordnungen weiter aufgelöst. Nicht mehr verfügbare Kennungen werden erhalten
  und gemeldet. Die Wahl eines anderen Symbols bleibt eine Nutzerentscheidung.

### Consequences

* Good, because jede Gestaltung ein vollständig prüfbarer und bearbeitbarer Zustand ist.
* Good, because vorhandene Farben ohne Positionsverlust übernommen werden können.
* Good, because Katalogsortierung und Dateianordnung die Icon-Auswahl nicht verändern.
* Bad, because alte OpenLoupe-Versionen nach der ersten Änderung Version 2 nicht
  lesen können. Eine automatische Rückmigration wird nicht angeboten.
* Bad, because Kennungen und Umbenennungszuordnungen künftig gepflegt werden müssen.
* Bad, because entfernte Logos als fehlend gemeldet werden können; die Anwendung
  kann ihre dauerhafte Verfügbarkeit unabhängig vom Bibliotheksanbieter nicht zusichern.

### Confirmation

`config.py` implementiert Version 2 einschließlich strikter Feldvalidierung,
Import von Version 1 und atomarem Austausch. `test_config.py` prüft alle Felder,
Unicode, Fehlerfälle und den Erhalt der bisherigen Datei. `test_gui.py` prüft,
dass unverändertes Öffnen und Schließen eine Version-1-Datei bytegleich lässt,
eine Bearbeitung Version 2 schreibt und alle anderen Farben sowie bereits
vorhandene Gestaltungsfelder erhält. `rendering.py` ergänzt in 001-02 die gemeinsame
90×90-Rasterung für Text und Hintergrund einschließlich Vordergrundautomatik und
Overflow. Vorschau und Gerätetransport erhalten dieselben Inhalte, der Worker nur
unveränderliche RGB565-Kacheln. `test_rendering.py`, `test_text_editor.py` und die
Transporttests prüfen dies ohne reale Hardware. Icons folgen in 001-03; die manuelle
Abnahme der Textdarstellung am Live S und unter NixOS/Sway steht noch aus.

Die Prüfungen fehlender und umbenannter Icons im Katalog sind weiterhin in
[001-03](../plans/001-touch-button-gestaltung/03-icons-und-kombination.md)
geplant. Syntaktisch gültige Kennungen werden bereits unabhängig von ihrer
Katalogexistenz erhalten; ein Katalog und dessen Hinweise sind noch nicht implementiert.

## Pros and Cons of the Options

### Schema-Version 2 mit Gestaltungsobjekten und dauerhaften Kennungen

* Good, because die alte Anwendung neue Dateien ausdrücklich zurückweist, statt
  zusätzliche Eigenschaften bei einer Farbänderung unbemerkt zu löschen.
* Bad, because ein Formatwechsel und eine langfristige Kennungspflege entstehen.

### Version 1 um parallele Listen erweitern

* Good, because das bestehende Farbfeld erhalten bliebe.
* Bad, because alte Programmversionen unbekannte Felder beim Speichern verlieren
  und mehrere Listen positionsgleich validiert werden müssten.

### Fertige Button-Bilder speichern

* Good, because die Ausgabe unabhängig von einer späteren Rendererversion erhalten bliebe.
* Bad, because Text, Textposition und Icon-Zuordnung daraus nicht zuverlässig
  wieder bearbeitbar wären und zusätzliche Quelldaten trotzdem benötigt würden.

## More Information

Der Nutzer hat ADR-0007 am 2026-12-16 ausdrücklich freigegeben. Die Annahme der
Entscheidung ist noch kein Nachweis ihrer Implementierung.

Die konkreten Feldtypen, Defaults und internen Übergaben stehen in den Plänen;
sie führen kein öffentliches Plugin-API ein. Die ernsthafte Bindung liegt in den
bereits gespeicherten Benutzerdateien und den darin referenzierten Icon-Kennungen.
Eine spätere Umkehr erfordert deren Migration und eine Übergangsstrategie für
bisherige Kennungen. Das rechtfertigt einen ergänzenden ADR.

Anlass zur Neubewertung wären benutzerimportierte Ressourcen oder mehrere
unabhängig aktualisierte Kataloge; beides wird hier nicht vorweggenommen.
