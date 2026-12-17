---
id: 001-03
title: Icons durchsuchen und allein oder mit Text darstellen
status: umgesetzt
depends_on: [001-02]          # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/001-touch-button-gestaltung.md
covers: [A1, A2, A5, A6, A7, A8, A9, A10, AK1, AK2, AK6, AK7, AK8, AK9, AK10, AK11, AK12, AK13] # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0007] # bei der Umsetzung zu beachten
base_commit: 064db55          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-12-16
---

# 001-03: Icons durchsuchen und allein oder mit Text darstellen

## Ergebnis

Nutzer wählen offline aus Phosphor und Simple Icons und zeigen das Icon allein
oder mit Text darüber beziehungsweise darunter identisch in Vorschau und Gerät an.

## Voraussetzungen

001-02 liefert `rendering.py` mit `render_button(appearance) -> RenderedButton`
(`image`, `rgb565`, `text_overflow`, `paint_preview`), ein gemeinsames 90×90-Layout
mit scharfer Vorschau in Bildschirmauflösung sowie Pixelkacheln
mit Revisionsbestätigung bis zum Gerät. Die rechte Seitenleiste enthält Text und
Vordergrund-Automatik in `text_editor.py` (`ButtonTextEditor`);
`MainWindow.set_button` ist der gemeinsame Mutationspfad.
Das Modell und die kompatible Persistenz aus 001-01 sind darüber verfügbar:
`ButtonAppearance.icon` und `text_position`, `MainWindow.buttons_config` und v2-JSON.

## Zuerst lesen

- Spec, die im Kopf genannten ADRs und
  [ADR-0007](../../adr/0007-button-appearance-config-and-icon-identities.md).
- `src/openloupe/config.py`, `gui.py`, `text_editor.py` und `rendering.py` nach den Vorgängern:
  Datenmodell, Mutationspfad und Textlayout.
- `pyproject.toml`, `flake.nix`, `THIRD_PARTY_NOTICES.md`: Paketdaten und Qt-Laufzeit.
- `tests/test_config.py`, `test_gui.py`, `test_rendering.py` und `test_device.py`
  unter `tests/`: Nachweise des vorhandenen Teilumfangs.

## Ausgangslage im Code

Am Basisstand gibt es keine Icon-Ressourcen, Browser oder SVG-Verarbeitung.
PySide6 ist bereits vorhanden. Die Nix-Konfiguration führt bislang QtBase und
unter Linux QtWayland auf. Hatchling packt das Python-Paket; die Fremdhinweise
werden zusätzlich per `force-include` eingebunden. Die Vorgänger haben den
beobachtbaren Mutations- und Ausgabepfad für Farben und Text bereits hergestellt.

## Lösungsweg

SVGs und ein normalisierter Suchkatalog werden mit dem Paket geliefert und über
`importlib.resources` geladen. Weder Start noch Build verlangen einen laufenden
Node-Prozess, ein CDN oder Downloads. Phosphor wird in einem einheitlichen **Bold**-Stil
geliefert; Simple Icons in seinen monochromen Formen. Die Spec verlangt keine
Stilauswahl, daher bleiben weitere Strichstärken außerhalb dieser Änderung.

Die mitgelieferten Ressourcen werden bei der Umsetzung einmal aus fest gewählten
veröffentlichten Bibliotheksständen importiert und im Repository eingecheckt.
Ein Importskript dokumentiert Quellversion/Commit, Archivprüfsumme, Anzahl und
übernommene Daten. Phosphors veröffentlichter Katalog ist als JavaScript-Modul
verfügbar: Bei Bedarf darf ein einmaliger, dokumentierter Import mit Node die
Metadaten in lokales JSON exportieren, das der Python-Importer zusammen mit den
Archiven verarbeitet. Node bleibt ausschließlich ein Werkzeug für die bewusste
Ressourcenaktualisierung und wird keine Anwendungs- oder Build-Abhängigkeit.
Keine Referenz auf einen beweglichen `latest`-Stand im Build.
Die konkreten Versionsnummern sind Import-Metadaten, keine Schnittstellenentscheidung.

Der Browser öffnet sich aus der rechten Seitenleiste als `QDialog` mit Suchfeld,
Katalogfilter und einem `QListView` im Icon-Modus. Ein Modell und Proxy filtern
die Daten, ein Delegate zeichnet sichtbare Einträge. Damit erzeugt der vollständige
Katalog weder tausende Widgets noch alle Vorschaubilder im Voraus.

## Schnittstellen und Daten

### Ressourcen und Suche

- **Neu:** `src/openloupe/resources/icons/` mit `catalog.json`, `manifest.json`,
  den SVGs unter `phosphor/` und `simple-icons/` sowie den zugehörigen Lizenztexten
  und Hinweisen. **Neu:** `scripts/import_icons.py` als manuell aufgerufener
  Importer für lokale Upstream-Archive; kein Import während Anwendung oder Build.
- **Neu:** `src/openloupe/icons.py` mit unveränderlichen `IconEntry`-Datensätzen
  (`id`, `library`, `name`, `keywords`, `resource`) und `IconCatalog`.
  `IconCatalog.entries` liefert die vollständige sortierte Folge;
  `resolve(icon_id) -> IconEntry | None` löst auch dokumentierte Alias-Kennungen
  auf; `svg(icon_id) -> bytes | None` lädt ausschließlich hinterlegte Ressourcen.
- IDs sind `phosphor:<name>` ohne `-bold`-Suffix beziehungsweise
  `simple-icons:<slug>`. Gleiche Begriffe in beiden Katalogen bleiben durch den
  Namensraum unterscheidbar. Originalkennung bei Auflösung eines Alias erhalten.
- Katalogeinträge enthalten Namen und vorhandene englische Tags, Kategorien
  und Aliase aus Phosphor. Simple Icons liefert Titel/Slug und vorhandene Aliase;
  keine Suchbegriffe erfinden und keine deutschen Übersetzungen voraussetzen.
- Suchnormalisierung: Unicode-`casefold`, Bindestriche/Unterstriche als Leerzeichen,
  Aufteilung in Wörter. Alle Suchwörter müssen als Teilstring im normalisierten
  Namen, Slug oder den Keywords vorkommen. Suche und Katalogfilter werden kombiniert.
  Leere Suche lässt alle Einträge des Filters sichtbar. Nach normalisiertem
  Anzeigenamen, dann ID sortieren. Keine zufällige oder serverseitige Reihenfolge.
- In den Manifestdaten Originalquellen, Bibliotheksstände, Dateiprüfsummen und
  Lizenzhinweise erhalten. `THIRD_PARTY_NOTICES.md` um beide Bibliotheken ergänzen;
  verfügbare Simple-Icons-Lizenzen und Quellen je Icon nicht durch pauschales CC0
  ersetzen. Die Kataloge enthalten alle Icons der gewählten Stände im gewählten Stil.

### Auswahl und Rasterung

- **Neu:** `src/openloupe/icon_picker.py` mit
  `IconPickerDialog(catalog, current_icon_id, parent=None)` und
  Signal `icon_selected(str)`. Suchfeld/Filter ändern nur die Trefferliste.
  Explizites „Auswählen“ oder Aktivieren eines Eintrags bestätigt und schließt;
  Abbrechen/Schließen verändert keinen Button. „Icon entfernen“ sitzt direkt
  in der Seitenleiste und setzt ausschließlich `icon=None`.
- Beim Öffnen den bearbeiteten Buttonindex festhalten; modaler Dialog verhindert
  einen Auswahlwechsel im Deck während der Auswahl. Ein markierter Suchtreffer
  allein ersetzt keine Zuweisung. Der Browser zeigt Namen und Bibliothek neben dem
  Vorschaubild; keine internen Ressourcenpfade im Bedienablauf.
- `render_button(appearance, icon_svg: bytes | None = None)` erweitert den
  bisherigen Renderer. Die GUI löst über den Katalog auf und übergibt SVG-Bytes;
  Renderlogik kennt weder Suchmodell noch Dateipfade. `RenderedButton` zusätzlich
  um `icon_missing: bool` ergänzen. Bei gesetzter Kennung ohne SVG den Restinhalt
  wie ohne Icon rendern und in der Seitenleiste auf das fehlende Icon hinweisen;
  Kennung unverändert speichern. Fehlerhafte SVGs wie fehlende Ressourcen behandeln.
- `QSvgRenderer` zeichnet zunächst eine transparente Maske. Den tatsächlichen
  Alpha-Inhalt anschließend mit derselben Vordergrundfarbe wie Text einfärben
  (`SourceIn`). Das erhält Formen und Transparenz auch bei originalen SVG-Farben.
  Seitenverhältnis aus SVG-ViewBox/Abmessungen explizit berechnen; nicht auf ein
  möglicherweise streckendes Standardverhalten des Renderers verlassen.
- Icon allein: proportional in das 78×78-Innenrechteck einpassen und zentrieren.
  Kein Abschneiden von Strichen. Phosphor nutzt die mitgelieferte ViewBox einschließlich
  ihrer vorgesehenen Formabstände; zusätzliches Abschneiden leerer SVG-Ränder entfällt.
- Kombination: Icon in eine 40×40-Fläche einpassen, 4 Pixel Abstand zum Text,
  Text mit 78 Pixel Breite und maximal 34 Pixel Höhe. Den bestehenden Algorithmus
  zur Schriftanpassung und Overflow-Meldung verwenden. Iconfläche, Abstand und
  tatsächlich benötigte Texthöhe als Gruppe vertikal zentrieren. `above` vertauscht
  nur ihre Reihenfolge, jede Zeile und das Icon bleiben horizontal zentriert.
  Ohne sichtbaren Text oder ohne aufgelöstes Icon gilt der jeweilige Einzelmodus.
- Ein begrenzter LRU-Cache für gerenderte Browser-Symbole, beispielsweise 256
  Einträge nach ID/Größe/Farbe, verhindert unbegrenztes Wachstum. SVG-Bytes dürfen
  bedarfsweise geladen werden. Die Geräteübergabe bleibt unverändert bei Pixelbytes.

## Umsetzungsschritte

1. Importskript, Ressourcen und normalisierten Katalog (alle neu) erstellen;
   Manifest und Lizenzhinweise ergänzen. Doppelte IDs, fehlende Dateien und nicht
   unterstützte SVGs beim Import beziehungsweise Ressourcentest erkennen.
2. `icons.py` (neu) mit Ressourcenauflösung, Alias-Unterstützung und den beschriebenen
   Suchdaten implementieren. Modell/Proxy und `icon_picker.py` (neu) anschließen.
3. `rendering.py` um SVG-Maske und beide Icon-Layouts erweitern. Bestehende Text-
   und Farbfälle unverändert halten; fehlende Icons ohne Verlust anderer Inhalte melden.
4. `gui.py` um Icon-Vorschau, Auswählen/Ersetzen/Entfernen und Positionswahl
   ergänzen. Alle Änderungen durch `set_button`, alle Warnungen aus dem Renderresultat;
   beim Selektionswechsel die Seitenleiste signalblockiert befüllen.
5. `pyproject.toml` und `flake.nix` für Ressourcen im Wheel/Quelldistribution und
   SVG-Laufzeit prüfen und bei Bedarf anpassen. Unter Nix QtSvg (`pkgs.qt6.qtsvg`)
   sowohl im Paket als auch in der Entwicklungsshell aufnehmen; PySide6 bleibt
   die Python-Abhängigkeit. Kein Webframework oder Icon-Font erforderlich.
6. Neue Katalog-/Browser-Tests und Gesamtabnahme ergänzen. README auf den
   vollständigen Umfang aktualisieren und Nutzung, Offline-Verhalten sowie die
   Grenzen fehlender Logos und nicht unterstützter App-Aktionen erklären.

## Tests und Abnahme

- **AK1–AK2:** `tests/test_gui.py` prüft vollständige Seitenleiste, isolierte
  Änderungen pro Auswahl sowie die vier Inhaltskombinationen. Entfernen von
  Text/Icon erhält die übrigen Werte. Selektionswechsel erzeugt keine unbeabsichtigte Änderung.
- **AK6–AK7:** `tests/test_rendering.py` verwendet quadratische und längliche
  Test-SVGs mit sichtbaren Randmarkierungen. Vollständigkeit, Proportion,
  Zentrierung, kleineres Icon bei Kombination und beide Textpositionen anhand
  resultierender Bildbereiche prüfen. Gemeinsame Vordergrundfarbe und Overflow
  auch bei Kombination testen; kein Snapshot bestimmter Systemschriftzeichen nötig.
- **AK8:** Dieselbe manuelle beziehungsweise automatische Farbe muss in Text
  und SVG-Maske erscheinen; Hintergrundwechsel und Rückkehr zur Automatik auch
  mit beiden Inhalten prüfen. Die Farbtests aus 001-02 bleiben erhalten.
- **AK9–AK10:** `tests/test_icons.py` und `tests/test_icon_picker.py` (beide neu)
  prüfen vollständige Eintragsanzahl gegen Manifest, IDs, alle drei Filter,
  Groß-/Kleinschreibung, Namens-/Keyword-Suche, Leer-Suche, keine Treffer und
  Abbrechen. Suchänderungen dürfen kein `icon_selected` auslösen. Eine bestätigte
  Auswahl und „Entfernen“ ändern ausschließlich den vorgesehenen Button.
- Katalogtests prüfen sämtliche Ressourcen auf Existenz und gültiges SVG sowie
  Lizenz-/Quellmetadaten aus dem Import. Ein großer synthetischer Katalog prüft,
  dass beim Öffnen nicht alle Einträge gerastert werden; sichtbare Einträge
  bleiben nach Filtern/Scrollen korrekt. Cache bleibt begrenzt.
- Konfigurationstests ergänzen: beide Namensräume und Textpositionen über einen
  Roundtrip; syntaktisch gültiges unbekanntes Icon bleibt trotz Warnung nach einer
  Farbänderung gespeichert. Alias löst dieselbe Ressource auf, ohne die gespeicherte
  Kennung stillschweigend umzuschreiben.
- **AK11–AK13:** Offline-GUI-Test stellt komplette Gestaltung ein, speichert,
  startet neu und verbindet einen simulierten Worker. Vorschau und letzter
  übertragener Kachelstand stimmen überein. Updates während Upload sowie nach
  Verbindungsunterbrechung schließen eine reine Icon-Änderung ein. Speicherfehler
  und veraltete Bestätigungen bleiben getrennt von erfolgreicher Übertragung sichtbar.
- Paketprüfung: mit RTK `uv run pytest`, `uv run ruff check .`, `uv build`.
  Wheel in temporärer Umgebung installieren und von außerhalb des Checkouts
  ohne Internet beide Kataloge öffnen und je ein SVG laden. Tests im Build dürfen
  keine Upstream-Downloads verwenden. Unter Nix: `nix build`, `nix run .`.
- Manuell macOS und NixOS/Sway, jeweils offline: Browser öffnen, scrollen, suchen,
  Filter wechseln, wählen und abbrechen. Am Live S alle vier Kombinationen,
  beide Textpositionen, kontrastreiche/manuelle Farben, Neustart und Reconnect
  prüfen. Hierbei Bold-Lesbarkeit und Schriftuntergrenze bei 90×90 beurteilen.

## Nicht Teil dieses Plans

Keine App-Startaktionen, Icon-Stilauswahl oder mehrfarbige Originaldarstellung.
Die Bibliotheken werden nicht automatisch aus dem Internet aktualisiert.

## Risiken und technische Quellen

Die SVG-Laufzeit muss in beiden Paketierungswegen vorhanden sein. Das Prüfen von
Dateien im Checkout reicht nicht als Wheel-/Nix-Nachweis. Große Kataloge benötigen
bedarfsweises Zeichnen; echte Laufzeiten bleiben bei der Umsetzung zu messen.

[Phosphor Core](https://github.com/phosphor-icons/core) stellt SVGs und Katalogdaten
bereit. [Simple Icons](https://github.com/simple-icons/simple-icons) liefert
Marken-SVGs und Metadaten; sein [Disclaimer](https://github.com/simple-icons/simple-icons/blob/develop/DISCLAIMER.md)
unterscheidet Projektlizenz und Lizenzen einzelner Icons.
[QSvgRenderer](https://doc.qt.io/qt-6/qsvgrenderer.html) ist die vorhandene Qt-basierte
Grundlage. Die verwendeten Funktionen müssen mit der Mindestversion PySide6 6.8
funktionieren, auch wenn die aktuelle Dokumentation neuer ist.

## Umsetzungs- und Abnahmestand (2026-12-17)

Implementierung auf `feat/001-03-icons-und-kombination`, ausgehend vom lokalen
`main` bei `2c3a206`. Kein Remote konfiguriert; ein Abgleich war nicht möglich.
Alle Codeblöcke sind ohne Signatur committet. Der Nutzer hat das Ergebnis am
2026-12-17 mit „Sieht alles gut aus, Aufgabe ist erledigt“ abgenommen. Der Plan
ist damit `umgesetzt`. Die nachfolgend als offen verzeichneten Plattform- und
Hardwareprüfungen bleiben als nicht nachgewiesen dokumentiert; aus der Abnahme
wird kein zusätzlicher technischer Prüfnachweis abgeleitet.

| Covers | Nachweis | Stand |
| --- | --- | --- |
| A1 | `test_icon_gui.py`: Auswahl, isolierte Änderungen und signalblockierte Felder | automatisch erfüllt |
| A2 | `test_four_content_combinations_and_independent_removal` | automatisch erfüllt |
| A5 | `test_icon_alone_uses_complete_proportional_inner_area`: quadratisch, quer, hoch | automatisch erfüllt |
| A6 | `test_combination_is_centered_separated_and_smaller`: beide Positionen | automatisch erfüllt |
| A7 | `test_icon_and_text_share_manual_and_automatic_color` und GUI-Farbbedienung | automatisch erfüllt |
| A8 | `test_icon_picker.py`: Filter, Namen/Keywords, leere/erfolglose Suche, Bestätigung | automatisch erfüllt |
| A9 | `test_complete_offline_restart_and_simulated_device_output`, Worker-Tests | automatisch erfüllt; Sichtprüfung offen |
| A10 | Offline-Neustarttest, Speicherfehler, Reconnect mit Icon-Änderung | automatisch erfüllt |
| AK1 | Auswahl ohne Farbdialog; Wechsel verändert keine Revision | automatisch erfüllt |
| AK2 | Vier Inhaltskombinationen; unabhängiges Entfernen | automatisch erfüllt |
| AK6 | Proportionen und maximale 78×78-Innenfläche anhand sichtbarer Pixel | automatisch erfüllt; Live S offen |
| AK7 | 40×40-Icon, Abstand, Zentrierung, beide Textpositionen und Overflow | automatisch erfüllt; Live S offen |
| AK8 | Automatik, manuelle gemeinsame Farbe, Hintergrundwechsel, Rückkehr zur Automatik | automatisch erfüllt |
| AK9 | 1.512 Phosphor-Bold- und 3.478 Simple-Icons-Einträge gegen Manifest geprüft | automatisch erfüllt |
| AK10 | Suche/Filter ohne Zuweisung; nur explizite Bestätigung verändert das Icon | automatisch erfüllt |
| AK11 | Gemeinsames Renderresultat für Vorschau und simulierten Gerätetransport | automatisch erfüllt; realer Live S offen |
| AK12 | Gesamte Gestaltung offline ändern, automatisch speichern, neu laden und senden | automatisch erfüllt; Hardware-Sichtprüfung offen |
| AK13 | Änderungen während Upload/Reconnect; alte Bestätigungen und Speicherfehler getrennt | automatisch erfüllt; realer Reconnect offen |

Prüfstand:

- Ausgangsstand: 98 Tests und Ruff erfolgreich, keine beobachteten Altfehler.
- Endstand: 126 Tests, `uv run ruff check .` und `uv build` erfolgreich.
- Auch mit Python 3.11.9 und der Mindestversion PySide6 6.8.0.2 bestehen alle
  126 Tests.
- Alle 4.990 SVGs sind gültig; Dateiprüfsummen, Quellen, Lizenzhinweise und
  Eintragszahlen geprüft. Wiederholter Import erzeugt dieselben Ressourcen.
- Wheel und Quelldistribution enthalten jeweils alle 4.990 SVGs; das Importskript
  liegt in der Quelldistribution. Hatchlings bestehende Paketdatenerfassung genügt.
- Wheel offline in frischer Umgebung installiert; außerhalb des Checkouts mit
  gesperrtem Netzwerk beide Browserfilter geöffnet und SVGs/Lizenzen geladen.
  Gemessen mit Qt 6.12: ca. 0,22 Sekunden bis zur ersten Darstellung,
  25 erzeugte Vorschaubilder. Synthetischer 10.000-Einträge-Test prüft bedarfsweises
  Zeichnen und die Cachegrenze von 256 Bildern.
- `nix build` und `nix run .` versucht: `nix: command not found`. QtSvg ist in
  Paket und Entwicklungsshell ergänzt; die tatsächliche Nix-Auswertung fehlt.
- Offen: native Offline-Bedienung unter macOS und NixOS/Sway sowie Sichtprüfung
  am Live S für alle vier Kombinationen, beide Positionen, Farben, Neustart,
  Reconnect, Bold-Lesbarkeit und Schriftuntergrenze.

Kleine Abweichungen/Entscheidungen:

- Sechs Simple-Icons-Slugs enthalten Unterstriche. OpenLoupe verwendet für diese
  IDs Bindestriche gemäß bestehender v2-Validierung; der originale Slug bleibt
  in den Upstream-Metadaten. Keine Änderung des persistenten Schemas.
- Die Seitenleiste ist scrollbar, damit alle Felder auch bei kleinen Fenstern
  zugänglich bleiben. Neue Icon-Bedienung liegt in `icon_editor.py`.
- SVG-Masken liegen in `svg.py` und werden von Browser und Button-Rasterung genutzt.
- Kein neuer ADR erforderlich: bestehende Modulgrenzen und Laufzeit bleiben
  erhalten, die dauerhaften Kennungen deckt ADR-0007 ab.
