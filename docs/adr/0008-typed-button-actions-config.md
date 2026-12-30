---
status: accepted
date: 2026-12-27
---

# ADR-0008: Typisierte Button-Aktionen in Schema-Version 3

## Context and Problem Statement

[Spec 002](../specs/002-button-aktionen.md) weist jeder Touchfläche eine Aktion mit
eigenen Einstellungen zu und ergänzt eine globale Vibrationseinstellung. Das strikte
Schema 2 aus [ADR-0007](0007-button-appearance-config-and-icon-identities.md) lehnt
zusätzliche Felder ab. Künftige Aktionstypen sollen hinzukommen können, ohne dass
bestehende Belegungen migriert oder neu angelegt werden müssen.

## Considered Options

* Schema-Version 3 mit einem Aktionsobjekt pro Button, dessen Feld `type` den Typ
  und die zulässigen Felder bestimmt.
* Schema-Version 3 mit flachen, optionalen Feldern für alle Aktionen in jedem Button.
* Eine getrennte Datei für Aktionen neben der unveränderten Gestaltung in Version 2.

## Decision Outcome

Chosen option: „Schema-Version 3 mit einem Aktionsobjekt pro Button, dessen Feld
`type` den Typ und die zulässigen Felder bestimmt“, because damit jeder Typ für sich
prüfbar bleibt und neue Typen die Bedeutung vorhandener Daten nicht verändern.

- Das Dokument enthält `version: 3`, `device`, `vibration` und genau 15 `buttons`.
  Jeder Button behält die fünf Gestaltungsfelder aus Version 2 und erhält `action`.
- `action` enthält immer `type` und genau die Felder dieses Typs. Vorgesehen sind
  `none`, `program`, `script` und `output`, später ergänzt um `shortcut`. Gestaltung
  und Aktion sind unabhängig; ein Aktionswechsel löscht weder Text noch Icon.
- Programme werden entweder über eine plattformeigene Anwendungskennung
  (Desktop-Datei-ID unter Linux, Bundle-ID unter macOS) oder als freier Befehl
  gespeichert. Aufgelöste Programmpfade werden nicht gespeichert, da sie sich bei
  Updates ändern, unter NixOS bei jedem.
- Skripte werden als Dateipfad gespeichert, niemals als Skriptinhalt. Befehle und
  Argumente bleiben so erhalten, wie der Nutzer sie eingegeben hat.
- Tastenkürzel (`shortcut`, ergänzt mit [Spec 003](../specs/003-tastenkuerzel-ausfuehren.md))
  werden als **Tastenpositionen** nach `KeyboardEvent.code` gespeichert, etwa `KeyK` oder
  `AltRight`, nicht als Zeichen. Welches Zeichen eine Taste erzeugt, hängt vom Layout ab:
  Die rechte Alt-Taste heißt je nach Layout anders, und F13 gilt im üblichen Layout als
  `XF86Tools`. Positionen bezeichnen auch solche Tasten eindeutig und unterscheiden linke
  und rechte Modifier.
- Ein **neuer Aktionstyp** kommt ohne neue Schema-Version hinzu. Versionen, die ihn
  nicht kennen, lehnen die Datei ab und überschreiben sie nicht. Eine **Änderung an
  den Feldern eines bestehenden Typs** erfordert eine neue Schema-Version mit Import.
- Die Versionen 1 und 2 werden beim Laden im Arbeitsspeicher übersetzt, mit `none`
  für alle Aktionen und eingeschalteter Vibration. Wie bisher schreibt erst eine
  tatsächliche Änderung die neue Version.

### Consequences

* Good, because neue Typen ohne Migration bestehender Dateien ergänzt werden können.
* Good, because ungültige Kombinationen, etwa ein Intervall bei „Programm starten“,
  beim Laden auffallen.
* Good, because Anwendungskennungen Programmupdates überstehen.
* Bad, because ältere OpenLoupe-Versionen die Datei nach der ersten Änderung nicht
  mehr lesen können; eine Rückmigration gibt es nicht.
* Bad, because Anwendungskennungen und Pfade nicht zwischen macOS und Linux
  übertragbar sind.
* Bad, because ein Tastenkürzel nach einem Layoutwechsel dieselbe Taste, aber womöglich ein
  anderes Zeichen auslöst. Eine Umstellung auf Zeichen erforderte eine neue
  Schema-Version mit Import, und Positionen ließen sich dabei nur mit Kenntnis des
  jeweiligen Tastaturlayouts umrechnen.
* Bad, because eine Konfigurationsdatei nun auszuführende Befehle enthält. Fremde
  Konfigurationen sind deshalb wie fremde Skripte zu behandeln.

### Confirmation

`actions.py` definiert alle Typen samt strikter Feldprüfung, `config.py` Schema-Version 3 und den Import der Versionen 1 und 2.
`test_actions.py` und `test_config.py` prüfen den Roundtrip dieser Typen, die Ablehnung
unbekannter Typen und Felder ohne Änderung der Datei sowie den Import. `test_gui.py` und
`test_action_gui.py` prüfen, dass unverändertes Öffnen und Schließen Dateien der
Versionen 1 und 2 bytegleich lässt und erst eine Änderung Version 3 schreibt.

`output` kam mit [002-03](../plans/002-button-aktionen/03-skriptausgabe-anzeigen.md) wie
vorgesehen ohne neue Schema-Version hinzu.

`applications.py` löst Anwendungskennungen erst beim Start auf
([002-04](../plans/002-button-aktionen/04-installierte-programme.md)). `test_runner.py`
prüft, dass ein geänderter Startbefehl ohne neue Zuweisung gilt. Der Start am Gerät ist
zusätzlich unter macOS und NixOS/Sway manuell zu prüfen.

`shortcut` kam mit [003-01](../plans/003-tastenkuerzel/01-tastenkuerzel-unter-linux.md)
ebenfalls ohne neue Schema-Version hinzu. `test_actions.py` und `test_config.py` prüfen
Roundtrip, feste Reihenfolge und Ablehnung ungültiger Tasten. Dass Positionen wie
vorgesehen ankommen, wurde am 2026-12-27 unter KDE/Wayland mit einem Testfenster bestätigt,
das Keycodes anzeigt: eine einzelne Taste, Umschalt links + B, Strg + Umschalt + K, die
rechte Alt-Taste allein und F13. Unter macOS
([003-04](../plans/003-tastenkuerzel/04-tastenkuerzel-unter-macos.md)) bildet `keys.py` jede
Position zusätzlich auf den virtuellen Keycode ab; `test_keys.py` prüft deren Eindeutigkeit.
Positionen, die macOS nicht kennt, bleiben in der Datei erhalten. Am 2026-12-30 kamen dort
Control + Umschalt + K, eine einzelne Taste, die rechte Option-Taste allein und F13 wie
vorgesehen an. GNOME ist noch nicht geprüft.

## Pros and Cons of the Options

### Schema-Version 3 mit typisiertem Aktionsobjekt pro Button

* Good, because Typ und Einstellungen zusammen validiert und erweitert werden.
* Bad, because Laden und Speichern je Typ eine eigene Feldbeschreibung benötigen.

### Schema-Version 3 mit flachen, optionalen Feldern

* Good, because Laden und Speichern zunächst einfacher wären.
* Bad, because jeder neue Typ alle Buttons um Felder erweitert und damit wegen der
  strikten Prüfung jedes Mal eine neue Schema-Version erfordert.

### Getrennte Datei für Aktionen

* Good, because Version 2 für ältere Programmversionen lesbar bliebe.
* Bad, because zwei Dateien nicht gemeinsam atomar ersetzt werden können und ihre
  Zuordnung über Positionen auseinanderlaufen kann.

## More Information

Der Nutzer hat ADR-0008 am 2026-12-22 ausdrücklich freigegeben und die Speicherung von
Tasten als Position am 2026-12-26 bestätigt. Den Stand
der Umsetzung beschreibt der Abschnitt „Confirmation“.

Der ADR ergänzt [ADR-0002](0002-local-json-offline-configuration.md) und
[ADR-0007](0007-button-appearance-config-and-icon-identities.md), ohne sie abzulösen;
Gestaltungsfelder, Icon-Kennungen und atomares Speichern gelten weiter. Eine spätere
Umkehr erfordert die Migration vorhandener Benutzerdateien. Die konkreten Felder
stehen in den [Plänen zu Spec 002](../plans/002-button-aktionen/README.md).

Anlass zur Neubewertung wären mehrere Aktionen pro Button, Aktionen für Drehregler
und runde Tasten oder von Dritten bereitgestellte Aktionstypen.
