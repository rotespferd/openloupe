# 003: Tastenkürzel per Touch-Button ausführen

- Status: Entwurf
- Datum: 2026-12-23
- Relevante ADRs: [0001](../adr/0001-python-pyside6-desktop-gui.md),
  [0002](../adr/0002-local-json-offline-configuration.md),
  [0003](../adr/0003-direct-usb-serial-protocol.md),
  [0004](../adr/0004-device-worker-and-state-synchronization.md),
  [0005](../adr/0005-foreground-process-lifecycle.md),
  [0006](../adr/0006-uv-and-nix-distribution.md),
  [0008](../adr/0008-typed-button-actions-config.md)

## Zusammenfassung

Nutzer von OpenLoupe können einer Touchfläche ihres Loupedeck Live S ein
Tastenkürzel zuweisen, das beim Berühren ausgelöst wird, als hätten sie es auf der
Tastatur gedrückt. Es wird entweder einmal kurz gedrückt oder so lange gehalten, wie
der Finger aufliegt. So lassen sich Funktionen anderer Programme vom Gerät aus
bedienen, unter macOS sowie unter Linux mit KDE und GNOME.

## Ausgangslage und Problem

Touch-Buttons können seit [Spec 002](002-button-aktionen.md) Programme und Skripte
starten und Skriptausgaben anzeigen. Funktionen bereits laufender Programme, die an
ein Tastenkürzel gebunden sind, erreichen sie nicht. Ein Beispiel ist das
Diktierprogramm Hex: Es nimmt auf, solange sein Tastenkürzel gedrückt ist. Dafür
genügt kein kurzer Tastendruck, und OpenLoupe wertet bisher nur den Beginn einer
Berührung aus, nicht deren Ende.

## Ziele

- Z1: Funktionen anderer Programme, die an ein Tastenkürzel gebunden sind, vom Gerät
  aus auslösen können.
- Z2: Auch Funktionen nutzen können, für die ein Kürzel gehalten werden muss, etwa Diktieren.
- Z3: Sich darauf verlassen können, dass keine Taste unbeabsichtigt gedrückt bleibt.

## Nicht-Ziele

- Interne OpenLoupe-Funktionen wie Seitenwechsel, auch nicht als Platzhalter. Seiten
  gibt es noch nicht; die Funktionen sollen später zusammen mit ihnen entstehen.
- Unterstützung für Sway, Hyprland und X11-Sitzungen. Dort erscheint nur eine Meldung (A10).
- Umschalten, bei dem ein Antippen das Kürzel drückt und das nächste es loslässt.
- Abfolgen mehrerer Tastenkürzel auf einem Button.

## Anforderungen

### Zuweisung

- **A1 – Neue Aktion:** Jede Touchfläche kann zusätzlich zu den bisherigen Aktionen
  „Tastenkürzel ausführen“ erhalten, mit genau einem Tastenkürzel und einer Auslöseart.
- **A2 – Tastenkürzel:** Ein Tastenkürzel besteht aus einer Taste mit beliebig vielen
  Modifiern oder nur aus einem oder mehreren Modifiern. Linke und rechte Modifier
  lassen sich unterscheiden. F13 bis F24 lassen sich zuweisen, soweit das
  Betriebssystem die Taste kennt.
- **A3 – Aufnehmen:** Das Tastenkürzel lässt sich in der Seitenleiste durch Drücken aufnehmen.
- **A4 – Zusammenstellen:** Alternativ lässt es sich aus Modifiern und einer
  Tastenliste zusammenstellen. So sind auch Kürzel möglich, die das System vor
  OpenLoupe abfängt oder die auf der eigenen Tastatur fehlen.

### Auslösung

- **A5 – Einmal:** Beim Berühren wird das Tastenkürzel genau einmal gedrückt und sofort
  wieder losgelassen, auch wenn der Finger länger aufliegt. Dies ist der Standard.
- **A6 – Halten:** Beim Berühren wird das Tastenkürzel gedrückt und erst beim Abheben des
  Fingers losgelassen. Gleitet der Finger auf eine andere Touchfläche, bleibt es
  gedrückt, und die andere Touchfläche löst nicht aus.
- **A7 – Sicheres Loslassen:** Ein gehaltenes Tastenkürzel wird auch losgelassen, wenn die
  Verbindung zum Gerät abbricht, die Aktion des Buttons geändert oder OpenLoupe
  geschlossen wird.
- **A8 – Rückmeldung:** Aufleuchten und Vibration folgen den Regeln aus Spec 002. Bei
  „Halten“ leuchtet der Button, solange das Kürzel gehalten wird, und das Gerät
  vibriert nur zu Beginn.

### Umgebungen, Berechtigung und Fehler

- **A9 – Unterstützte Umgebungen:** Die Aktion funktioniert unter macOS sowie unter
  Linux in Wayland-Sitzungen von KDE und GNOME. Sie wirkt auf das Programm im
  Vordergrund und auf globale Tastenkürzel, auch wenn OpenLoupe minimiert ist.
- **A10 – Nicht unterstützte Umgebungen:** In anderen Umgebungen nennt die
  Seitenleiste verständlich, dass Tastenkürzel dort nicht unterstützt werden. Alle
  anderen Funktionen von OpenLoupe bleiben nutzbar.
- **A11 – Berechtigung:** Die nötige Freigabe des Betriebssystems wird beim Einrichten
  der Aktion angefragt, nicht erst beim Berühren. Unter KDE und GNOME genügt ein
  Systemdialog ohne Administratorrechte. OpenLoupe fragt nicht erneut, solange das
  System die Freigabe beibehält.
- **A12 – Fehler:** Lässt sich ein Tastenkürzel nicht auslösen, zeigt der Button wie bei
  anderen Aktionen vorübergehend „Fehler“. Die Seitenleiste nennt die Ursache und bei
  fehlender Freigabe auch, wie man sie erteilt.

### Test und Speicherung

- **A13 – Testen:** „Jetzt ausführen“ löst das Tastenkürzel nach einem sichtbaren
  Countdown von 3 Sekunden aus, damit man in das Zielprogramm wechseln kann. Bei
  „Halten“ wird es 1 Sekunde lang gehalten. Das funktioniert auch ohne verbundenes Gerät.
- **A14 – Speicherung:** Tastenkürzel und Auslöseart werden automatisch lokal gespeichert
  und nach einem Neustart wiederhergestellt. Bestehende Belegungen und Gestaltungen
  bleiben unverändert.

## Akzeptanzkriterien

- [ ] **AK1 (A1):** Wird „Tastenkürzel ausführen“ gewählt, zeigt die Seitenleiste nur
  Tastenkürzel und Auslöseart als Einstellungen der Aktion. „Einmal“ ist vorausgewählt.
- [ ] **AK2 (A2):** Strg+Umschalt+K, eine einzelne Taste, die rechte Alt- bzw.
  Option-Taste allein und F13 lassen sich zuweisen und werden als genau diese Tasten
  ausgelöst.
- [ ] **AK3 (A3):** Nach dem Aufnehmen von Strg+Umschalt+K zeigt die Seitenleiste dieses
  Tastenkürzel an.
- [ ] **AK4 (A4):** Meta+L lässt sich zusammenstellen, ohne es zu drücken, und sperrt
  beim Auslösen unter KDE mit Standardeinstellungen den Bildschirm.
- [ ] **AK5 (A5):** Wird ein Button mit „Einmal“ und der Taste „a“ 3 Sekunden berührt,
  erscheint in einem Texteditor genau ein „a“, und zwar vor dem Loslassen.
- [ ] **AK6 (A6):** Mit dem in Hex eingestellten Tastenkürzel und „Halten“ nimmt Hex unter
  macOS auf, solange der Finger aufliegt, und beendet die Aufnahme beim Abheben.
- [ ] **AK7 (A6):** Gleitet der Finger beim Halten auf eine andere belegte Touchfläche,
  bleibt das Kürzel bis zum Abheben gedrückt, und deren Aktion startet nicht.
- [ ] **AK8 (A7):** Wird während des Haltens das USB-Kabel gezogen, die Aktion geändert
  oder OpenLoupe geschlossen, ist danach keine Taste des Kürzels mehr gedrückt.
- [ ] **AK9 (A8):** Bei 3 Sekunden Halten leuchtet der Button durchgehend und das Gerät
  vibriert einmal. Bei abgeschalteter Vibration leuchtet er nur.
- [ ] **AK10 (A9):** Unter macOS, KDE/Wayland und GNOME/Wayland löst ein Button bei
  minimiertem OpenLoupe jeweils ein Kürzel im Programm im Vordergrund und ein globales
  Tastenkürzel aus.
- [ ] **AK11 (A10):** Unter Sway nennt die Seitenleiste die fehlende Unterstützung;
  ein Button mit „Programm starten“ funktioniert dort weiterhin.
- [ ] **AK12 (A11):** Beim ersten Einrichten erscheint die Freigabeanfrage des Systems,
  ohne dass ein Button berührt wurde. Nach der Zustimmung löst das Kürzel ohne weitere
  Anfrage aus. Unter KDE und GNOME wird kein Administratorpasswort verlangt.
- [ ] **AK13 (A11):** Hat das System die Freigabe beibehalten, erscheint nach einem
  Neustart von OpenLoupe keine neue Anfrage.
- [ ] **AK14 (A12):** Wird die Freigabe verweigert, zeigt der Button beim Berühren
  vorübergehend „Fehler“, und die Seitenleiste beschreibt, wie man sie erteilt. Nach
  dem Erteilen funktioniert das Kürzel ohne neue Zuweisung.
- [ ] **AK15 (A13):** Nach „Jetzt ausführen“ läuft ein Countdown von 3 Sekunden. Wechselt
  man währenddessen in einen Texteditor, erscheint dort die zugewiesene Taste. Bei
  „Halten“ bleibt sie 1 Sekunde gedrückt. Beides gelingt ohne Gerät.
- [ ] **AK16 (A14):** Nach einem Neustart sind Tastenkürzel und Auslöseart unverändert.
  Eine vorhandene Konfiguration behält alle Aktionen und Gestaltungen; Öffnen und
  Schließen ohne Änderung lässt sie bytegleich.

## Rahmenbedingungen

- **ADR-0001 und ADR-0006:** Die Funktion gehört zur bestehenden Desktop-Anwendung und
  muss über beide Paketierungswege verfügbar sein. Beide ADRs nennen NixOS mit Sway als
  Zielumgebung. Diese gilt für OpenLoupe weiter; nur diese Aktion ist dort laut Nutzer
  in der ersten Version ausgenommen.
- **ADR-0002 und ADR-0008:** Tastenkürzel werden in der lokalen Konfigurationsdatei
  gespeichert. Ein neuer Aktionstyp kommt ohne neue Schema-Version und ohne Migration
  hinzu. Ältere OpenLoupe-Versionen lehnen Dateien mit dieser Aktion ab, ohne sie zu
  überschreiben.
- **ADR-0003:** Die vorhandene Geräteanbindung bleibt bestehen. „Halten“ erfordert, dass
  sie zusätzlich das Ende einer Berührung meldet; das ist am realen Gerät zu prüfen.
- **ADR-0004:** Beginn und Ende einer Berührung dürfen weder zusammengefasst werden noch
  verloren gehen. Gerätekommunikation darf die Bedienung nicht blockieren.
- **ADR-0005:** Tastenkürzel werden nur ausgelöst, solange OpenLoupe geöffnet oder
  minimiert ist.
- Kein akzeptierter ADR ist abzulösen.

## Annahmen

- Werden mehrere Buttons mit „Halten“ gleichzeitig berührt, gilt jeder für sich. Eine
  gemeinsam verwendete Taste bleibt gedrückt, bis der letzte Button sie loslässt.
- Ist noch kein Tastenkürzel festgelegt, wird nichts ausgelöst, und die Seitenleiste
  weist darauf hin.
- Eine Änderung der Aktion oder das Schließen von OpenLoupe bricht einen laufenden
  Countdown ab.
- Während der Aufnahme löst das gedrückte Kürzel in OpenLoupe selbst nichts aus.
- Tastenkürzel werden beim Übertragen einer Konfiguration zwischen macOS und Linux nicht
  umgerechnet, etwa von Cmd zu Strg.
- Behält das System die Freigabe nicht bei, darf sein Dialog erneut erscheinen, möglichst
  beim Start von OpenLoupe statt beim Berühren.
- Programme, die Tastaturen unter Umgehung des Desktops direkt auslesen, müssen
  ausgelöste Tastenkürzel nicht erkennen.

## Technische Hinweise, unverbindlich

- Für KDE und GNOME wurde der Systemdialog zur Freigabe von Eingaben als Weg gewählt,
  wie ihn das RemoteDesktop-Portal bietet. Auf dem Entwicklungsrechner mit KDE/Wayland
  ist dieses Portal vorhanden und meldet Tastaturunterstützung.
- Eine virtuelle Tastatur mit Administratoreinrichtung wurde verworfen: Die nötigen
  Gruppenrechte erlaubten auch anderen Programmen des Nutzers, Tasten auszulösen.
- Für KDE wurden Fälle gemeldet, in denen die Freigabe
  [einen Neustart nicht überlebt](https://bugs.kde.org/show_bug.cgi?id=480235). Die
  Beständigkeit unter KDE und GNOME ist deshalb früh zu prüfen.
- Hex verwendet laut einer
  [Übersicht](https://arifsolmaz.github.io/repo/2026/02/01/hex) standardmäßig die
  Option-Taste allein. Daher rührt die Anforderung an einzelne Modifier.
