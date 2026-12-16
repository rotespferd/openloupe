---
status: accepted
date: 2026-12-16
---

# ADR-0001: Desktop-GUI mit Python und PySide6 / Qt Widgets

## Context and Problem Statement

OpenLoupe soll unter macOS und Linux eine Desktop-GUI mit möglichst nativem
Bediengefühl anbieten; die konkrete Linux-Umgebung ist NixOS mit Sway.
Die Geräteanordnung soll erkennbar sein, ohne das Gehäuse fotorealistisch nachzubilden.
Benötigt werden zunächst Farbauswahl und HEX-Eingabe für 15 Touchflächen;
Programmiersprache und Framework wurden zur Auswahl freigegeben.

## Considered Options

* Eine gemeinsame Desktop-GUI mit Python und PySide6 / Qt Widgets.
* Eine Weboberfläche in einer Desktop-Hülle wie Electron oder Tauri.
* Separate plattformspezifische Anwendungen für macOS und Linux.

## Decision Outcome

Chosen option: "Eine gemeinsame Desktop-GUI mit Python und PySide6 / Qt Widgets",
because sich damit die gewünschten Widgets und Dialoge in einer gemeinsamen
Python-Anwendung umsetzen lassen und die Gerätekommunikation im selben Programm
integriert werden kann. Qt übernimmt die Plattformintegration; unter Linux wird
Wayland über die Nix-Paketierung berücksichtigt.

Die GUI verwendet Qt Widgets und `QColorDialog` ohne erzwungenen Qt-Ersatzdialog.
Eine separate HEX-Eingabe steht unabhängig von den Eigenschaften des Plattformdialogs
zur Verfügung. Farbflächen werden gestaltet, Drehregler und physische Tasten als
einfache Platzhalter gezeichnet.

### Consequences

* Good, because GUI und Geräteanbindung eine gemeinsame Sprache und Codebasis nutzen.
* Good, because Standardwidgets und Plattformdialoge das gewünschte Desktop-Verhalten unterstützen.
* Bad, because Python und Qt als Laufzeitabhängigkeiten ausgeliefert oder installiert werden müssen.
* Bad, because Dialoge und Erscheinungsbild unter Linux von der Qt-Plattformintegration
  abhängen; ein identisches oder überall vollständig natives Aussehen wird nicht zugesichert.

### Confirmation

Die Abhängigkeiten stehen in [pyproject.toml](../../pyproject.toml), die Widgets in
[gui.py](../../src/openloupe/gui.py). [test_gui.py](../../tests/test_gui.py) prüft
Offline-Bearbeitung, Live-Farbvorschau und Wiederherstellung beim Abbrechen.
Diese Tests laufen mit dem Offscreen-Backend und belegen keine native Dialogintegration.
Die GUI wurde unter macOS gestartet; das Bediengefühl und die Farbdialogintegration
unter NixOS/Sway müssen noch manuell geprüft werden.

## Pros and Cons of the Options

### Eine gemeinsame Desktop-GUI mit Python und PySide6 / Qt Widgets

* Good, because die benötigten Desktop-Steuerelemente ohne zusätzliche Weboberfläche implementiert werden.
* Bad, because Plattformintegration und Paketierung von Qt berücksichtigt werden müssen.

### Eine Weboberfläche in einer Desktop-Hülle wie Electron oder Tauri

* Good, because sich das Layout mit Webtechnologien gestalten ließe.
* Bad, because zusätzlich die Einbindung der Gerätekommunikation und der Systemdialoge
  in die Desktop-Hülle entschieden werden müsste.

### Separate plattformspezifische Anwendungen für macOS und Linux

* Good, because jede GUI unmittelbar auf ihre Plattform zugeschnitten werden könnte.
* Bad, because beide Oberflächen separat implementiert und gepflegt werden müssten.

## More Information

Rückwirkend dokumentierte Technologieentscheidung aus der ersten Umsetzung.
[ADR-0006](0006-uv-and-nix-distribution.md) beschreibt die Paketierung.
Bei Anforderungen an andere UI-Technologien oder nicht erfüllbare Plattformintegration
ist diese Entscheidung neu zu bewerten.
