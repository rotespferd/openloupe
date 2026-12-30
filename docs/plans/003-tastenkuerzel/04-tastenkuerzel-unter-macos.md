---
id: 003-04
title: Tastenkürzel unter macOS und plattformübergreifende Abnahme
status: in-arbeit
depends_on: [003-02, 003-03]  # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/003-tastenkuerzel-ausfuehren.md
covers: [A2, A9, A11, A12, AK2, AK6, AK10, AK12, AK13, AK14] # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0001, ADR-0006, ADR-0008] # bei der Umsetzung zu beachten
base_commit: 259edb2          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-26
---

# 003-04: Tastenkürzel unter macOS und plattformübergreifende Abnahme

## Ergebnis

Tastenkürzel lassen sich auch unter macOS aufnehmen, einmal auslösen und halten,
sodass sich Hex per Berührung zum Diktieren verwenden lässt.

## Voraussetzungen

- Dieser Plan braucht einen Mac mit angeschlossenem Live S und Hex.
- 003-02 liefert Halten über `Keyboard.press` und `release` samt sicherem Loslassen und
  damit auch die Backend-Schnittstelle aus 003-01 (`open`, `send`, `process`, `close`),
  beschrieben als `KeyboardBackend` in `keyboard_types.py`.
- 003-03 liefert `recorded_key` und `ShortcutRecorder` in `shortcut_recorder.py` sowie
  `layout_labels` in `keyboard_layout.py`.

## Zuerst lesen

- Spec 003, ADR-0006 und ADR-0008.
- `src/openloupe/keyboard.py`, `keyboard_portal.py`, `keys.py`, `keyboard_layout.py`,
  `shortcut_recorder.py`.
- `KeyEventMonitorClient.swift` in [Hex](https://github.com/kitlangton/Hex): So erkennt Hex Tasten.

## Ausgangslage im Code

`Keyboard` meldet unter macOS `UNSUPPORTED`. Die Tastentabelle enthält nur Linux-Keycodes.

## Lösungsweg

Tasten werden mit `CGEventCreateKeyboardEvent` erzeugt und mit `CGEventPost` gesendet,
angesprochen über `ctypes`. Der Bedarf ist auf wenige C-Funktionen begrenzt; PyObjC wäre
dafür eine große Abhängigkeit.

Gesendet wird an `kCGHIDEventTap`: Hex lauscht mit einem Event-Tap auf dieser Ebene und
sähe später eingespeiste Ereignisse nicht. Hex wertet außerdem Keycode und Flags aus.
Jedes Ereignis muss deshalb die Flags aller gerade gehaltenen Modifier tragen,
einschließlich der geräteabhängigen Bits für links und rechts.

## Schnittstellen und Daten

- `keys.py`: zusätzlich der macOS-Keycode je Taste oder `None`. Die Liste bietet nur
  Tasten an, die die laufende Plattform kennt; F21 bis F24 fehlen unter macOS. Eine
  gespeicherte, hier unbekannte Taste bleibt erhalten und führt beim Auslösen zu einem
  verständlichen Fehler. Modifier heißen unter macOS Control, Option, Umschalt, Command.
- `src/openloupe/keyboard_macos.py` (neu): Backend für `Keyboard`.
  - Alle `argtypes` und `restype` angeben und erzeugte Objekte mit `CFRelease` freigeben.
  - Bei Modifiern nach dem Drücken das eigene Flag setzen, nach dem Loslassen entfernen.
    Von macOS gesetzte Flags für Funktions- und Pfeiltasten erhalten.
- **Freigabe:** `AXIsProcessTrusted` vor jedem Auslösen prüfen,
  `AXIsProcessTrustedWithOptions` mit Systemhinweis bei `request_access`. Nicht
  `CGPreflightPostEventAccess` verwenden: Laut Berichten im
  [Apple-Forum](https://developer.apple.com/forums/thread/720840) zeigt es nur den Stand
  beim Programmstart.
  - Beim Start von OpenLoupe nur prüfen und bei fehlender Freigabe `MISSING` setzen. Der
    Systemhinweis erscheint beim Einrichten und über „Freigabe anfragen“.
  - Meldung: „OpenLoupe darf keine Tasten auslösen. Unter Systemeinstellungen →
    Datenschutz & Sicherheit → Bedienungshilfen erlauben.“ Bei Start aus dem Terminal ist
    dort das Terminal aufgeführt; das gehört in die README.
  - Bei `MISSING` jede Sekunde erneut prüfen, damit die Freigabe ohne Neustart wirkt.
- `recorded_key` unter macOS: `nativeVirtualKey()` enthält den Keycode. Der Wert 0 ist die
  Taste A und kein Fehler.
- `layout_labels` unter macOS: `TISCopyCurrentKeyboardLayoutInputSource` und
  `UCKeyTranslate` über `ctypes`, nur im Hauptthread.

## Umsetzungsschritte

1. Mit einem temporären, nicht einzucheckenden Skript auf dem Mac prüfen, ob Hex auf die
   gesendete Option-Taste mit der Aufnahme beginnt und sie beim Loslassen beendet.
2. macOS-Keycodes in `keys.py`.
3. `keyboard_macos.py` und Auswahl in `keyboard.py`.
4. Aufnahme und Layoutbeschriftung.
5. Abnahme auf allen Plattformen; README und „Confirmation“ in ADR-0008 aktualisieren.

## Tests und Abnahme

- Automatisch: Flag-Berechnung für linke, rechte und mehrere Modifier, Eindeutigkeit der
  Keycodes, Keycode 0, fehlende Freigabe und deren spätere Erteilung mit ersetzten
  Systemfunktionen. Tests senden nie echte Ereignisse und laufen auch unter Linux.
- **AK2:** Strg+Umschalt+K, Einzeltaste, rechte Alt- bzw. Option-Taste und F13 unter macOS
  und KDE mit einem Programm prüfen, das Keycodes anzeigt, etwa `wev` unter Linux.
- **AK6:** Hex mit seinem eingestellten Kürzel am Gerät. Auch 30 Sekunden halten.
- **AK10:** Je ein Kürzel im Vordergrundprogramm und ein globales bei minimiertem
  OpenLoupe unter macOS, KDE und GNOME.
- **AK12, AK13, AK14:** Einrichten, Neustart, Verweigern und nachträgliches Erteilen unter
  macOS, KDE und GNOME. Unter KDE und GNOME auf ein fehlendes Administratorpasswort achten.
- Was mangels Umgebung nicht prüfbar ist, bleibt offen und wird so gemeldet.
- Befehle: `uv run pytest`, `uv run ruff check .`, `nix build`.

## Nicht Teil dieses Plans

Signiertes App-Bundle, die Fn-/Globus-Taste als Modifier.

## Risiken

- **Freigabe geht nach Updates verloren:** macOS bindet sie an das ausgeführte Programm,
  dessen Pfad sich unter Nix bei jedem Build ändert. Das gehört in die README.
- **Hex reagiert nicht auf gesendete Ereignisse:** zeigt sich in Schritt 1. Dann zuerst Flags
  und Keycode mit einem echten Tastendruck vergleichen und das Ergebnis vor dem
  Weiterarbeiten melden, denn AK6 ist der Hauptanwendungsfall.
