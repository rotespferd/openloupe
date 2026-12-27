---
id: 003-01
title: Tastenkürzel unter KDE und GNOME auslösen
status: umgesetzt
depends_on: []                # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/003-tastenkuerzel-ausfuehren.md
covers: [A4, A5, A10, AK4, AK5, AK11] # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0002, ADR-0004, ADR-0005, ADR-0006, ADR-0008] # bei der Umsetzung zu beachten
base_commit: 259edb2          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-26
---

# 003-01: Tastenkürzel unter KDE und GNOME auslösen

## Ergebnis

Ein Tastenkürzel lässt sich zusammenstellen, speichern und unter KDE und GNOME per
Berührung oder „Jetzt ausführen“ einmal auslösen.

## Zuerst lesen

- Spec 003 und die oben genannten ADRs.
- `src/openloupe/actions.py`: Aktionstypen, `parse_action`, `is_complete`.
- `src/openloupe/action_controller.py`: `touch`, `execute`, `set_action`, `shutdown`.
- `src/openloupe/action_editor.py`: Feldgruppen, `commit`, `INCOMPLETE_HINTS`.
- `src/openloupe/device.py`: Vorbild für einen `QThread` mit Signalen und Stopp.
- `src/openloupe/applications.py`: Vorbild für die Wahl eines Plattformmoduls.
- [Beschreibung des RemoteDesktop-Portals](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html).

## Ausgangslage im Code

`ActionController` führt alle Aktionen über `ActionRunner` aus, der Prozesse verwaltet.
Eine Aktion ohne Prozess gibt es nicht. Neue Typen werden in `ACTION_TYPES` eingetragen
und im Editor als Feldgruppe ergänzt. `parse_action` übergibt JSON-Werte unverändert an
die Dataclass.

## Lösungsweg

**Auslösen über das RemoteDesktop-Portal.** Es ist der von KDE und GNOME vorgesehene Weg
mit Systemdialog und ohne Administratorrechte. Gesendet werden Tastenpositionen
(`NotifyKeyboardKeycode`), keine Zeichen (`NotifyKeyboardKeysym`). Zeichen sind
ungeeignet: Die rechte Alt-Taste heißt je nach Layout `ISO_Level3_Shift`, F13 im
üblichen Layout `XF86Tools`, und GNOME drückt bei Zeichen teils zusätzlich Umschalt.

**D-Bus über `jeepney`.** QtDBus kann aus PySide6 6.12 keine Argumente vom Typ `u`
erzeugen, die das Portal verlangt. `jeepney` (MIT, reines Python, ohne weitere
Abhängigkeiten, in Nixpkgs vorhanden) kann es. Geprüft wurden damit am Portal 1.22.1
unter KDE: `CreateSession`, `SelectDevices` mit `types=1` und `persist_mode=2` sowie
`Session.Close`. `Start` und das Senden von Tasten wurden nicht ausprobiert.

**Eigener Thread.** D-Bus-Aufrufe können warten und dürfen die GUI nicht blockieren.
Ein Thread besitzt die Verbindung und arbeitet Befehle der Reihe nach ab. So kann ein
Loslassen nie das zugehörige Drücken überholen.

## Schnittstellen und Daten

### `actions.py`

```json
{"type": "shortcut", "keys": ["ControlLeft", "ShiftLeft", "KeyK"], "mode": "once"}
```

- `ShortcutAction(keys: tuple[str, ...] = (), mode: str = "once")`. `mode` ist `once`
  oder `hold`. Beide Werte sind ab diesem Plan gültig, weil sich Felder eines Typs laut
  ADR-0008 später nicht ohne neue Schema-Version ändern lassen. `hold` ist in der
  Oberfläche erst ab 003-02 wählbar und löst bis dahin wie `once` aus.
- Das JSON-Array wird beim Laden zu einem Tupel. Kein Array, unbekannte oder doppelte Namen,
  mehr als eine Nicht-Modifier-Taste oder ein unbekannter `mode` ergeben `ConfigError`.
- Reihenfolge normalisieren: Modifier in der Reihenfolge der Tabelle, dann die Taste.
- `is_complete`: mindestens eine Taste.

### `src/openloupe/keys.py` (neu)

Tabelle aller zuweisbaren Tasten mit Name, Linux-Keycode (evdev), deutscher Bezeichnung
und Gruppe. Die Namen folgen `KeyboardEvent.code` der
[W3C-Spezifikation](https://www.w3.org/TR/uievents-code/), etwa `KeyK`, `Digit1`,
`AltRight`, `F13`. Sie bezeichnen die Position auf der Tastatur. Enthalten sind
Buchstaben, Ziffern, Satzzeichen einschließlich `IntlBackslash`, F1 bis F24,
Navigations- und Bearbeitungstasten, Ziffernblock, Medientasten und die acht Modifier.

- `MODIFIERS: tuple[str, ...]`, `KEYS: dict[str, Key]`.
- `key_label(name) -> str`, `shortcut_label(keys) -> str`, etwa „Strg links + K“.

Die Bezeichnungen folgen zunächst der US-Tastatur; die Seitenleiste sagt das.
003-03 passt sie an das Layout an.

### `src/openloupe/keyboard.py` (neu)

`Keyboard(QObject)` ist die einzige Schnittstelle für den Rest der Anwendung:

- `access: Access` mit `UNSUPPORTED`, `MISSING`, `REQUESTING`, `GRANTED` und
  `access_message: str` für die Seitenleiste; Signal `access_changed()`.
- `request_access()`: Freigabe anfragen; ohne Wirkung bei `REQUESTING` und `GRANTED`.
- `press(owner: int, keys)`, `release(owner: int)`, `tap(owner: int, keys)`. `owner` ist
  der Button-Index. `tap` drückt, wartet 30 ms im Thread und lässt los.
- Signal `finished(int, str)` nach `press` und `tap`; leerer Text bedeutet Erfolg.
- `shutdown()`: alles loslassen, Sitzung schließen, Thread beenden.

Gedrückt wird in Tabellenreihenfolge, losgelassen umgekehrt. Die Klasse zählt je Taste,
wie viele Buttons sie halten: Nur der erste drückt, nur der letzte lässt los. Scheitert
das Drücken einer Taste, werden die schon gedrückten desselben Aufrufs losgelassen.

Das Plattformmodul stellt ein Backend mit `open()`, `send(key, pressed)`, `process()`
und `close()` bereit. Unter macOS meldet `Keyboard` bis 003-04 `UNSUPPORTED`.

### `src/openloupe/keyboard_portal.py` (neu)

- **Unterstützt** ist eine Umgebung, wenn `WAYLAND_DISPLAY` gesetzt ist und
  `AvailableDeviceTypes` das Bit 1 für Tastaturen enthält. Fehlt etwas davon, gilt
  `UNSUPPORTED` mit „Tastenkürzel werden in dieser Umgebung nicht unterstützt. Möglich
  sind sie unter KDE und GNOME mit Wayland.“ Desktopnamen werden nicht geprüft.
- **Ablauf:** `CreateSession`, `SelectDevices(types=1, persist_mode=2, restore_token)`,
  `Start`. Jede Antwort kommt als Signal `Response` am zurückgegebenen Request-Pfad.
  Antwortcode 1 bedeutet abgelehnt, 2 sonstiger Fehler. Der Filter muss vor dem Aufruf
  stehen, da die Antwort sofort folgen kann. Nach `Start` muss `devices` das Bit 1 enthalten.
- Auf die Entscheidung im Dialog ohne Zeitlimit warten, dabei Stopp regelmäßig prüfen.
  Alle anderen Aufrufe erhalten 5 Sekunden.
- **Sitzungsende:** Das Signal `Session.Closed` und ein Verbindungsabbruch setzen `MISSING`.
  Auch dann ist der Haltezustand zu verwerfen.
- **Token:** Er gilt nur einmal; jede Antwort auf `Start` liefert einen neuen, der sofort
  gespeichert wird. Ort: `user_state_path("openloupe", appauthor=False) /
  "keyboard-portal-token"`, Rechte 0600, atomar ersetzt. Er gehört nicht in die
  Konfiguration, sonst änderte bloßes Öffnen diese Datei. Lässt er sich nicht
  schreiben, funktioniert die Sitzung trotzdem.

### `src/openloupe/shortcut_trigger.py` (neu)

`ShortcutTrigger(QObject)` hält `Keyboard` und den Countdown aus `ActionController` heraus:

- `touch(index, action)`: sofort auslösen.
- `test(index, action)`: Countdown von 3 Sekunden mit Status „Löst in 3 s aus …“, dann
  auslösen. Ein zweiter Aufruf während des Countdowns ändert nichts.
- `forget(index)` bricht Countdown und Halten ab; `shutdown()` tut das für alle Buttons.
- Signal `finished(int, object, object)` wie `ActionRunner` mit `ActionResult` und
  `status_changed(int, str)`.

Ohne `GRANTED` schlägt das Auslösen sofort mit `access_message` fehl.

### `action_controller.py` und Seitenleiste

- `touch` und `execute` leiten `ShortcutAction` an `ShortcutTrigger`. Aufleuchten,
  Vibration und die dreisekündige Fehleranzeige bleiben wie bei anderen Aktionen.
- **Zeitpunkt der Anfrage:** beim Wechsel zu „Tastenkürzel ausführen“ in `set_action`
  sowie in `start()`, wenn schon ein Button diesen Typ hat. Ohne solchen Button gibt es
  weder D-Bus-Verbindung noch Anfrage.
- Feldgruppe im Editor: Kürzel als Text, acht Kontrollkästchen für Modifier, durchsuchbare
  Tastenliste mit „Keine“. Mausradereignisse wie bei `_ActionTypeSelector` ignorieren.
- Schaltfläche „Freigabe anfragen“, sichtbar nur bei `MISSING`. Der Zugriffsstatus steht
  darüber und ist vom Ergebnis der letzten Ausführung getrennt.

## Umsetzungsschritte

1. Mit einem temporären, nicht einzucheckenden Skript unter KDE prüfen: Dialog, Token,
   Wiederherstellung ohne Dialog, auch nach einem Neustart des Rechners, eine Taste, ein
   Kürzel mit Modifier, F13 und ein globales Kürzel. Dafür den Nutzer um Mitwirkung bitten.
2. `keys.py` und `ShortcutAction` samt Tests.
3. `keyboard.py` mit Testbackend, danach `keyboard_portal.py`.
4. `jeepney>=0.9,<1; sys_platform == 'linux'` in `pyproject.toml`, `uv.lock` mit
   `nix run nixpkgs#uv -- lock` aktualisieren, `flake.nix` in Paket und `devShells`
   unter Linux ergänzen, Lizenz in `THIRD_PARTY_NOTICES.md` nach dortigem Muster.
5. `shortcut_trigger.py` und Anbindung im `ActionController`.
6. Seitenleiste erweitern; `gui.py` nur, soweit für den Zugriffsstatus nötig.
7. README (Aktion, Format, Umgebungen, Freigabe und deren Bindung an den Startweg) und
   ADR-0008 samt Datum ergänzen: Typ `shortcut`, Tasten als Position statt als Zeichen mit
   Begründung und Wechselkosten, Nachweis in „Confirmation“.

## Tests und Abnahme

- Tests dürfen nie echte Tasten senden oder das Portal ansprechen. Eine automatische
  Fixture in `tests/conftest.py` ersetzt das Backend durch eines, das nur aufzeichnet.
- `test_actions.py`, `test_config.py`: Roundtrip, Normalisierung, ungültige Werte,
  Dateien ohne Kürzel bleiben bytegleich.
- `test_keyboard.py` (neu): Reihenfolge, gemeinsame Taste zweier Buttons, Teilfehler,
  Loslassen bei `shutdown`.
- `test_keyboard_portal.py` (neu) mit simulierter D-Bus-Verbindung: Ablauf, Ablehnung,
  `Closed`, neuer Token je Start, fehlende Tastaturunterstützung.
- **AK4:** Meta+L zusammenstellen und unter KDE am Gerät auslösen.
- **AK5:** Controllertest mit einem `tap` je Berührung; am Gerät 3 Sekunden berühren.
- **AK11:** Test ohne Tastatur-Bit; `program` läuft weiter. Unter Sway manuell durch den
  Nutzer. Steht keines bereit, offen melden.
- GNOME: eine Taste, ein globales Kürzel und Neustart manuell prüfen oder offen melden.
- Befehle: `nix develop -c pytest`, `nix develop -c ruff check .`, `nix build`.

## Nicht Teil dieses Plans

Halten (003-02), Aufnahme und Layout (003-03), macOS (003-04), eine Desktop-Datei für
OpenLoupe.

## Risiken

- **Token wird nicht angenommen:** Der KDE-Fehler 480235 zur Beständigkeit über Neustarts
  ist seit Plasma 6.1.1 behoben. Erscheint der Dialog in Schritt 1 trotzdem jedes Mal,
  vor dem Weiterarbeiten den Nutzer informieren, denn A11 steht dann in Frage.
- **Hinweis des Systems:** KDE zeigt bei jeder wiederhergestellten Sitzung eine
  Benachrichtigung und während der Sitzung ein Symbol. Das lässt sich nicht abschalten
  und gehört in die README. Beendet der Nutzer sie dort, greift `MISSING`.
