# 001: Pläne zur Touch-Button-Gestaltung

- Spec: [001-touch-button-gestaltung](../../specs/001-touch-button-gestaltung.md)
- Code-Stand der Planung: `064db55`.
- Aufgeteilt, weil Seitenleistenbedienung und Migration, Text-Rasterung mit
  Geräteausgabe sowie der vollständige Icon-Katalog jeweils getrennte,
  prüfbare Änderungen mit eigenen Fehlerfällen sind.

| Plan | Ergebnis | Covers | Depends on |
| --- | --- | --- | --- |
| [001-01](01-seitenleiste-und-konfiguration.md) | Farben rechts bearbeiten und bisherige Dateien kompatibel laden | A11, AK14 | keine |
| [001-02](02-text-und-geraeteausgabe.md) | Texte mit Kontrastfarbe in Vorschau und Gerät anzeigen | A3, A4, AK3, AK4, AK5 | 001-01 |
| [001-03](03-icons-und-kombination.md) | Icons durchsuchen und allein oder mit Text darstellen | A1, A2, A5, A6, A7, A8, A9, A10, AK1, AK2, AK6, AK7, AK8, AK9, AK10, AK11, AK12, AK13 | 001-02 |

## Reihenfolge

1. Mit 001-01 beginnen; ADR-0007 ist akzeptiert.
2. 001-02 verwendet dessen Modell und Seitenleiste.
3. 001-03 erweitert dessen gemeinsame Bildausgabe und Bearbeitung um Icons.

Jeder Schritt hinterlässt eine startbare Anwendung mit grünen Tests. Die ersten
beiden Schritte erfüllen jeweils einen Teil des Gesamtumfangs; die vollständigen
Kriterien für die gemeinsame Bedienung und Persistenz schließt 001-03 ab.
Die Kette entsteht durch echte Übergaben und ist kein Vorschlag zur parallelen Arbeit.

## Überschneidungen

Alle drei Pläne verändern `gui.py`, Tests und die README. 001-01 und 001-03
berühren außerdem Konfiguration und Paketdaten, 001-02 und 001-03 die Rasterung.
Diese Pläne werden nacheinander umgesetzt.

## ADR-Prüfung

- **Neu akzeptiert:** [ADR-0007](../../adr/0007-button-appearance-config-and-icon-identities.md).
  Das neue persistente Schema und Icon-Kennungen binden künftige Versionen an eine
  Import- und Zuordnungsstrategie. Eine Umkehr betrifft vorhandene Benutzerdateien.
  Alle drei Pläne bauen darauf auf. Die Freigabe des Nutzers vom 2026-12-16
  ist in ihren Metadaten berücksichtigt; die Abhängigkeiten untereinander bleiben bestehen.
- **Keine Ablösung:** ADR-0002 erlaubt versionierte Schemaentwicklung. JSON,
  Offline-Sollzustand und atomare Speicherung bleiben gültig. Die Beschreibungen
  konkreter Farbtupel in ADR-0004 dokumentieren den bisherigen Stand; Thread-Besitz,
  Zusammenfassen von Zwischenständen und Revisionsbestätigungen bleiben erhalten.
- **Kein eigener ADR für Rasterung:** Qt-Bilder und unveränderliche Pixelbytes
  erweitern die bestehenden Modulgrenzen ohne neue Laufzeit oder öffentliche
  Schnittstelle. Der Renderer bleibt lokal austauschbar.
- **Kein eigener ADR für Icon-Ressourcen:** Beide Bibliotheken sind Produktvorgaben.
  SVG-Rendering nutzt bereits vorhandenes PySide6; Browser, Cache und Phosphor-Stil
  lassen sich lokal ändern. Die dauerhafte Bindung ihrer Kennungen deckt ADR-0007 ab.
- **Kein eigener ADR für Seitenleistenlayout und Textmaße:** Dies sind lokal
  änderbare Gestaltungsentscheidungen mit visueller Abnahme.

## Wesentliche Risiken

- Die reale Lesbarkeit von Schrift und Phosphor-Stil muss auf dem 90×90-Display
  geprüft werden; Offscreen-Tests ersetzen das nicht.
- Vollständige Kataloge dürfen keine tausenden Widgets oder synchron gerasterten
  Vorschaubilder beim Öffnen verursachen. 001-03 verwendet ein Modell mit bedarfsweiser Darstellung.
- Schema-Version 2 ist für ältere OpenLoupe-Versionen nach der ersten Änderung
  nicht mehr lesbar; die bestehenden Dateien bleiben bis dahin unverändert.
- SVG-Unterstützung und Ressourcen müssen im gebauten Wheel und unter NixOS
  geprüft werden. Der bisherige macOS-Nachweis bestätigt diese Erweiterung nicht.
- Simple Icons stellt Lizenz- und Markenhinweise pro Icon bereit. Die mitgelieferten
  Hinweise müssen erhalten bleiben; Projekt-CC0 ist keine pauschale Lizenz aller Logos.
