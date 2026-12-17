---
id: 001-02
title: Freitext und Vordergrundfarbe in Vorschau und Gerät anzeigen
status: umgesetzt
depends_on: [001-01]          # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/001-touch-button-gestaltung.md
covers: [A3, A4, AK3, AK4, AK5] # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0007] # bei der Umsetzung zu beachten
base_commit: 064db55          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-16
---

# 001-02: Freitext und Vordergrundfarbe in Vorschau und Gerät anzeigen

## Ergebnis

Nutzer beschriften Buttons mit mehrzeiligem Text und sehen denselben automatisch
eingepassten Inhalt samt Vordergrundfarbe in der Vorschau und auf dem Live S.

## Voraussetzungen

001-01 liefert `ButtonAppearance`, `DEFAULT_BUTTONS`, v1/v2-Laden und v2-Speicherung
in `config.py`. `MainWindow.buttons_config` hält den Sollzustand, `set_button(index,
appearance)` bündelt Änderungen. Die rechte Seitenleiste enthält den Farbeditor,
die Auswahl öffnet keinen Dialog. Diese Ergebnisse sind vor Beginn im Code vorhanden.

## Zuerst lesen

- Spec, die im Kopf genannten ADRs und
  [ADR-0007](../../adr/0007-button-appearance-config-and-icon-identities.md).
- `src/openloupe/deck.py`: `TouchButton` und Deck-Geometrie.
- `src/openloupe/gui.py`: Seitenleiste, `MainWindow.set_button`,
  `persist`, `synchronized` und `closeEvent` nach 001-01.
- `src/openloupe/device.py`: `DeviceWorker.run`, Zustandsübergabe und Reconnect.
- `src/openloupe/protocol.py`: `rgb565`, `key_rectangle`, `screen_buffer`, `LiveS.draw`.
- `tests/test_gui.py`, `tests/test_device.py`, `tests/test_protocol.py` sowie `tests/conftest.py`.

## Ausgangslage im Code

Am Basisstand erzeugt `screen_buffer` einfarbige Pixelblöcke; partielle Updates
vergleichen Farben. Der Worker besitzt die serielle Verbindung allein und fasst
Änderungen unter einer `Condition` zusammen. Ein Reconnect setzt `previous` zurück.
Die GUI zeichnet anders als das Gerät und ergänzt Orientierungszahlen.
001-01 hat das Datenmodell erweitert, aber noch die Hintergrundfarben an diesen
Transport übergeben. Neue Abhängigkeiten sind für Qt-Text und -Bilder nicht nötig.

## Lösungsweg

Eine gemeinsame Rasterung erzeugt pro Button ein 90×90-`QImage` sowie dessen
RGB565-Pixelbytes. Die Vorschau zeichnet dasselbe gemessene Layout in
Bildschirmauflösung (Nutzeranpassung vom 2026-12-17); Text darf nicht noch einmal
anhand der größeren Widgetgröße umgebrochen werden. Auswahlrahmen und
Fokus werden außerhalb des Inhalts gezeichnet und nicht auf das Gerät übertragen.
Die bisherigen Nummern wandern in Tooltip und zugängliche Beschreibung, damit die
sichtbare Inhaltsvorschau dem Gerät entspricht.

Die Rasterung läuft bei Änderungen im GUI-Thread auf einem `QImage`. Der Worker
erhält ausschließlich fertige unveränderliche `bytes`, keine Qt-Bilder, Fonts oder
Widgets. Die kleine feste Geometrie und das Rendern nur geänderter Buttons halten
den Aufwand begrenzt. I/O bleibt im Worker; ein zweiter Renderthread ist nicht nötig.

## Schnittstellen und Daten

- **Neu:** `src/openloupe/rendering.py` mit `render_button(appearance) -> RenderedButton`.
  `RenderedButton` enthält `image: QImage`, `rgb565: bytes` und
  `text_overflow: bool`. Es enthält keine Widgets oder Dateizugriffe.
  `paint_preview(painter)` zeichnet die aufbewahrten Layouts in Gerätekoordinaten;
  die Vorschau skaliert den Painter, ohne neue Umbrüche zu berechnen.
- Das Bild ist 90×90 Pixel mit Device-Pixel-Ratio 1. RGB565-Ausgabe ist genau
  16.200 Bytes lang, zeilenweise und little-endian wie das vorhandene `rgb565`.
  Pixelwerte explizit konvertieren; Qt-Formatnamen allein garantieren weder
  Byte-Reihenfolge noch das Weglassen von `bytesPerLine`-Padding.
- `DeviceWorker(tiles: tuple[bytes, ...], parent=None)` und
  `set_tiles(tiles: tuple[bytes, ...], revision: int)` ersetzen die Farbübergabe.
  Es gibt genau 15 Kacheln. Unter derselben `Condition` immer Tupel und Revision
  gemeinsam übernehmen. Keine mutable `bytearray` oder offenen Buffer übergeben.
- `protocol.screen_buffer(tiles) -> bytes` setzt die 15 Kacheln unter Verwendung
  derselben Geometrie in 480×270 zusammen; die unsichtbaren Seiten bleiben schwarz.
  `LiveS.draw(tiles, previous=None)` sendet nach Verbindungsaufbau den Gesamtframe,
  sonst nur Kacheln mit geänderten Bytes und anschließend den vorhandenen Refresh.
  Ein kleiner Qt-unabhängiger Validator prüft 15 Bytestrings der richtigen Länge.
  `key_rectangle`, Framing, Bestätigungen und `rgb565` als Farbhilfsfunktion bleiben.
- `MainWindow.set_button` rendert vor Veröffentlichung des neuen Stands den
  geänderten Button, ersetzt dessen Vorschaubild und Kachel und übergibt das
  vollständige Kacheltupel mit der zugehörigen Revision. Beim Start alle 15 rendern.
  Auch bei unveränderten Pixeln bleibt die Revisionszuordnung korrekt.

### Textlayout und Farben

- Innenabstand 6 Geräte-Pixel je Seite; Text allein erhält 78×78 Pixel.
  Eine feste Schrift basierend auf der Qt-Anwendungsschrift in halbfetter Stärke
  verwenden. Pixelgrößen von 26 bis mindestens 10 absteigend prüfen und die größte
  vollständig passende Größe wählen. Das sind lokale, später leicht anpassbare Werte.
- `QTextLayout` mit normalem Wortumbruch und Umbruch innerhalb eines Wortes bei
  Bedarf nutzen. Auf Nutzerwunsch vom 2026-12-17 Wörter bis einschließlich acht
  Zeichen zusammenhalten und zuerst die Schrift verkleinern; innerhalb eines
  Wortes erst ab neun Zeichen umbrechen. Manuelle Zeilenumbrüche einschließlich leerer Zeilen erhalten;
  Absätze als Klartext behandeln, keine HTML-Erkennung. Gesamten Block und jede
  Zeile zentrieren. Die Layoutmessung nutzt dieselbe Schrift und dieselben Grenzen
  wie die anschließende Ausgabe; nicht die Abmessungen des Seitenleisteneditors.
- Für jede Kandidatengröße abbrechen, sobald die zulässige Höhe überschritten ist;
  sehr lange Texte dürfen nicht für jede Größe vollständig gelayoutet werden.
  Sind auch 10 Pixel zu groß, unveränderten Text speichern, die innerhalb des
  Textbereichs sichtbaren Zeilen bei 10 Pixeln zeichnen und `text_overflow` setzen.
  Der Hinweis am Textfeld benennt ausdrücklich die unvollständige Anzeige. Es gibt
  keinen stillen Zuschnitt und keine erzwungene Kürzung des gespeicherten Inhalts.
- Reiner Leerraum zählt für die Darstellung als fehlender Text, wird aber nicht
  beim Speichern getrimmt. Noch nicht aufgelöste Icon-Inhalte beeinflussen in diesem
  Schritt das Textlayout nicht; der Katalog wird erst in 001-03 angeschlossen.
- Den vorhandenen relativen Luminanzvergleich aus `TouchButton.set_color` in
  die Rasterung übernehmen: bei Luminanz über 0,179 Schwarz, sonst Weiß.
  `foreground is not None` überschreibt die Automatik. Farbwechsel in Automatik
  berechnen den Vordergrund neu; manuelle Farben bleiben erhalten.

## Umsetzungsschritte

1. `rendering.py` (neu) für Farbflächen, Textlayout, Overflow und RGB565-Ausgabe
   einführen. Die gemeinsame Kontrastberechnung aus der Widgetdarstellung übernehmen.
2. `protocol.py` auf validierte Pixelkacheln umstellen. Gesamtframe und partielle
   Aktualisierung weiter ohne Qt-Abhängigkeit aufbauen; Randpixel und Refresh erhalten.
3. `device.py` auf `set_tiles` umstellen. Besitzer-Thread, Zusammenfassen von
   Änderungen, Timeout/Reconnect und revisionsgenaue Bestätigung beibehalten.
4. `gui.py` an die gemeinsame Rasterung anschließen. `TouchButton` zeichnet das
   Bild und separate Zustandsrahmen; der Mutationspfad übergibt Kacheln an den Worker.
5. Rechts einen `QPlainTextEdit`, Overflow-Hinweis und Vordergrund-Automatik mit
   Farbdialog und HEX-Eingabe ergänzen. Feldaktualisierung bei Auswahl signalblockiert;
   jede echte Texteingabe übernimmt den Zustand sofort und verwendet den vorhandenen
   Speichertimer. Dialogabbruch stellt nur die bearbeitete Vordergrundfarbe wieder her.
   Übertragungsstatus und CLI-Beschreibung in `app.py` auf Gestaltung statt
   ausschließlich Farben beziehen.
6. Tests für Renderer (neu), Geräteausgabe und GUI ergänzen, bestehende Tests auf
   die Kachelübergabe anpassen und die README um Text, Automatik und Hinweise erweitern.

## Tests und Abnahme

- **AK3–AK5:** `tests/test_rendering.py` (neu) prüft Klartext mit Umlauten,
  manuelle Umbrüche, Leerzeilen, lange Wörter, Schrumpfen bis zur Untergrenze,
  Leerraum und extrem langen Text. Bounding- und Pixelprüfungen statt
  plattformabhängiger Glyphen-Snapshots. `tests/test_gui.py` prüft den sichtbaren
  Overflow-Hinweis beim ausgewählten Button und seinen Wechsel zur richtigen Auswahl.
- **Vorbereitung für AK8 (Abschluss in 001-03):** Automatik für schwarze/weiße Hintergründe, manueller Vordergrund über
  Hintergrundänderungen hinweg sowie Rückkehr zur Automatik testen; Vordergrunddialog
  abbrechen und HEX-Zwischenstände prüfen.
- `tests/test_protocol.py`: absichtlich nicht einfarbige Kacheln mit verschiedenen
  Pixeln an allen vier Ecken verwenden, um Zeilenreihenfolge, Rand, Byte-Reihenfolge
  und partielle Updates unabhängig vom Renderer zu prüfen. Ungültige Länge/Anzahl
  ablehnen. Bestehende Handshake-, Framing- und Timeout-Prüfungen erhalten.
- `tests/test_device.py`: Updates während Upload und nach Reconnect mit
  Kacheln simulieren, die sich nur im Textbild unterscheiden. Alte Bestätigungen
  dürfen den neuesten Stand weiterhin nicht als synchron markieren.
- GUI-Test: einmalige Renderausgabe mit dem Bild der Vorschau und dem an den
  simulierten Worker übergebenen Inhalt vergleichen; keine echte Hardware ansprechen.
  Text- und Farbwerte nach Speichern/Neustart erhalten, bei Speicherfehler Warnung
  und dirty-Status beibehalten. Selektionswechsel darf keinen Text überschreiben.
- Befehle mit RTK: `uv run pytest`, `uv run ruff check .`, `uv build`.
- Manuell am Live S: Umlaute, ein-/mehrzeilige Texte, schwarze/weiße und manuelle
  Vordergrundfarben sowie Overflow prüfen. Unter macOS und NixOS/Sway prüfen,
  dass Vorschau und Gerät denselben Umbruch zeigen. Nix: `nix build`, `nix run .`.

## Nicht Teil dieses Plans

Icon-Dateien, Suche, SVG-Rasterung und die Anordnung mit Icon folgen in 001-03.
Keine Schriftartauswahl, Hintergrunddienste oder Touch-Aktionen.

## Risiken

Qt-Schriftmetriken unterscheiden sich zwischen Plattformen; entscheidend ist die
Übereinstimmung der jeweiligen Vorschau mit ihrem Gerätebild, keine identische
Rasterung verschiedener Betriebssysteme. 10 Pixel sind eine Ausgangsgröße, deren
Lesbarkeit am realen Display geprüft werden muss. Große Widget-Vorschauen dürfen
keinen vom Gerät abweichenden Umbruch verdecken.

## Technische Quellen

Die Qt-Dokumentation beschreibt Layoutmessung und anschließendes Zeichnen derselben
Zeilen über [QTextLayout](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QTextLayout.html).
Die Implementierung bleibt innerhalb der bereits deklarierten PySide6-Versionen.


## Abnahmestand am 2026-12-17

Die Umsetzung ist implementiert und committet. Der Nutzer hat den Plan nach den
Anpassungen an Wortumbruch und Bildschirmvorschau am 2026-12-17 abgenommen und
den Status `umgesetzt` sowie den Merge nach `main` ausdrücklich freigegeben.
Die nachstehend dokumentierten Grenzen der Plattformprüfung bleiben erhalten;
sie blockieren den Abschluss auf ausdrücklichen Nutzerwunsch nicht.

| Kriterium | Nachweis | Ergebnis |
| --- | --- | --- |
| A3 | `test_plain_unicode_wrapping_and_padding`, `test_manual_line_breaks_and_empty_lines_are_preserved`, `test_renderer_chooses_largest_fitting_size_including_minimum`, `test_extreme_text_stops_layout_early_and_reports_overflow` | Automatisch erfüllt: Klartext, Umlaute, Umbruch, Schriftanpassung 26–10, Leerraum und begrenztes Layout. |
| A4 | `test_each_line_and_complete_block_are_centered`, Pixel-Boundingtests | Automatisch erfüllt: Block und jede Zeile zentriert, 6 Pixel Innenabstand. |
| AK3 | Unicode-/Umbruchtests und `test_text_input_is_live_literal_and_preserved_after_restart` | Automatisch erfüllt; Sichtprüfung von Umbruch und Lesbarkeit am Gerät offen. |
| AK4 | `test_overflow_warning_follows_selected_button_and_disappears_when_text_fits` | Automatisch erfüllt, sichtbarer Hinweis bei der richtigen Auswahl; vollständiger Text bleibt erhalten. |
| AK5 | Zentrierungs- und Pixeltests für ein- und mehrzeilige Inhalte | Automatisch erfüllt; visuelle Geräteabnahme offen. |

Zusätzliche Nachweise:

- Pixelweise Prüfung der expliziten Little-Endian-RGB565-Konvertierung und der
  einmaligen Renderausgabe bis zur tatsächlichen Widgetdarstellung und Worker-Übergabe.
- Gemusterte Transportkacheln mit vier verschiedenfarbigen Ecken, vollständige
  Zeilenprüfung, schwarze Displayränder, Teilupdates und Refresh ohne Pixeländerung.
- Updates während Upload, Reconnect nach Verbindungsfehler und nach abgebrochenem
  Update, unveränderliche Bytes sowie revisionsgenaue Bestätigungen auch bei
  unveränderten Pixeln. Keine echte Hardware in Tests angesprochen.
- Automatik Schwarz/Weiß, manueller Vordergrund über Hintergrundwechsel hinweg,
  Rückkehr zur Automatik, HEX-Zwischenstände, Dialogabbruch/Auswahlwechsel und
  verspätete Dialogsignale; getrennte Speicherfehler und Übertragungsbestätigungen.

Ausgeführte Prüfungen (jeweils über RTK):

- Ausgangsstand: 57 Tests, Ruff und `uv build` erfolgreich; keine Altfehler.
- `uv run pytest`: 89 erfolgreich.
- `QT_QPA_PLATFORM=cocoa uv run pytest tests/test_gui.py tests/test_text_editor.py tests/test_rendering.py`:
  34 erfolgreich. Dabei gefundene Verzerrung durch native QPushButton-Layoutabstände
  mit `WA_LayoutUsesWidgetRect` behoben und erneut geprüft.
- `uv run ruff check .`: erfolgreich; Formatprüfung aller geänderten Python-Dateien
  außer dem bereits zuvor anders formatierten `app.py` erfolgreich.
- `uv build`: Wheel und Quelldistribution erfolgreich.
- Offscreen-Sichtprüfung mit Unicode, mehrzeiligem Text, manuellem Vordergrund und
  Overflow: Seitenleiste vollständig sichtbar, quadratische 76×76-Touchflächen;
  Mindestgröße mit sichtbarem Hinweis unter dieser Qt-Konfiguration 866×587.
- Gesamtdiff gegen `main` geprüft, `git diff --check` erfolgreich.
- `nix build` und `nix run .` versucht: `nix` ist auf diesem Mac nicht installiert.

Offen für die manuelle Abnahme:

- Am Live S unter macOS: Umlaute, ein-/mehrzeilige Texte, automatische und manuelle
  Vordergrundfarben, Overflow, identischer Umbruch zur Vorschau und Lesbarkeit bei 10 Pixeln.
- NixOS/Sway: `nix build`, Start über `nix run .`, dieselben Bedien- und Gerätetests.
  Die Cocoa-Tests ersetzen auch die menschliche macOS-Bedienprüfung nicht.

Abweichungen und Abwägungen:

- Text- und Vordergrundbedienung liegen in `text_editor.py`, damit `gui.py` auf
  Fenster und Mutationspfad beschränkt bleibt. Voraussetzungen/Lesehinweise in
  001-03 sind angepasst; die geplanten Modell- und Render-Schnittstellen bleiben erhalten.
- Keine neue Architekturentscheidung erforderlich: Rasterung und Pixelübergabe
  folgen dem Plan, die bestehenden ADRs decken Zustandsmodell, Threadgrenze und
  Speicherung ab. Kein Formatwechsel, keine neue zentrale Abhängigkeit, kein neuer ADR.
- Kein Remote eingerichtet: Branch von lokalem `main` bei `8889eac` abgezweigt.
  Alle Commits auf Nutzerwunsch ohne Signatur; Signaturkonfiguration unverändert.
  Kein Push, Merge oder PR.


### Anpassung nach Nutzerrückmeldung am 2026-12-17

Kurze Wörter sollen nicht bereits nach fünf oder sechs Zeichen geteilt werden.
Die Schriftwahl verwirft deshalb Kandidaten, die ein Wort mit bis zu acht Zeichen
innerhalb des Wortes umbrechen. Stattdessen wird die Schrift kleiner gewählt.
Ab neun Zeichen bleibt der automatische Umbruch innerhalb eines Wortes erlaubt;
Wortgrenzen und manuelle Zeilenumbrüche bleiben unverändert nutzbar. Die Regel
berücksichtigt Qt-UTF-16-Offsets auch bei Text mit Zeichen außerhalb des BMP.

Regressionstests prüfen „dictate“, acht- und neunstellige Wörter, mehrere Wörter,
Umlaute, Emoji und manuelle Umbrüche. `uv run pytest`: 95 erfolgreich; zusätzliche
Cocoa-Prüfungen für Rendering, GUI und Texteditor: 40 erfolgreich. Ruff und
Paketbuild erfolgreich. Die noch ausstehenden manuellen Abnahmen bleiben offen.
Keine neue Architekturentscheidung; lokale Layoutregel auf ausdrücklichen Nutzerwunsch.


### Scharfe Bildschirmvorschau nach Nutzerrückmeldung am 2026-12-17

Der Nutzer bestätigt die Wortumbrüche und die scharfe Schrift auf dem Gerät,
beobachtet aber unscharfe Ränder in der Anwendung. Ursache ist das Vergrößern der
bereits auf 90×90 Pixel gerasterten Schrift. Die Vorschau zeichnet nun die einmal
gemessenen `QTextLayout`-Objekte mit demselben gemeinsamen Zeichenpfad direkt in
Bildschirmauflösung. Umbruch, Schriftgröße, Innenabstand und Zentrierung bleiben
in Gerätekoordinaten festgelegt. Die Qt-Objekte bleiben im GUI-Thread; der Worker
erhält weiterhin nur RGB565-Bytes. Bei Fenstergrößenwechsel erfolgt kein neues Layout.

`tests/test_preview.py` reproduzierte den Fehler zunächst mit drei fehlschlagenden
Tests bei 2×-Pixeldichte und 90, 117 sowie 135 logischen Pixeln. Nach der Korrektur
stimmen die Glyphenkanten pixelgenau mit direkt in Bildschirmauflösung gezeichneter
Referenzschrift überein; die Tests verbieten zusätzlich ein erneutes Textlayout.
Die bestehende pixelgenaue Prüfung bei 90×90 und einfacher Pixeldichte bleibt erhalten.

Diese lokale Änderung der Vorschau folgt der ausdrücklichen Nutzerkorrektur am
ursprünglichen Plan. Keine neue Abhängigkeit oder Architekturentscheidung.
Die übrigen offenen manuellen Plattformprüfungen bleiben dokumentiert.

Prüfstand nach dieser Anpassung: 98 Tests erfolgreich, zusätzlich 43 Cocoa-Tests,
Ruff und Paketbuild erfolgreich. Ein Vorher-/Nachher-Vergleich für 24 Kombinationen
aus Text und Farben bestätigt bytegleiches RGB565, identische Gerätebilder und
denselben Overflow-Status.


### Abschluss und Nutzerabnahme am 2026-12-17

Der Nutzer bestätigt nach der Korrektur der Bildschirmvorschau „Passt jetzt“ und
weist ausdrücklich an, den Plan auf `umgesetzt` zu setzen und nach `main` zu mergen.
Die Wortumbrüche sowie die scharfe Schrift auf dem Gerät waren bereits bestätigt.
Status: `umgesetzt`. Die nicht durchgeführten NixOS-/Sway-Prüfungen bleiben als
Prüfgrenze dokumentiert; ihre Durchführung wird durch die Abnahme nicht behauptet.
Abschlusscommit und Merge erfolgen ohne Signatur. Kein Push.
