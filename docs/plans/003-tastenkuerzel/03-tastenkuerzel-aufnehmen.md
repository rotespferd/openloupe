---
id: 003-03
title: Tastenkürzel aufnehmen und passend zum Layout anzeigen
status: umgesetzt
depends_on: [003-01]          # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/003-tastenkuerzel-ausfuehren.md
covers: [A3, AK3]             # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0001, ADR-0006, ADR-0008] # bei der Umsetzung zu beachten
base_commit: 259edb2          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-26
---

# 003-03: Tastenkürzel aufnehmen und passend zum Layout anzeigen

## Ergebnis

Ein Tastenkürzel lässt sich durch Drücken festlegen, und alle Tasten heißen in der
Seitenleiste so, wie sie auf der eigenen Tastatur beschriftet sind.

## Voraussetzungen

- 003-01 liefert `keys.py` mit `KEYS`, `MODIFIERS`, `key_label` und `shortcut_label`,
  `ShortcutAction` in `actions.py` und die Feldgruppe für Tastenkürzel als
  `ShortcutFields` in `shortcut_editor.py`, eingebunden in `action_editor.py`.

## Zuerst lesen

- Spec 003, ADR-0008 mit der Ergänzung zu Tastenpositionen.
- `src/openloupe/keys.py` und `src/openloupe/action_editor.py`.

## Ausgangslage im Code

Gespeichert werden Positionen, etwa `KeyZ`. Bezeichnet sind sie nach der US-Tastatur.
Auf einer deutschen Tastatur löst der Listeneintrag „Z“ deshalb die Taste „Y“ aus.

## Lösungsweg

**Aufnahme:** Unter Linux ist `QKeyEvent.nativeScanCode()` der evdev-Keycode plus 8. Damit
sind Position sowie linke und rechte Modifier eindeutig. Qt-Tastenwerte und Zeichen
werden nicht ausgewertet.

**Beschriftung:** Qt bietet das aktive Layout nicht an. Der Compositor sendet es jedem
Wayland-Client, sobald dieser eine Tastatur anfordert, auch ohne Fenster und Fokus.
Das wurde unter KWin 6.8.4 mit einem Prototyp geprüft. Die dafür nötige Bibliothek
`libxkbcommon.so.0` hat Qts Wayland-Plugin bereits geladen; `ctypes` findet sie über
diesen Namen, auch unter Nix. So kommt keine Abhängigkeit hinzu.

## Schnittstellen und Daten

### `src/openloupe/keyboard_layout.py` (neu)

- `layout_labels() -> dict[str, str]`: Tastenname zu Beschriftung für Buchstaben, Ziffern
  und Satzzeichen, Buchstaben groß. Alle anderen Tasten behalten ihre feste Bezeichnung.
- Ablauf über den Socket aus `WAYLAND_DISPLAY`, auch wenn dieser Wert ein absoluter Pfad
  ist: `get_registry`, `wl_seat` binden, `get_keyboard`, Ereignis `keymap` mit
  Dateideskriptor über `socket.recv_fds`. Danach `xkb_keymap_new_from_string` und
  `xkb_state_key_get_utf8` mit Keycode plus 8 ohne Modifier.
- Höchstens 1 Sekunde warten, Deskriptor und Socket immer schließen. Bei jedem Fehler,
  ohne Wayland oder ohne Bibliothek ein leeres Ergebnis liefern; dann gelten die
  US-Bezeichnungen samt Hinweis aus 003-01.
- Bei mehreren eingerichteten Layouts zählt das erste. Das gehört in die README.
- Gelesen wird beim ersten Anzeigen eines Tastenkürzels und bei jedem Wechsel zu dieser
  Aktion, nicht bei jeder Aktualisierung der Seitenleiste.

`key_label` und `shortcut_label` erhalten die Beschriftungen als Argument.

### `src/openloupe/shortcut_recorder.py` (neu)

`ShortcutRecorder(QPushButton)` mit Signal `recorded(object)` für das Tupel der Tasten:

- Klick startet die Aufnahme, Beschriftung „Tastenkürzel drücken …“. Gedrückte Modifier
  erscheinen sofort.
- Eine Nicht-Modifier-Taste schließt die Aufnahme mit den gerade gehaltenen Modifiern ab.
  Werden nur Modifier gedrückt, schließt das Loslassen des letzten sie mit allen
  gemeinsam gehaltenen ab. So geht auch die rechte Alt-Taste allein.
- Tab, Escape, Eingabe und Leertaste sind aufnehmbar. Abgebrochen wird durch erneuten
  Klick, Fokusverlust oder Buttonwechsel; das bisherige Kürzel bleibt dann bestehen.
- `ShortcutOverride` annehmen und `Tab` in `event()` abfangen, damit das Kürzel in
  OpenLoupe nichts auslöst. Automatische Wiederholungen ignorieren.
- Unbekannte Tasten nehmen nichts auf und zeigen „Diese Taste wird nicht unterstützt.“
- Die Übersetzung `recorded_key(event) -> str | None` liegt getrennt, weil 003-04 sie um
  macOS erweitert.

Kürzel, die der Compositor abfängt, erreichen OpenLoupe nicht. Neben der Schaltfläche
steht deshalb ein Hinweis auf das Zusammenstellen.

## Umsetzungsschritte

1. `recorded_key` und `shortcut_recorder.py` samt Tests.
2. `keyboard_layout.py`; Auswertung der Wayland-Nachrichten und der Keymap getrennt testbar.
3. Beides in die Feldgruppe einbinden. Eine Aufnahme aktualisiert Kontrollkästchen und
   Liste. Die Liste nach angezeigter Beschriftung sortieren und durchsuchen.
4. README ergänzen.

## Tests und Abnahme

- **AK3:** GUI-Test mit erzeugten `QKeyEvent`-Objekten samt Scancode für Strg+Umschalt+K;
  manuell unter KDE mit echter Tastatur.
- Aufnahme: rechte Alt-Taste allein, zwei Modifier, Tab, Escape, Wiederholung, unbekannter
  Scancode, Abbruch durch Fokusverlust.
- `test_keyboard_layout.py` (neu): Nachrichten über ein `socketpair` einschließlich
  geteilter Pakete, Zeitüberschreitung und Fehlerantwort. Prüfung mit deutscher Keymap,
  dass `KeyZ` „Y“ heißt; ohne ladbares `libxkbcommon` überspringen.
- Manuell unter KDE mit deutschem Layout: Listeneintrag „Z“ erzeugt in einem Texteditor „z“.
- Befehle: `nix develop -c pytest`, `nix develop -c ruff check .`, `nix build`.

## Nicht Teil dieses Plans

Aufnahme und Beschriftung unter macOS (003-04), Übernahme eines im laufenden Betrieb
gewechselten Layouts.

## Risiken

- **Layout nicht lesbar:** Liefert GNOME keine Keymap ohne Fokus, greifen die
  US-Bezeichnungen. Aufnahme und Auslösung bleiben richtig, da beide mit Positionen arbeiten.
