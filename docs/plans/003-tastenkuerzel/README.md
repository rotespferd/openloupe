# 003: Pläne zu Tastenkürzeln per Touch-Button

- Spec: [003-tastenkuerzel-ausfuehren](../../specs/003-tastenkuerzel-ausfuehren.md)
- Code-Stand der Planung: `259edb2`; dort bestehen alle 381 Tests und `ruff check .`.
- Aufgeteilt, weil Tastenauslösung unter Linux, Halten am Gerät, Aufnahme mit
  Tastaturlayout und macOS jeweils eigene Fehlerfälle haben und getrennt prüfbar sind.

| Plan | Ergebnis | Covers | Depends on |
| --- | --- | --- | --- |
| [003-01](01-tastenkuerzel-unter-linux.md) | Kürzel zusammenstellen und unter KDE und GNOME einmal auslösen | A4, A5, A10, AK4, AK5, AK11 | keine |
| [003-02](02-tastenkuerzel-halten.md) | Kürzel halten, solange der Finger aufliegt | A1, A6, A7, A8, A13, A14, AK1, AK7, AK8, AK9, AK15, AK16 | 003-01 |
| [003-03](03-tastenkuerzel-aufnehmen.md) | Kürzel durch Drücken aufnehmen, Tasten passend zum Layout beschriften | A3, AK3 | 003-01 |
| [003-04](04-tastenkuerzel-unter-macos.md) | Dasselbe unter macOS, einschließlich Diktieren mit Hex | A2, A9, A11, A12, AK2, AK6, AK10, AK12, AK13, AK14 | 003-02, 003-03 |

## Reihenfolge

1. 003-01
2. 003-02 und 003-03 in beliebiger Reihenfolge, aber nacheinander
3. 003-04

Jeder Schritt hinterlässt eine startbare Anwendung. Unter macOS meldet die
Seitenleiste bis 003-04, dass Tastenkürzel dort noch nicht unterstützt werden.

## Überschneidungen

003-02 und 003-03 ändern beide `shortcut_editor.py`, `tests/test_shortcut_gui.py` und die
README. Sie sollten nicht parallel laufen.

## ADR-Prüfung

- **Kein neuer ADR.**
- **ADR-0008 wird in 003-01 ergänzt, nicht abgelöst:** Der neue Typ `shortcut` kommt wie
  vorgesehen ohne neue Schema-Version hinzu. Dauerhaft bindend ist, dass Tasten als
  Position gespeichert werden und nicht als Zeichen. Eine Umkehr erforderte nach
  ADR-0008 eine neue Schema-Version mit Import. Positionen ließen sich dabei nur mit
  Kenntnis des Tastaturlayouts in Zeichen umrechnen. Die Ergänzung nennt deshalb auch
  die verworfene Alternative und diese Wechselkosten. Der Nutzer hat die
  Festlegung am 2026-12-26 bestätigt.
- **ADR-0004 wird in 003-02 ergänzt:** Auch das Ende einer Berührung wird einzeln und in
  Reihenfolge gemeldet, bei Verbindungsverlust ersatzweise durch den Worker. Die
  Entscheidung bleibt gleich.
- **ADR-0002, ADR-0003, ADR-0005 und ADR-0006 bleiben unverändert:** Das Freigabe-Token ist
  kein Teil des Sollzustands und liegt außerhalb der Konfiguration. Das Paket für das
  Loslassen wird bereits gelesen. Tasten werden nur bei geöffneter Anwendung ausgelöst.
  `jeepney` wird wie jede Abhängigkeit in `pyproject.toml` und `flake.nix` gepflegt.
- **Kein ADR für Portal, `jeepney` und macOS-Schnittstelle:** Sie liegen jeweils in einem
  Modul hinter derselben kleinen Schnittstelle und sind ohne Datenmigration austauschbar.
  Bei einem Wechsel wäre höchstens die Freigabe neu zu erteilen.

## Wesentliche Risiken

- **Hängende Tasten:** Endet OpenLoupe durch einen Absturz, lässt das System eine gehaltene
  Taste womöglich gedrückt. Das KDE-Portal 6.8.4 leitet Tasten über ein gemeinsames
  Eingabegerät weiter und lässt sie beim Sitzungsende nicht selbst los. OpenLoupe muss
  deshalb in jedem geordneten Fall ausdrücklich loslassen.
- **Bindung der Freigabe:** Das Portal bindet sie an die erkannte Anwendung. Sie hängt davon
  ab, ob OpenLoupe aus dem Terminal oder über einen Starter läuft. Ein Wechsel kann
  den Dialog erneut auslösen.
- **Fehlende Testumgebungen:** Entwickelt wird unter KDE/Wayland. GNOME, Sway und macOS
  brauchen eigene manuelle Prüfungen durch den Nutzer.
