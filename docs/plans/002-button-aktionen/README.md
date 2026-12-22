# 002: Pläne zu Button-Aktionen und Skriptausgaben

- Spec: [002-button-aktionen](../../specs/002-button-aktionen.md)
- Code-Stand der Planung: `641b83a`.
- Aufgeteilt, weil Konfiguration mit Prozessstart, Touch-Eingabe am Gerät,
  wiederkehrende Skriptausgaben und die plattformabhängige App-Liste jeweils eigene
  Fehlerfälle haben und getrennt prüfbar sind.

| Plan | Ergebnis | Covers | Depends on |
| --- | --- | --- | --- |
| [002-01](01-aktionen-konfigurieren-und-testen.md) | Befehle und Skripte zuweisen, speichern und aus der Anwendung ausführen | A2, A18, AK2, AK5, AK6, AK20 | keine |
| [002-02](02-touch-ausloesung-und-rueckmeldung.md) | Aktionen am Gerät auslösen, mit Aufleuchten, Vibration und Fehleranzeige | A3, A6, A14, A15, AK3, AK7, AK16, AK17 | 002-01 |
| [002-03](03-skriptausgabe-anzeigen.md) | Skriptausgaben regelmäßig aktualisiert anzeigen | A1, A5, A7, A8, A9, A10, A11, A12, A13, A16, A17, AK1, AK8, AK9, AK10, AK11, AK12, AK13, AK14, AK15, AK18, AK19, AK21 | 002-02 |
| [002-04](04-installierte-programme.md) | Installierte Anwendungen suchen, zuweisen und starten | A4, AK4 | 002-02 |

## Reihenfolge

1. 002-01; ADR-0008 ist akzeptiert
2. 002-02
3. 002-03 und 002-04 in beliebiger Reihenfolge, aber nacheinander

Jeder Schritt hinterlässt eine startbare Anwendung. Noch nicht umgesetzte Aktionen
und Einstellungen werden bis dahin nicht angeboten.

## Überschneidungen

002-03 und 002-04 hängen nicht voneinander ab, ändern aber beide `actions.py`,
`runner.py`, `action_editor.py` und die README. Sie sollten nicht parallel laufen.

## ADR-Prüfung

- **Neu akzeptiert:** [ADR-0008](../../adr/0008-typed-button-actions-config.md).
  Schema 3 bindet vorhandene Benutzerdateien an ein Aktionsformat; eine Umkehr
  erfordert deren Migration. Alle vier Pläne bauen darauf auf. Der Nutzer
  hat ihn am 2026-12-22 freigegeben.
- **Zu ergänzen, nicht abzulösen (in 002-02):** ADR-0003 beschreibt, dass
  Eingabeereignisse ignoriert werden, und ADR-0004 verlangt eine Neubewertung für
  genau einmal auszuführende Aktionen. Deren Entscheidungen, der eigene serielle
  Adapter und der alleinige Geräte-Thread, gelten weiter. Berührungen laufen über
  einen getrennten Weg, der nichts zusammenfasst.
- **ADR-0005 unverändert:** Verbindung und Aktualisierungen enden mit der Anwendung.
  Dass gestartete Programme weiterlaufen, betrifft deren eigenen Lebenszyklus.
- **Kein eigener ADR für den Prozessstart:** `subprocess` mit Abfrage über einen
  Qt-Timer ist in einem Modul gekapselt und ohne Datenmigration austauschbar.
- **Kein eigener ADR für das Ausgabeformat der Skripte:** Text, `background` und
  `foreground` legt die Spec fest. Unbekannte Felder werden ignoriert, das Format
  bleibt damit erweiterbar.
- **Kein eigener ADR für die Anwendungssuche:** Die dauerhafte Bindung, also die
  gespeicherte Kennung, deckt ADR-0008 ab.

## Wesentliche Risiken

- **Hardware:** Touch-Paketformat und Vibration stammen aus der Protokollreferenz und
  sind am Live S nicht geprüft. 002-02 beginnt deshalb mit dieser Prüfung.
- **Fehlschlagende Tests auf dem Ausgangsstand:** Unter `nix develop` schlagen bei
  `641b83a` zwei von 126 Tests fehl:
  `test_icon_rendering.py::test_combination_is_centered_separated_and_smaller[above]`
  und `test_rendering.py::test_each_line_and_complete_block_are_centered`. Letzterer
  weicht um weniger als 0,01 Pixel ab. Das sind Altfehler, können aber `nix build`
  scheitern lassen, weil das Paket die Tests ausführt.
- **Teilweise getippte Eingaben:** Ausgabe-Skripte starten nach Änderungen von selbst.
  Felder dürfen ihre Werte deshalb erst nach abgeschlossener Eingabe übernehmen (002-01).
