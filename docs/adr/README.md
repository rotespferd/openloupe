# Architectural Decision Records

Dieses Verzeichnis dokumentiert Architekturentscheidungen von OpenLoupe mit Kontext,
Alternativen, Folgen und Möglichkeiten zur Bestätigung. Die ersten sechs ADRs erfassen
die im bisherigen Projektgespräch getroffenen und im Prototyp umgesetzten Entscheidungen
rückwirkend. Grundlage ist der Code aus Commit `d155b08`.

`accepted` bedeutet, dass die Entscheidung für den aktuellen Projektumfang gilt.
Es bedeutet nicht, dass alle Plattformen bereits getestet sind. Die Abschnitte
„Confirmation“ unterscheiden vorhandene Nachweise von noch offenen Prüfungen.
Die aufgeführten Alternativen dienen der rückwirkenden Einordnung; ein vollständiger
Vergleich durch implementierte Prototypen oder Benchmarks hat nicht stattgefunden.

| ADR | Entscheidung | Status |
| --- | --- | --- |
| [0001](0001-python-pyside6-desktop-gui.md) | Desktop-GUI mit Python und PySide6 / Qt Widgets | accepted |
| [0002](0002-local-json-offline-configuration.md) | Lokale JSON-Konfiguration als dauerhafter Sollzustand | accepted |
| [0003](0003-direct-usb-serial-protocol.md) | Direkte Geräteanbindung über USB-Seriell mit PySerial | accepted |
| [0004](0004-device-worker-and-state-synchronization.md) | Ein Geräte-Thread mit Bestätigungen und aktuellen Farbständen | accepted |
| [0005](0005-foreground-process-lifecycle.md) | Geräteverbindung an den Lebenszyklus der Desktop-Anwendung binden | accepted |
| [0006](0006-uv-and-nix-distribution.md) | Python-Paket mit uv sowie Nix-Flake für NixOS/Sway | accepted |
| [0007](0007-button-appearance-config-and-icon-identities.md) | Versionierte Button-Gestaltung mit dauerhaften Icon-Kennungen | accepted |
| [0008](0008-typed-button-actions-config.md) | Typisierte Button-Aktionen in Schema-Version 3 | accepted |

## Neue Entscheidungen dokumentieren

Neue ADRs erhalten die nächste freie vierstellige Nummer und einen beschreibenden
Dateinamen. Als Ausgangspunkt dient [das Template](template.md), das die vom
Projekt vorgegebenen Abschnitte verwendet. Der Inhalt wird auf Deutsch verfasst,
die Abschnittsnamen und Statuswerte bleiben auf Englisch.

Entwürfe beginnen mit `proposed`. Nach einer Entscheidung wird der Status auf
`accepted` oder `rejected` gesetzt und das Datum aktualisiert. Ersetzt eine neue
Entscheidung eine bestehende, bleibt der alte ADR erhalten und verweist mit
`superseded by ADR-XXXX` auf seinen Nachfolger. Beide ADRs werden miteinander verlinkt.

Ein neuer ADR ist für Entscheidungen mit erheblichen, konkret benennbaren Kosten
einer späteren Umkehr vorgesehen, etwa durch Datenmigrationen, stabile Schnittstellen
oder umfangreiche Umbauten. Prüfe zuerst, ob ein vorhandener ADR genügt oder eine
leicht umkehrbare Änderung besser im Code, README oder Commit erklärt wird.
Die Bezeichnung „Architektur“ allein rechtfertigt keinen neuen Record.
Einzelne Widget-Abmessungen, Farben und Polling-Intervalle bleiben Implementierungsdetails.
Die Abwägung und Erstellung unterstützt der lokale Skill
[adr-authoring](../../.agents/skills/adr-authoring/SKILL.md) einschließlich Template.

## Bewusst noch ohne eigene ADRs

- Plugins, Animationen und mehrere Konfigurationsprofile: außerhalb des
  vereinbarten ersten Prototyps; ihre Architektur wurde noch nicht entschieden.
- Mehrgeräteverwaltung und zusätzliche Loupedeck-Modelle: aktuell wird das erste
  gefundene Live S verwendet. Daraus wird keine dauerhafte Erweiterungsarchitektur abgeleitet.
- Release-Installer, Signierung und automatische Updates: noch nicht umgesetzt oder
  vereinbart. Die eigenständigen CI-Builds beschreibt ADR-0006.
- MIT-Lizenz: in [LICENSE](../../LICENSE) festgelegt; für diese erste Sammlung genügt
  die bestehende Lizenzdokumentation einschließlich der [Fremdhinweise](../../THIRD_PARTY_NOTICES.md).

Der ursprüngliche Umfang — 15 statische Farbflächen ohne ausgelöste Geräteaktionen —
war eine Produktvorgabe und bildet den Kontext der ersten ADRs. Er ist kein
dauerhaftes Architekturverbot für spätere Funktionen.
