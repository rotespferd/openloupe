# 001: Touch-Buttons mit Text und Icons gestalten

- Status: Entwurf
- Datum: 2026-12-16
- Relevante ADRs: [0001](../adr/0001-python-pyside6-desktop-gui.md),
  [0002](../adr/0002-local-json-offline-configuration.md),
  [0003](../adr/0003-direct-usb-serial-protocol.md),
  [0004](../adr/0004-device-worker-and-state-synchronization.md),
  [0005](../adr/0005-foreground-process-lifecycle.md),
  [0006](../adr/0006-uv-and-nix-distribution.md)

## Zusammenfassung

Nutzer von OpenLoupe können die 15 Touch-Buttons ihres Loupedeck Live S neben
der bisherigen Hintergrundfarbe mit frei eingegebenem Text und einem ausgewählten
Icon gestalten. Eine rechte Seitenleiste bündelt die Einstellungen des ausgewählten
Buttons. Die Gestaltung erscheint in der Anwendung und auf dem Gerät, bleibt lokal
gespeichert und lässt sich auch ohne angeschlossenes Gerät bearbeiten.

## Ausgangslage und Problem

Bisher lassen sich ausschließlich Hintergrundfarben einstellen. Die Zahlen 1–15
in der Anwendung dienen der Orientierung und erscheinen nicht auf dem Gerät.
Farbe allein erlaubt keine eindeutige Beschriftung mit Namen oder Symbolen.
Texte, allgemeine Symbole und App- beziehungsweise Markenlogos sollen Buttons
erkennbar machen und ihre spätere Verwendung zum Öffnen von Apps vorbereiten.

## Ziele

- Z1: Touch-Buttons durch verständliche Beschriftungen und Symbole unterscheiden können.
- Z2: Die gesamte Gestaltung eines Buttons an einer gemeinsamen Stelle bearbeiten können.
- Z3: Die gewünschte Darstellung unabhängig von der Geräteverbindung vorbereiten und erhalten.

## Nicht-Ziele

- Apps starten oder andere Aktionen durch Touch-Eingaben auslösen. Dies ist eine spätere Funktion.

## Anforderungen

- **A1 – Auswahl und Seitenleiste:** Ein Klick auf einen der 15 Touch-Buttons
  wählt ihn aus und zeigt rechts seine Einstellungen für Hintergrundfarbe, Text,
  Icon, Vordergrundfarbe und Textposition. Änderungen betreffen ausschließlich
  den ausgewählten Button. Die Auswahl allein öffnet keinen Farbdialog.
- **A2 – Unabhängige Inhalte:** Jeder Button besitzt weiterhin eine wählbare
  Hintergrundfarbe. Text und Icon sind unabhängig optional, veränderbar und
  entfernbar. Ohne beide Inhalte erscheint auf dem Gerät nur die Hintergrundfarbe.
- **A3 – Freitext:** Text wird als wörtlicher Inhalt angezeigt und unterstützt
  manuelle Zeilenumbrüche sowie automatischen Zeilenumbruch. Die Schriftgröße
  passt sich dem verfügbaren Platz an. Passt der Text selbst bei der kleinsten
  vorgesehenen lesbaren Schriftgröße nicht vollständig hinein, erscheint ein
  Hinweis beim betroffenen Textfeld; Text darf nicht unbemerkt abgeschnitten werden.
- **A4 – Text allein:** Ohne Icon ist der Text horizontal und vertikal zentriert.
  Bei mehreren Zeilen ist der Textblock zentriert und jede Zeile mittig ausgerichtet.
- **A5 – Icon allein:** Ohne Text erscheint das Icon horizontal und vertikal
  zentriert, proportional skaliert und innerhalb des vorgesehenen Innenabstands
  so groß wie möglich. Kein Teil des Icons wird abgeschnitten.
- **A6 – Kombination:** Bei Text und Icon kann der Nutzer pro Button zwischen
  Text oberhalb und unterhalb des Icons wählen. Beide Inhalte sind horizontal
  zentriert und überlappen sich nicht. Das Icon ist kleiner als bei einer Darstellung
  ohne Text, bleibt proportional und vollständig sichtbar.
- **A7 – Vordergrundfarbe:** Text und Icon teilen sich eine Vordergrundfarbe.
  Standardmäßig wird abhängig von der Hintergrundfarbe automatisch Schwarz oder
  Weiß für besseren Kontrast gewählt. Alternativ lässt sich eine gemeinsame
  Vordergrundfarbe frei auswählen und anschließend wieder zur Automatik wechseln.
- **A8 – Icon-Browser:** In der Anwendung können sämtliche mitgelieferten Icons
  aus Phosphor und Simple Icons visuell durchstöbert und über eine gemeinsame
  Suche ausgewählt werden. Die Suche unterstützt englische Icon-Namen und
  vorhandene englische Suchbegriffe. Ein Filter bietet „Alle“, „Symbole“
  (Phosphor) und „Marken“ (Simple Icons). Eine leere Suche zeigt den durch den
  Filter gewählten Katalog; eine Suche ohne Treffer zeigt einen entsprechenden
  Hinweis. Die Suche selbst verändert das aktuell zugewiesene Icon nicht.
- **A9 – Vorschau und Übertragung:** Jede gültige Gestaltungsänderung aktualisiert
  ohne zusätzlichen Übernehmen-Schritt die Vorschau und bei bestehender Verbindung
  die Gerätedarstellung. Inhalt, Anordnung und Proportionen entsprechen einander;
  die Vorschau berücksichtigt den begrenzten Platz auf dem Gerät.
- **A10 – Speicherung und Offline-Betrieb:** Sämtliche Einstellungen werden
  automatisch lokal gespeichert und nach einem Neustart wiederhergestellt.
  Ohne Gerät sind alle Einstellungen einschließlich Icon-Auswahl und Vorschau
  nutzbar. Beim Verbinden oder Wiederverbinden erscheint der vollständige aktuelle
  Stand. Speicher- und Übertragungsstatus bleiben getrennt erkennbar.
- **A11 – Bestehende Konfigurationen:** Bereits vorhandene gültige
  Farbkonfigurationen bleiben nutzbar. Ihre 15 Hintergrundfarben und deren
  Zuordnung bleiben erhalten; Text und Icon sind zunächst leer.

## Akzeptanzkriterien

- [ ] **AK1 (A1):** Nach einem Klick auf einen anderen Button zeigt die rechte
  Seitenleiste dessen Werte, ohne einen Farbdialog zu öffnen. Eine anschließende
  Änderung verändert nur diesen Button.
- [ ] **AK2 (A2):** Für einen Button lassen sich alle vier Kombinationen herstellen:
  nur Hintergrund, Hintergrund mit Text, Hintergrund mit Icon sowie Hintergrund
  mit Text und Icon. Das Entfernen eines Inhalts erhält den anderen und die Farbe.
- [ ] **AK3 (A3):** Ein Text mit Umlauten und manuellem Zeilenumbruch erscheint
  wörtlich mit diesem Umbruch. Ein längerer Text wird automatisch umgebrochen
  und bei Platzbedarf kleiner dargestellt.
- [ ] **AK4 (A3):** Ein Text, der auch bei der kleinsten vorgesehenen lesbaren
  Schriftgröße nicht vollständig hineinpasst, erzeugt einen sichtbaren Hinweis
  am Textfeld. Seine Unvollständigkeit bleibt nicht unbemerkt.
- [ ] **AK5 (A4):** Ohne Icon liegen ein einzeiliger Text und ein mehrzeiliger
  Textblock jeweils mittig auf dem Button; einzelne Zeilen sind mittig ausgerichtet.
- [ ] **AK6 (A5):** Ein quadratisches und ein längliches Icon erscheinen ohne
  Text jeweils mittig, unverzerrt und vollständig. Unter Einhaltung des
  Innenabstands lässt sich ihre Größe nicht weiter erhöhen, ohne den Platz zu überschreiten.
- [ ] **AK7 (A6):** Bei vorhandenem Text und Icon verschiebt die Textposition
  den Text sichtbar über beziehungsweise unter das Icon. Das Icon ist kleiner
  als ohne Text; beide Inhalte bleiben zentriert, getrennt und das Icon vollständig.
- [ ] **AK8 (A7):** In der Automatik erscheint der Vordergrund auf schwarzem
  Hintergrund weiß und auf weißem Hintergrund schwarz. Eine manuell gewählte
  Farbe gilt für Text und Icon, bleibt bei Hintergrundänderungen erhalten und
  lässt sich wieder durch die Automatik ersetzen.
- [ ] **AK9 (A8):** Ohne Suchbegriff sind beide mitgelieferten Kataloge vollständig
  durchstöberbar. Die Filter „Symbole“ und „Marken“ beschränken die Auswahl auf
  die jeweilige Bibliothek; „Alle“ umfasst beide.
- [ ] **AK10 (A8):** Die Suche nach einem vorhandenen englischen Namen oder
  hinterlegten Suchbegriff zeigt passende Icons innerhalb des gewählten Filters.
  Ein Begriff ohne Treffer zeigt einen Hinweis. Leeren der Suche stellt die
  ungefilterte Trefferliste des gewählten Katalogfilters wieder her. Erst das
  Auswählen eines Icons ersetzt das zuvor zugewiesene Icon.
- [ ] **AK11 (A9):** Änderungen an Farbe, Text, Icon oder Textposition werden
  ohne Übernehmen-Schritt in Vorschau und verbundenem Live S sichtbar. Beide
  zeigen dieselben Inhalte und dieselbe Anordnung; gerätebedingte Farbabweichungen
  sind zulässig.
- [ ] **AK12 (A10):** Ohne angeschlossenes Gerät können Farbe, Text, Icon und
  Anordnung bearbeitet und in der Vorschau geprüft werden. Nach regulärem
  Neustart sind die gespeicherten Werte unverändert vorhanden. Beim anschließenden
  Verbinden erscheinen sie auf dem Gerät.
- [ ] **AK13 (A9, A10):** Nach mehreren Änderungen während einer Unterbrechung
  zeigt das erneut verbundene Gerät den zuletzt bearbeiteten Gesamtstand.
  Bei fehlgeschlagener Speicherung wird ein Speicherfehler angezeigt; eine
  erfolgreiche Geräteübertragung wird nicht als erfolgreiche Speicherung ausgegeben.
- [ ] **AK14 (A11):** Eine gültige bisherige Konfiguration mit 15 unterschiedlichen
  Farben wird ohne Verlust der Farben oder Vertauschung der Positionen geladen.
  Auf dem Gerät erscheinen zunächst weiterhin ausschließlich diese Farbflächen.

## Rahmenbedingungen

- **Nutzervorgabe:** Phosphor für allgemeine Symbole und Simple Icons für App-
  und Markenlogos stehen gemeinsam zur Auswahl. Englische Suche genügt vorerst.
- **ADR-0001 und ADR-0006:** Die Funktion gehört zur bestehenden Desktop-Anwendung
  für macOS und Linux einschließlich NixOS/Sway und muss über beide vorhandenen
  Paketierungswege verfügbar sein. Python und PySide6 / Qt Widgets bleiben gesetzt.
  Farbdialog und HEX-Eingabe bleiben entsprechend ADR-0001 verfügbar.
- **ADR-0002:** Die lokale, versionierte JSON-Konfiguration bleibt der dauerhafte
  Sollzustand. Ungültige oder unbekannte Konfigurationen dürfen nicht stillschweigend
  überschrieben werden. Das bestehende reine Farbschema beschreibt den bisherigen
  Stand; die kompatible Erweiterung des Formats gehört in die spätere Planung.
- **ADR-0003:** Ausgabe auf den 15 jeweils 90 × 90 Pixel großen Touchflächen des
  Live S über die vorhandene Geräteanbindung. RGB565 und physische Displays können
  Farbabweichungen gegenüber der Vorschau verursachen.
- **ADR-0004:** Gerätekommunikation darf die Bearbeitung nicht blockieren. Der
  neueste Gesamtstand ist maßgeblich; kurzzeitige Zwischenstände dürfen entfallen.
  Nur tatsächlich bestätigte Stände dürfen als übertragen angezeigt werden.
- **ADR-0005:** Die Geräteverbindung bleibt an die laufende Anwendung gebunden.
  Sichtbare Inhalte bei geschlossener Anwendung werden nicht zugesichert.
- Keiner der akzeptierten ADRs muss für die hier festgelegten Anforderungen
  abgelöst werden. Der bisherige Umfang „nur Farbflächen“ ist laut ADR-Übersicht
  eine erweiterbare Produktvorgabe, kein dauerhaftes Architekturverbot.

## Annahmen

- Eine vorgegebene gut lesbare Schriftart genügt; Schriftart und Schriftgröße
  werden zunächst nicht manuell eingestellt. Die konkrete Schrift und kleinste
  lesbare Größe werden in der Gestaltung festgelegt.
- Bei erstmaliger Kombination steht der Text standardmäßig unter dem Icon.
- Ein leerer oder ausschließlich aus Leerraum bestehender Text gilt für die
  Wahl der Darstellung als nicht vorhanden.
- Vorschau und Icon-Kataloge sind nach Installation ohne Internetverbindung
  verfügbar; „alle Icons“ bezieht sich auf die mitgelieferten Bibliotheksstände.
- Logos folgen wie andere Icons der gemeinsamen Vordergrundfarbe; eine
  gesonderte mehrfarbige Originaldarstellung ist nicht vorgesehen.

## Technische Hinweise, unverbindlich

- Im Gespräch wurden SVG-Dateien sowie Phosphors Katalogdaten mit Namen,
  Suchbegriffen und Kategorien als geeignete Grundlage genannt. Ein kräftigerer
  Phosphor-Stil wurde wegen der kleinen Displays vorgeschlagen; seine tatsächliche
  Lesbarkeit ist am Gerät zu beurteilen.
- Font Awesome und Lucide wurden als Alternativen betrachtet. Die bestätigte
  Auswahl fiel auf Phosphor mit Simple Icons als Ergänzung für Markenlogos.
- Hintergrund zur Auswahl: [Phosphor-Katalog](https://github.com/phosphor-icons/core)
  und [Empfehlung des Phosphor-Teams für Markenlogos](https://github.com/orgs/phosphor-icons/discussions/392).
