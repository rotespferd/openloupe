# 002: Touch-Buttons mit Aktionen und Skriptausgaben belegen

- Status: Entwurf
- Datum: 2026-12-22
- Relevante ADRs: [0001](../adr/0001-python-pyside6-desktop-gui.md),
  [0002](../adr/0002-local-json-offline-configuration.md),
  [0003](../adr/0003-direct-usb-serial-protocol.md),
  [0004](../adr/0004-device-worker-and-state-synchronization.md),
  [0005](../adr/0005-foreground-process-lifecycle.md),
  [0006](../adr/0006-uv-and-nix-distribution.md),
  [0007](../adr/0007-button-appearance-config-and-icon-identities.md)

## Zusammenfassung

Nutzer von OpenLoupe können jeder der 15 Touchflächen ihres Loupedeck Live S eine
Aktion zuweisen: ein Programm starten, ein Skript starten oder die Ausgabe eines
Skripts anzeigen, die sich regelmäßig aktualisiert. So wird das Gerät zum Starter
für häufige Abläufe und zur Anzeige für Werte wie die CPU-Auslastung.

## Ausgangslage und Problem

Touch-Buttons lassen sich seit [Spec 001](001-touch-button-gestaltung.md) mit
Farben, Text und Icons gestalten, haben aber keine Funktion: Berührungen werden
ignoriert, und alle Inhalte sind statisch. Das Gerät kann deshalb weder etwas
auslösen noch veränderliche Informationen zeigen.

## Ziele

- Z1: Programme und eigene Skripte direkt vom Gerät aus starten können.
- Z2: Laufend aktualisierte, selbst bestimmte Informationen auf dem Gerät ablesen können.
- Z3: Am Gerät erkennen, ob eine Berührung angenommen wurde und ob etwas fehlgeschlagen ist.
- Z4: Später weitere Aktionstypen anbieten können, ohne bestehende Belegungen zu verlieren.

## Nicht-Ziele

- Betrieb bei geschlossener Anwendung, etwa als Tray-Anwendung, Hintergrunddienst
  oder mit Autostart. Das wäre ein eigenes späteres Vorhaben.
- Aktionen für Drehregler und runde Tasten. Sie folgen gegebenenfalls später.
- Mehrere Aktionen pro Button, etwa eine Skriptausgabe mit zusätzlicher eigener Tipp-Aktion.
- Skriptcode direkt in OpenLoupe schreiben und speichern.
- Icons oder Bilder in Skriptausgaben.
- Weitere Aktionstypen. Sie werden nur vorgesehen, nicht umgesetzt.

## Anforderungen

### Zuweisung

- **A1 – Aktion pro Button:** Jede Touchfläche hat genau eine Aktion: „Keine“,
  „Programm starten“, „Skript starten“ oder „Skriptausgabe anzeigen“. Sie wird in
  der Seitenleiste gewählt, die nur die Einstellungen der gewählten Aktion zeigt.
  Ein Klick auf einen Button in der Anwendung wählt ihn weiterhin nur aus.
- **A2 – Erweiterbarkeit:** Weitere Aktionstypen lassen sich später ergänzen, ohne
  dass Nutzer bestehende Belegungen neu anlegen müssen.
- **A3 – Auslösung am Gerät:** Eine Aktion wird beim Berühren ausgelöst, nicht erst
  beim Loslassen. Eine Berührung löst genau einmal aus. Bei „Keine“ geschieht nichts.

### Programm und Skript starten

- **A4 – Programm wählen:** Das Programm wird aus einer durchsuchbaren Liste der
  installierten Anwendungen gewählt oder als freier Befehl mit Argumenten eingegeben.
  Freie Befehle werden ohne Shell ausgeführt; Shell-Funktionen wie Pipes oder `&&`
  stehen darin nicht zur Verfügung.
- **A5 – Skript wählen:** Für „Skript starten“ und „Skriptausgabe anzeigen“ wird eine
  vorhandene Skriptdatei gewählt, optional mit Argumenten. OpenLoupe speichert den
  Verweis auf die Datei, nicht ihren Inhalt. Skripte werden direkt ausgeführt und
  müssen dafür ausführbar sein und ihren Interpreter selbst angeben. Andernfalls
  erscheint eine verständliche Fehlermeldung.
- **A6 – Eine Instanz pro Button:** Läuft das Skript eines „Skript starten“-Buttons
  noch, startet erneutes Antippen keine weitere Instanz. Andere Buttons sind davon
  nicht betroffen.
- **A7 – Schließen der Anwendung:** Gestartete Programme und mit „Skript starten“
  ausgeführte Skripte laufen nach dem Schließen von OpenLoupe weiter. Laufende
  Ausgabe-Skripte werden beendet.

### Skriptausgabe anzeigen

- **A8 – Aktualisierung:** Das Skript wird in einem pro Button einstellbaren
  Intervall von 1 Sekunde bis 24 Stunden in ganzen Sekunden ausgeführt; Standard
  sind 5 Sekunden. Antippen aktualisiert sofort. Es läuft nie mehr als eine Instanz
  pro Button, auch wenn das Skript länger als das Intervall braucht.
- **A9 – Klartext:** Die Standardausgabe erscheint als Text, auch mehrzeilig, nach
  denselben Regeln für Umbruch, Schriftgröße und Zentrierung wie fester Button-Text
  ohne Icon.
- **A10 – JSON:** Ist die Ausgabe ein JSON-Objekt, bestimmen `text`, `background` und
  `foreground` Text, Hintergrundfarbe und Schriftfarbe. Farben haben das Format
  `#RRGGBB`. Fehlende Farben kommen aus der Seitenleiste. Jede andere Ausgabe gilt
  als Klartext. Vom Skript gelieferte Werte verändern die gespeicherten
  Einstellungen nicht.
- **A11 – Gestaltung:** Hintergrund- und Schriftfarbe bleiben in der Seitenleiste
  einstellbar, einschließlich der automatischen Schriftfarbe. Icon und fester Text
  des Buttons werden nicht angezeigt, bleiben aber gespeichert und erscheinen nach
  dem Wechsel zu einer anderen Aktion wieder.
- **A12 – Fehler:** Lässt sich das Skript nicht starten, endet es mit einem Exit-Code
  ungleich 0 oder läuft es länger als 10 Sekunden, zeigt der Button „Fehler“ statt
  des letzten Werts. Nach 10 Sekunden wird das Skript abgebrochen. Die Seitenleiste
  nennt die Ursache. Das nächste Intervall versucht es erneut; ein erfolgreicher
  Lauf ersetzt die Fehleranzeige.
- **A13 – Unabhängigkeit vom Gerät:** Ausgabe-Skripte laufen auch ohne verbundenes
  Gerät, und die Vorschau zeigt den aktuellen Stand. Nach dem Verbinden erscheint
  dieser auch auf dem Gerät.

### Rückmeldung und Test

- **A14 – Rückmeldung beim Antippen:** Ein Button mit Aktion leuchtet beim Antippen
  am Gerät kurz auf, und das Gerät vibriert kurz. Die Vibration lässt sich für alle
  Buttons gemeinsam abschalten und ist standardmäßig an. Das Aufleuchten ist immer aktiv.
- **A15 – Fehler beim Starten:** Lässt sich ein Programm oder Skript nicht starten
  oder endet ein mit „Skript starten“ ausgeführtes Skript mit einem Exit-Code
  ungleich 0, zeigt der Button das einige Sekunden an und kehrt dann zu seiner
  Gestaltung zurück. Die Ursache steht in der Seitenleiste.
- **A16 – Testen:** „Jetzt ausführen“ in der Seitenleiste führt die Aktion des
  ausgewählten Buttons auch ohne verbundenes Gerät aus und zeigt das Ergebnis oder
  die Fehlermeldung.

### Speicherung

- **A17 – Speicherung:** Aktionen und ihre Einstellungen sowie die
  Vibrationseinstellung werden automatisch lokal gespeichert, nach einem Neustart
  wiederhergestellt und sind ohne Gerät bearbeitbar.
- **A18 – Bestehende Konfigurationen:** Alle bisher lesbaren Konfigurationen werden
  mit unveränderter Gestaltung übernommen; alle Buttons haben zunächst die Aktion
  „Keine“. Öffnen und Schließen ohne Änderung lässt die Datei unverändert. Nach der
  ersten Änderung müssen ältere OpenLoupe-Versionen sie nicht mehr lesen können.

## Akzeptanzkriterien

- [ ] **AK1 (A1):** Beim Wechsel der Aktion zeigt die Seitenleiste nur deren
  Einstellungen. Andere Buttons bleiben unverändert. Ein Klick auf einen Button in
  der Anwendung führt nichts aus.
- [ ] **AK2 (A2):** Das dokumentierte Konfigurationsformat kennzeichnet den
  Aktionstyp ausdrücklich, sodass ein weiterer Typ ergänzt werden kann, ohne die
  Bedeutung bestehender Belegungen zu ändern.
- [ ] **AK3 (A3):** Berühren und längeres Halten eines Buttons löst dessen Aktion
  genau einmal aus, und zwar vor dem Loslassen. Ein Button mit „Keine“ startet nichts,
  leuchtet nicht auf und vibriert nicht.
- [ ] **AK4 (A4):** Eine installierte Anwendung lässt sich über die Suche finden,
  zuweisen und unter macOS wie Linux per Berührung starten.
- [ ] **AK5 (A4):** Ein freier Befehl mit einem Argument, das Leerzeichen in
  Anführungszeichen enthält, erhält dieses als ein Argument. `&&` verkettet keine Befehle.
- [ ] **AK6 (A5):** Ein ausführbares Skript erhält die eingestellten Argumente. Eine
  Änderung am Dateiinhalt wirkt beim nächsten Lauf ohne neue Zuweisung. Fehlt die
  Datei oder ist sie nicht ausführbar, nennt die Fehlermeldung diesen Grund.
- [ ] **AK7 (A6):** Zweimaliges Antippen während eines 30 Sekunden laufenden Skripts
  ergibt genau eine Instanz. Nach deren Ende startet Antippen wieder eine.
- [ ] **AK8 (A7):** Nach dem Schließen von OpenLoupe laufen ein gestartetes Programm
  und ein mit „Skript starten“ ausgeführtes Skript weiter; ein laufendes
  Ausgabe-Skript ist beendet.
- [ ] **AK9 (A8):** Bei einem Intervall von 2 Sekunden ändert sich eine angezeigte
  Uhrzeit etwa alle 2 Sekunden. Bei 60 Sekunden aktualisiert Antippen sie sofort.
  Werte unter 1 Sekunde oder über 24 Stunden lassen sich nicht einstellen.
- [ ] **AK10 (A8):** Bei 1 Sekunde Intervall und 3 Sekunden Laufzeit läuft nie mehr
  als eine Instanz des Skripts.
- [ ] **AK11 (A9):** Die zweizeilige Ausgabe „CPU“ und „42 %“ erscheint zentriert in
  zwei Zeilen in Vorschau und Gerät.
- [ ] **AK12 (A10):** `{"text": "93 %", "background": "#C00000"}` zeigt „93 %“ auf
  Rot mit der Schriftfarbe aus der Seitenleiste. Liefert der nächste Lauf nur
  Klartext, gilt wieder die eingestellte Hintergrundfarbe. Unvollständiges JSON
  erscheint wörtlich als Text.
- [ ] **AK13 (A11):** Wird ein Button mit Icon und Text auf „Skriptausgabe anzeigen“
  und nach einem Neustart zurück auf „Keine“ gestellt, erscheinen Icon und Text wieder
  unverändert. Dazwischen sind beide nicht sichtbar.
- [ ] **AK14 (A12):** Exit-Code 1, eine fehlende Datei und ein Skript mit 20 Sekunden
  Laufzeit führen jeweils zu „Fehler“ auf dem Button und zur passenden Ursache in der
  Seitenleiste. Das 20-Sekunden-Skript wird nach 10 Sekunden abgebrochen. Nach
  Behebung erscheint beim nächsten Lauf wieder der Wert.
- [ ] **AK15 (A13):** Ohne Gerät aktualisiert sich die Vorschau weiter. Nach dem
  Verbinden zeigt das Gerät den aktuellen Stand.
- [ ] **AK16 (A14):** Beim Antippen eines Buttons mit Aktion leuchtet dieser am Gerät
  auf, und das Gerät vibriert. Bei abgeschalteter Vibration leuchtet er nur auf; die
  Einstellung bleibt nach einem Neustart erhalten.
- [ ] **AK17 (A15):** Ein nicht vorhandener Befehl und ein mit Exit-Code 1 endendes
  Skript zeigen den Fehler vorübergehend auf dem Button. Danach erscheint die
  ursprüngliche Gestaltung; die Ursache steht in der Seitenleiste.
- [ ] **AK18 (A16):** Ohne verbundenes Gerät führt „Jetzt ausführen“ alle drei
  Aktionstypen aus und zeigt jeweils Erfolg oder Fehlerursache.
- [ ] **AK19 (A17):** Nach einem Neustart sind alle ohne Gerät eingestellten Aktionen
  samt Argumenten und Intervallen unverändert vorhanden.
- [ ] **AK20 (A18):** Dateien der Versionen 1 und 2 werden mit unveränderter
  Gestaltung und Reihenfolge geladen, alle Aktionen stehen auf „Keine“. Öffnen und
  Schließen ohne Änderung lässt sie bytegleich.
- [ ] **AK21 (A8, A12):** Während ein Skript bis zum Abbruch hängt, bleiben die
  Anwendung bedienbar und andere Buttons auslösbar.

## Rahmenbedingungen

- **ADR-0001 und ADR-0006:** Die Funktion gehört zur bestehenden Desktop-Anwendung
  für macOS und Linux einschließlich NixOS/Sway und muss über beide
  Paketierungswege verfügbar sein.
- **ADR-0002 und ADR-0007:** Die lokale, versionierte JSON-Datei bleibt der dauerhafte
  Sollzustand. Ungültige oder unbekannte Konfigurationen werden nicht überschrieben.
  Das bisherige Format lässt keine zusätzlichen Felder zu; Aktionen erfordern daher
  eine neue Schema-Version.
- **ADR-0003:** Die vorhandene Geräteanbindung bleibt bestehen. Sie ignoriert
  Eingabeereignisse bisher bewusst und sendet keine Vibration; beides ist für dieses
  Vorhaben zu ergänzen und am realen Gerät zu prüfen.
- **ADR-0004:** Gerätekommunikation darf die Bearbeitung nicht blockieren. Das
  Zusammenfassen von Zwischenständen gilt weiterhin für die Darstellung, ist laut
  ADR aber für genau einmal auszuführende Aktionen ungeeignet. Die Verarbeitung von
  Berührungen ist deshalb in der Planung gesondert zu entscheiden.
- **ADR-0005:** Aktionen und Aktualisierungen laufen nur, solange die Anwendung
  geöffnet oder minimiert ist. Der Nutzer hat dies für dieses Vorhaben bestätigt.
- Kein akzeptierter ADR ist laut Nutzer abzulösen. Ob neue ADRs nötig sind, etwa zum
  Konfigurationsformat oder zur Aktionsverarbeitung, wird in der Planung abgewogen.

## Annahmen

- Ausgabe-Skripte laufen erstmals direkt nach dem Start der Anwendung sowie nach einer
  Änderung ihrer Einstellungen. Bis zum ersten Ergebnis erscheint nur die Hintergrundfarbe.
- Liefert ein erfolgreiches Skript keine Ausgabe oder ein JSON-Objekt ohne `text`,
  erscheint nur die Hintergrundfarbe.
- Ungültige Werte in einem JSON-Objekt werden wie fehlende behandelt; die Seitenleiste
  weist darauf hin. Unbekannte Felder werden ignoriert.
- Die automatische Schriftfarbe richtet sich nach der tatsächlich angezeigten, also
  gegebenenfalls vom Skript gelieferten Hintergrundfarbe.
- Passt eine Ausgabe auch in kleinster Schrift nicht auf den Button, weist die
  Seitenleiste wie bei festem Text darauf hin.
- Aufleuchten und Vibration bestätigen die Berührung. Sie erfolgen auch, wenn das
  Skript noch läuft und deshalb nicht erneut startet.
- Fehlt einer Aktion noch die Angabe von Programm oder Skript, wird nichts ausgeführt
  und die Seitenleiste weist darauf hin.
- Bei gestarteten Programmen wird nur ein fehlgeschlagener Start gemeldet, nicht ihr
  späterer Exit-Code.
- Fehler von „Programm starten“ und „Skript starten“ erscheinen 3 Sekunden auf dem Button.
- Programme und Skripte laufen mit den Rechten des Nutzers und dessen Home-Verzeichnis
  als Arbeitsverzeichnis.

## Technische Hinweise, unverbindlich

- Als Quellen für die Liste installierter Anwendungen wurden `.desktop`-Einträge unter
  Linux und `.app`-Bundles unter macOS genannt.
- Die CPU-Auslastung wurde als typischer Anwendungsfall für Skriptausgaben genannt.
