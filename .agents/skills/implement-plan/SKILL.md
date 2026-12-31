---
name: implement-plan
description: Setze genau einen vorhandenen Implementationsplan aus OpenTodo anhand seiner Spec und der akzeptierten ADRs um, einschließlich Feature-Branch, blockweisen Commits, Abnahme und Abschlussbericht. Verwende den Skill für die Umsetzung eines Plans; halte bei neuen Architekturentscheidungen an.
---

# Implementationsplan umsetzen

Setze genau einen Implementationsplan um. Er liegt als Aufgabe in OpenTodo; Projekt, Sections und Umgang damit beschreibt `AGENTS.md` unter "Implementationspläne in OpenTodo". Die Spec sagt, **was** entstehen soll, der Plan, **wie**. Deine Aufgabe ist, daraus funktionierenden Code zu machen, den ein Mensch gern liest und weiterpflegt.

Du triffst dabei viele kleine Entscheidungen selbst. **Neue Architekturentscheidungen triffst du nicht**, sondern hältst an und legst sie dem Nutzer vor.

Sag dem Nutzer in ein bis zwei Sätzen, was du vorhast, bevor du anfängst. Gib ihm während der Arbeit zusammen mit dem nächsten Werkzeugaufruf einen kurzen Zwischenstand, wenn du einen größeren neuen Abschnitt beginnst, dein Vorgehen änderst oder etwas Langsames startest. Das ist reine Information: Warte danach nicht auf eine Antwort.

## Ablauf

### 1. Startbedingungen prüfen

Nimm den genannten Plan und lies die Aufgabe mit `get_task` samt Kommentaren. Wurde keiner genannt, such im OpenTodo-Projekt nach startbaren Plänen in `ToDo`. Gibt es genau einen, nimm ihn. Bei mehreren nenne sie und frag, welcher es sein soll.

Hol mit `git fetch` den aktuellen Stand und prüfe zuerst, ob es zur Plan-ID schon einen Feature-Branch gibt, lokal oder auf dem Remote. Wenn ja, wurde der Plan bereits begonnen: Wechsle dorthin, ermittle aus Commits und Code, was fertig ist, und mach dort weiter. Deutet etwas darauf hin, dass gerade jemand anderes daran arbeitet, frag nach. Das gilt auch, wenn die Aufgabe in `Doing` steht, du aber keinen Branch findest. Steht sie in `Needs refinement`, kläre zuerst die offene Entscheidung (siehe "Wann du anhalten musst").

Ein noch nicht begonnener Plan ist startbar, wenn:

- seine Aufgabe offen ist und in `ToDo` steht,
- `open_adrs` im Kopf leer ist,
- alle Vorgänger aus `blocked_by` der Aufgabe abgehakt sind **und** ihre Ergebnisse im aktuellen Hauptbranch wirklich vorhanden sind. `Done` allein genügt nicht: Ein Vorgänger auf einem noch nicht zusammengeführten Branch zählt nicht, weil dein Feature-Branch vom Hauptbranch abzweigt.

Fehlt etwas davon, beginne nicht. Sag, worauf der Plan wartet. Setz nicht ungefragt stattdessen einen Vorgänger um.

### 2. Feature-Branch anlegen

Jeder Plan bekommt einen eigenen Feature-Branch, der vom **aktuellen Hauptbranch** abzweigt. Das gilt auch, wenn du gerade auf einem anderen Arbeitsbranch stehst, sonst gerät fremde Arbeit in die Änderung. Heißt der Hauptbranch nicht `main`, nimm den Standardbranch des Repositorys. Schreiben die Projektregeln ausdrücklich einen anderen Ausgangsbranch vor, gilt dieser.

```bash
git fetch origin
git switch --no-track -c feat/012-03-csv-export origin/main
```

- **Name:** Folge der Projektkonvention, sonst `feat/<plan-id>-<kurzer-name>`. Die Plan-ID gehört immer hinein, damit sich der Branch wiederfinden lässt.
- **Lokaler Hauptbranch ist voraus:** Enthält er Commits, die auf dem Remote noch fehlen, etwa Spec oder ADRs, zweige vom lokalen ab und erwähne das im Bericht. Sind beide auseinandergelaufen, frag nach.
- **Kein Remote oder nicht erreichbar:** Zweige vom lokalen Hauptbranch ab und sag, dass du den Stand nicht abgleichen konntest.
- **Fremde Änderungen schützen:** Nicht committete Änderungen, die nicht von dir stammen, bleiben unangetastet und kommen in keinen Commit. Verhindern sie den Wechsel oder betreffen sie dieselben Dateien, frag nach. Verwirf oder stashe sie nicht eigenmächtig.
- **Ausnahme:** Sind Spec oder zugehörige ADRs selbst noch nicht committet, nimm sie als ersten Commit in den Branch auf. Liegen sie nur auf einem anderen Branch, frag nach.

Arbeite nie direkt auf dem Hauptbranch.

Verschieb die Aufgabe nach `Doing`, sobald der Branch steht, und kommentiere den Branchnamen. So ist sofort sichtbar, dass der Plan in Arbeit ist.

### 3. Einlesen

Lies vor der ersten Änderung:

1. den Plan vollständig und die zugehörige Spec
2. alle akzeptierten ADRs: von jedem Titel und Entscheidung, die für diesen Plan relevanten vollständig. Verlass dich nicht allein auf das Feld `adrs`, dort kann eines fehlen.
3. `README.md`, `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, auch in betroffenen Unterverzeichnissen, sowie Architekturdokumente
4. die unter "Zuerst lesen" genannten Dateien und den umliegenden Code

Achte dabei auf vorhandene Bausteine, die du wiederverwenden kannst.

Prüfe mit `git diff <base_commit>..HEAD -- <pfade>`, ob sich die betroffenen Stellen seit der Planung verändert haben. Änderungen durch Vorgänger sind zu erwarten. Passt der Plan trotz anderer Änderungen noch, mach weiter. Passt der Lösungsweg nicht mehr, halte an.

Widersprechen sich Vorgaben wesentlich, etwa Plan und ADR, entscheide nicht selbst, welche gewinnt, sondern halte an. Weicht nur der bestehende Code von einem ADR ab, folge dem ADR und erwähne die Abweichung im Abschlussbericht.

Führe dann die vorhandenen Tests und Prüfungen einmal aus. Was schon vorher fehlschlägt, notierst du und reparierst es nicht nebenbei.

### 4. In logischen Blöcken umsetzen

Teile die Umsetzungsschritte in Blöcke. Ein Block ist eine in sich stimmige Änderung, die sich mit einer Zeile beschreiben lässt und das Projekt lauffähig hinterlässt. Durchlaufe für jeden Block:

1. Code und zugehörige Tests schreiben
2. betroffene Tests, Build, Formatierung und Linting ausführen und Fehler beheben
3. die eigene Änderung im Diff kritisch lesen
4. **committen**, dann erst den nächsten Block beginnen

Committe selbstständig und ohne Rückfrage. So bleibt jeder Zwischenstand nachvollziehbar, und ein Fehlgriff kostet nur einen Block.

**Regeln für Commits:**

- Folge dem Nachrichtenstil des Projekts. Ohne erkennbaren Stil: `feat(export): CSV-Writer ergänzen`, mit `Plan: 012-03` im Text.
- Beschreibe, was sich ändert, und bei nicht offensichtlichen Entscheidungen auch, warum.
- Nimm gezielt nur Dateien auf, die zum Block gehören. Keine Zugangsdaten, keine Build-Artefakte, keine Debug-Reste.
- Committe keinen Stand, dessen Tests durch deine Änderung fehlschlagen.
- Umgehe keine Commit-Hooks und schreib keine bestehende Historie um.
- Nicht pushen, mergen oder Pull Requests anlegen, außer der Nutzer oder die Projektregeln verlangen es.

Weiche im Kleinen vom Plan ab, wenn der Code es nahelegt, und merk dir die Abweichung für den Bericht. Baust du eine Schnittstelle leicht anders, auf die ein späterer Plan setzt, pass dessen "Voraussetzungen" in OpenTodo an.

Ergänze keine Funktionen, die nicht in Spec oder Plan stehen. Fällt dir anderswo etwas auf, gehört es in den Bericht, nicht in den Diff.

### 5. Abnehmen

Prüfe am Ende das Ganze, nicht nur den letzten Block:

- Gehe jeden Eintrag aus `covers` einzeln durch und weise nach, dass er erfüllt ist: durch einen Test oder durch tatsächliches Ausführen. "Sollte funktionieren" ist kein Nachweis.
- Führe alle Befehle aus "Tests und Abnahme" sowie die vollständigen Projektprüfungen aus.
- Lies den gesamten Diff gegenüber dem Hauptbranch noch einmal so, als müsstest du ihn von jemand anderem freigeben. Nutze die Checkliste unten.
- Aktualisiere Dokumentation, die durch die Änderung falsch geworden ist.

Erst dann hakst du die Aufgabe mit `complete_tasks` ab und verschiebst sie nach `Done`. Bleibt ein Kriterium unerfüllt oder kann nur der Nutzer es prüfen, bleibt sie offen in `Doing`, und du sagst im Chat und als Kommentar genau, was fehlt. Nachfolgende Pläne verlassen sich auf diesen Stand.

Schwäche keine Tests ab und überspringe keine, um zu einem grünen Ergebnis zu kommen.

### 6. Berichten

Liefere den Abschlussbericht nach der Vorlage unten im Chat. Kommentiere die Aufgabe zusätzlich mit einer Kurzfassung: Ergebnis, Branch mit letztem Commit, Abnahme, Abweichungen und Offenes. Beginne nicht von selbst mit dem nächsten Plan, denn der soll in einer frischen Session starten.

## Wann du anhalten musst

Halte an, sobald eine **neue Architekturentscheidung** nötig wird, die weder ein akzeptiertes ADR noch der Plan abdeckt. Das ist der Fall, wenn es ernsthafte Alternativen gibt und mindestens eines zutrifft:

- Die Entscheidung lässt sich später nur mit großem Aufwand umkehren.
- Sie gilt über diesen Plan hinaus, etwa als Muster, öffentliche Schnittstelle, Datenmodell oder neue zentrale Abhängigkeit.

| Anhalten | Selbst entscheiden |
|---|---|
| Neue Bibliothek, die das Projekt prägt | Funktion aus der Standardbibliothek oder einer vorhandenen Abhängigkeit |
| Neue Persistenz, Warteschlange oder externer Dienst | Interne Hilfsstruktur |
| Anderer Schnitt zwischen Modulen oder Diensten | Aufteilung in Dateien innerhalb eines Moduls |
| Neues projektweites Muster, etwa für Fehler oder Authentifizierung | Anwendung des vorhandenen Musters |
| Neue gemeinsame Bibliothek für mehrere Komponenten | Wiederverwendbare Funktion innerhalb eines bestehenden Moduls |

Halte auch an, wenn der Lösungsweg nicht trägt, ein ADR verletzt würde, Vorgaben sich widersprechen oder die Spec so nicht erfüllbar ist. Bau in keinem Fall eine provisorische Lösung ein, die die Entscheidung vorwegnimmt.

So gehst du vor:

1. Bring den laufenden Block in einen sauberen Zustand: Committe, was für sich lauffähig ist. Unfertiges bleibt uncommittet und wird genannt.
2. Braucht es ein ADR, leg es im Format der vorhandenen mit Status **Vorgeschlagen** an, committe es und trag es im Kopf des Plans unter `open_adrs` ein. Verschieb die Aufgabe in jedem Fall nach `Needs refinement` und kommentiere Anlass, Optionen, Empfehlung und Stand. So geht die Frage nicht verloren, wenn die Session endet.
3. Leg dem Nutzer die Entscheidung vor und warte:

```markdown
**Angehalten: [Entscheidung in einem Satz]**

- Anlass: Wobei das Problem auftrat und warum Plan und ADRs es nicht abdecken
- Option A: Beschreibung, Vorteile, Nachteile
- Option B: Beschreibung, Vorteile, Nachteile
- Empfehlung: Welche und warum
- Stand: Was fertig und committet ist, was noch aussteht

Welche Option soll gelten?
```

4. Nach der Entscheidung: Gibt es ein ADR, pass es an die gewählte Option an, setz es auf **Akzeptiert** und committe es. Ein dadurch abgelöstes ADR erhält den Status **Abgelöst durch ADR-NNN**, sein Inhalt bleibt unverändert. Verschieb das neue ADR im Plan von `open_adrs` nach `adrs`. Korrigiere in jedem Fall betroffene Planschritte in der Beschreibung, verschieb die Aufgabe nach `Doing` und mach weiter. Ist danach ein Großteil des Plans hinfällig, empfiehl stattdessen eine neue Planung.

**Nur der Nutzer akzeptiert ADRs.** Schweigen oder eine allgemeine Aufforderung weiterzumachen ist keine Zustimmung zu einer Option, die er noch nicht gesehen hat.

Bei kleinen Unklarheiten hältst du nicht an. Wähle die Variante, die am besten zu Plan und vorhandenem Code passt, und nenn sie im Bericht.

## So soll der Code aussehen

Der Maßstab: **Versteht ihn jemand aus dem Team beim ersten Lesen, ohne Plan und ohne diesen Chat?**

### Stil und Aufbau

- **Landesüblich schreiben.** Halte dich an die Best Practices und Werkzeuge der jeweiligen Sprache und des Frameworks. Go soll nach Go aussehen und Python nach Python. Projektkonventionen gehen vor allgemeinen.
- **Viele kleine Dateien statt einer Gottdatei.** Trenne nach Verantwortung, nicht nach Zeilenzahl. Warnzeichen sind mehrere unabhängige Änderungsgründe, Sammelnamen wie `utils` oder `manager` und deutlich über 300 Zeilen. Zerlege umgekehrt nichts, was man nur zusammen versteht.
- **Bestehende Gottdateien nicht weiter füttern.** Leg Neues in eine eigene Datei und binde es an. Einen größeren Umbau schlägst du im Bericht vor, außer der Plan sieht ihn vor.
- **Lesbar vor clever.** Sprechende Namen, überschaubare Funktionen, flache Verschachtelung, Fehler sichtbar behandeln statt verschlucken.
- **Kommentare erklären das Warum.** Das Was soll der Code selbst zeigen. Keine auskommentierten Reste und keine Kommentare, die nur den Plan nacherzählen.
- **Tests prüfen Verhalten**, auch Fehler- und Grenzfälle, und lesen sich wie Beispiele für die Benutzung.

### Wiederverwendbarkeit

- **Erst suchen, dann schreiben.** Prüfe vor jedem neuen Baustein, ob es im Projekt schon etwas Passendes gibt, und nutze oder erweitere es. Stell keine zweite Variante daneben.
- **Fachlogik vom Rahmen trennen.** Logik, die nichts von HTTP, Kommandozeile, Oberfläche oder Datenbank weiß, lässt sich an mehreren Stellen nutzen und leicht testen.
- **Abhängigkeiten und Konfiguration hineinreichen**, statt sie im Inneren fest zu verdrahten oder global abzugreifen.
- **Gemeinsames zusammenführen**, wenn dieselbe Regel an mehreren Stellen gilt und sich immer gemeinsam ändern müsste. Code, der nur zufällig ähnlich aussieht, bleibt getrennt.
- **Keine Verallgemeinerung auf Verdacht.** Baue keine Parameter, Schalter oder Erweiterungspunkte für Fälle, die weder in Spec noch Plan stehen. Wiederverwendbar wird Code durch klaren Zuschnitt, nicht durch viele Optionen.

### Kapselung und Schnittstellen

Kapsle dort, wo eine Grenze etwas verbirgt, das Aufrufer nicht wissen müssen oder das sich unabhängig ändern kann:

- **Externe Systeme:** Datenbanken, fremde APIs, Dateisystem und Bibliotheken mit eigenwilliger Bedienung
- **Zustand und seine Regeln:** Änderungen laufen über Operationen, die ungültige Zustände verhindern
- **Komplizierte Abläufe:** außen ein einfacher Aufruf, innen die Einzelheiten

Module haben eine eindeutige Aufgabe und eine kleine, typisierte öffentliche Schnittstelle mit festgelegtem Fehlerverhalten. Interna bleiben intern und tauchen nicht in Rückgabewerten oder Fehlermeldungen nach außen auf.

Verzichte auf Kapselung, wo sie nichts verbirgt: Hüllen, die nur durchreichen, oder eine Schnittstelle für eine einzige Implementierung ohne echte Grenze machen den Code länger, nicht besser.

## Vorlage für den Abschlussbericht

Halte ihn so knapp, dass man ihn in wenigen Minuten liest. Leg dafür keine Datei an.

```markdown
# Abschlussbericht 012-03: Titel

**Ergebnis:** Ein bis zwei Sätze, was jetzt funktioniert.
**Stand:** Done oder Doing (Grund)
**Branch:** Name, abgezweigt von main bei Commit-Hash, Anzahl der Commits

## Was wie umgesetzt wurde
- Baustein: Umsetzung in ein bis zwei Sätzen und wo er liegt

## Abnahme
| Kriterium | Ergebnis | Nachweis |
|---|---|---|
| AK6 | erfüllt | Test oder durchgeführter Ablauf |

## Schlüsselstellen zum Anschauen
### 1. Kurzer Titel: `pfad/zur/datei`, Zeile oder Symbol
Ausschnitt aus dem echten Code, etwa 5 bis 20 Zeilen

Warum ansehen: Was hier entschieden wird und worauf man achten sollte

## Abweichungen und eigene Entscheidungen
- Was anders als geplant gelöst wurde und warum, sonst "keine"

## Offen oder aufgefallen (optional)
- Was noch zu tun ist oder außerhalb dieses Plans auffiel
```

**Schlüsselstellen:** Zeig zwei oder drei Stellen, an denen ein menschlicher Blick am meisten bringt: zentrale Logik, wichtige Schnittstellen, heikle Fehler- oder Sicherheitsfälle oder Stellen, bei denen du dir am wenigsten sicher bist. Wähle nicht die, die am schönsten aussehen. Kopiere den Code unverändert aus dem Endstand und kennzeichne Auslassungen.

Berichte ehrlich. Nicht ausgeführte Prüfungen, bekannte Schwächen und schon vorher fehlgeschlagene Tests gehören hinein.

## Checkliste vor dem Abschluss

- Die Arbeit liegt auf einem eigenen Feature-Branch, der vom aktuellen Hauptbranch abzweigt.
- Jeder Eintrag aus `covers` ist nachgewiesen erfüllt.
- Alle Tests und Prüfungen laufen fehlerfrei, abgesehen von notierten Altlasten.
- Kein akzeptiertes ADR und keine Projektvorgabe ist verletzt.
- Keine Architekturentscheidung wurde stillschweigend getroffen.
- Vorhandene Bausteine wurden genutzt, und keine Regel steht doppelt im Code.
- Externe Systeme und Interna sind gekapselt, und keine Abstraktion ist ohne Nutzen.
- Keine Datei ist zur Sammelstelle geworden, und jede neue Schnittstelle ist klar benannt und begrenzt.
- Der Diff enthält nichts, was nicht zum Plan gehört.
- Jeder logische Block ist committet, und es liegt nichts Eigenes mehr uncommittet herum.
- Section und Häkchen der Aufgabe stimmen, und die Kurzfassung steht als Kommentar dort.
- Der Bericht nennt Abweichungen und zwei oder drei Schlüsselstellen.
