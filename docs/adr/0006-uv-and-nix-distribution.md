---
status: accepted
date: 2026-12-29
---

# ADR-0006: Python-Paket mit uv sowie Nix-Flake für NixOS/Sway

## Context and Problem Statement

Dieselbe Anwendung soll auf dem vorhandenen Mac und einem NixOS-Rechner mit
Flakes und Sway laufen. Neben Python-Abhängigkeiten müssen auf NixOS die
Qt-/Wayland-Integration und der Zugriff auf den seriellen USB-Port berücksichtigt
werden. Ein startbarer Entwicklungsprototyp wird benötigt; fertige Installer
oder ein Release-Verfahren wurden noch nicht vereinbart.

## Considered Options

* Ein gemeinsames Python-Paket mit uv-Installation und zusätzlicher Nix-Flake bereitstellen.
* Auf allen Plattformen ausschließlich die Python-Abhängigkeiten aus dem Paketindex verwenden.
* Bereits im Prototyp eigenständige plattformspezifische Installationspakete bauen.

## Decision Outcome

Chosen option: "Ein gemeinsames Python-Paket mit uv-Installation und zusätzlicher Nix-Flake bereitstellen",
because der Anwendungscode gemeinsam bleibt und NixOS seine Laufzeitabhängigkeiten
einschließlich Qt Wayland über Nixpkgs beziehen kann.

`pyproject.toml` mit Hatchling definiert das installierbare Paket und den Einstiegspunkt
`openloupe`; `uv.lock` hält den Python-Abhängigkeitsstand fest. Unter macOS wird
mit `uv sync --locked` installiert. Die Nix-Flake bietet Paket, App, Entwicklungsshell
und ein NixOS-Modul mit einer auf das Live S beschränkten udev-Regel.
Die Python- und Qt-Abhängigkeiten des Nix-Pakets stammen aus Nixpkgs; Nix wertet
hierfür nicht die `uv.lock` aus.

Seit dem 2026-12-29 baut eine GitHub Action aus demselben Paket zusätzlich eigenständige
Dateien mit PyInstaller: eine Linux-Executable und eine macOS-App je Architektur. Sie nutzen
die `uv.lock` und ergänzen die beiden Installationswege; unter NixOS bleibt die Flake der
vorgesehene Weg. Signierung, Notarisierung und ein Release-Verfahren sind weiterhin offen.

Der Gerätezugriff wird über udev und die Benutzergruppe `dialout` eingerichtet.
Die Desktop-Anwendung soll mit normalen Benutzerrechten laufen; sie ändert die
Systemkonfiguration nicht selbst.

### Consequences

* Good, because NixOS eine eigene Definition für Qt-Plugins, Wayland und Gerätezugriff erhält.
* Good, because ein gemeinsamer Python-Einstiegspunkt für beide Installationswege verwendet wird.
* Bad, because Abhängigkeitsdeklarationen in `pyproject.toml` und `flake.nix` gemeinsam gepflegt werden müssen.
* Bad, because uv und Nix unterschiedliche Versionen derselben Bibliotheken auflösen können.
* Bad, because die Flake derzeit `nixos-unstable` verwendet und noch keine `flake.lock`
  eingecheckt ist; ein reproduzierbar fixierter Nix-Abhängigkeitsstand ist damit noch nicht erreicht.
* Bad, because die Einrichtung der Geräteberechtigung auf NixOS eine Systemänderung
  und bei neuer Gruppenzugehörigkeit eine erneute Anmeldung erfordert.

### Confirmation

Implementierung: [pyproject.toml](../../pyproject.toml), [uv.lock](../../uv.lock)
und [flake.nix](../../flake.nix). Die bisherigen macOS-Prüfungen umfassten
Installation aus der Lockdatei, Tests, statische Codeprüfung und erfolgreichen
Build von Wheel und Quelldistribution. Sie bestätigen keine Nix-Auswertung.

Auf dem verfügbaren Mac ist Nix nicht installiert. Deshalb stehen `nix flake check`,
`nix build`, Start über `nix run .`, native Farbdialogprüfung unter Sway und
USB-Hardwaretest unter NixOS noch aus. Nach dem ersten erfolgreichen Auflösen
soll die erzeugte `flake.lock` geprüft und eingecheckt werden. Die Definition von
vier Systemarchitekturen in der Flake ist kein Nachweis getesteter Unterstützung.

Der eigenständige Linux-Build wurde am 2026-12-29 lokal in Containern erstellt und ohne
installiertes Python oder Qt unter Debian 13 und Fedora 43 mit X11 und Wayland gestartet.
Für die macOS-Builds ist nur ein Starttest im [Workflow](../../.github/workflows/build.yml)
vorgesehen, dessen erster Lauf noch aussteht. Gerätezugriff und Bedienung der eigenständigen
Dateien sind noch manuell zu prüfen.

## Pros and Cons of the Options

### Ein gemeinsames Python-Paket mit uv-Installation und zusätzlicher Nix-Flake bereitstellen

* Good, because die besondere NixOS-Laufzeitumgebung ausdrücklich berücksichtigt wird.
* Bad, because zwei Wege zur Auflösung und Bereitstellung von Abhängigkeiten gepflegt werden.

### Auf allen Plattformen ausschließlich die Python-Abhängigkeiten aus dem Paketindex verwenden

* Good, because nur ein Installationsweg dokumentiert werden müsste.
* Bad, because damit die NixOS-spezifische Integration von Laufzeitbibliotheken,
  Qt-Plugins und Geräteberechtigungen nicht durch eine Nix-Konfiguration beschrieben wäre.

### Bereits im Prototyp eigenständige plattformspezifische Installationspakete bauen

* Good, because Benutzer bei geeigneter Paketierung weniger Entwicklungswerkzeuge benötigen würden.
* Bad, because Installer, Plattformsignierung und Veröffentlichungsablauf zusätzlichen
  Umfang erzeugen, bevor die Linux-Hardwareanbindung bestätigt ist.

## More Information

Flakes und Sway wurden im Projektgespräch ausdrücklich als Zielumgebung genannt.
Die Installationsschritte stehen in der [Projekt-README](../../README.md).
[ADR-0001](0001-python-pyside6-desktop-gui.md) beschreibt den GUI-Stack.
Vor einer Veröffentlichung an weitere Benutzer ist die Entscheidung um ein
validiertes Paketierungs- und Release-Verfahren zu ergänzen oder zu ersetzen.
