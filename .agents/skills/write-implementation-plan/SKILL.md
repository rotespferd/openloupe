---
name: write-implementation-plan
description: Leite aus einer Spec konkrete, eigenständig umsetzbare Implementationspläne ab, lege sie als Aufgaben in OpenTodo an und erstelle bei Bedarf ADR-Vorschläge. Verwende den Skill für die technische Planung einer vorhandenen Spec, ohne Produktivcode zu schreiben oder die Spec fachlich zu ändern.
---

# Implementationsplan schreiben

Leite aus einer Spec ab, **wie** sie in diesem Projekt umgesetzt wird. Das **Was** steht in der Spec und wird hier weder geändert noch wiederholt.

Das Ergebnis sind ein oder mehrere Implementationspläne als Aufgaben in OpenTodo und bei Bedarf ADR-Vorschläge im Repository. Projekt, Sections und Umgang mit OpenTodo beschreibt `AGENTS.md` unter "Implementationspläne in OpenTodo". Prüfe zu Beginn, ob OpenTodo erreichbar ist.

Ein Plan ist ein Ticket: Ein Agent setzt ihn später in einer frischen Session um. Er kennt dann nur Plan, Spec, ADRs und Code, nicht diesen Chat. Was er wissen muss und dort nicht findet, fehlt ihm.

Schreibe in diesem Schritt keinen Produktivcode. Wie die Umsetzung abläuft und wer dabei den Status pflegt, regelt nicht dieser Skill, sondern der Umsetzungsschritt. Nimm solche allgemeinen Arbeitsregeln nicht in die Pläne auf.

Halte Werkzeugausgaben klein: Suche mit engen Begriffen und lass dir nur die Zeilen oder den Abschnitt ausgeben, die du brauchst. Weite die Suche erst aus, wenn der erste Blick nicht reicht. Was dieser Skill ausdrücklich vollständig lesen lässt, liest du vollständig. Deine Recherche sieht später niemand: Was du herausfindest und für die Umsetzung zählt, muss im Plan stehen.

Gehört ein Zitat oder Codeblock zu einem Listenpunkt, rücke ihn unter diesem Punkt ein, damit die Liste zusammenhängend bleibt.

## Ablauf

### 1. Spec lesen

Nimm die genannte Spec. Wurde keine genannt, nimm die eindeutig gemeinte, etwa die gerade geschriebene. Kommen mehrere in Frage, frag nach. Gibt es keine, plane nicht ins Blaue, sondern sag, dass zuerst eine Spec nötig ist.

Lies sie vollständig, auch Nicht-Ziele, Annahmen und Rahmenbedingungen. Technische Hinweise sind Vorschläge: Prüfe sie am Code und begründe kurz, wenn du abweichst.

Ist die Spec fachlich widersprüchlich oder lässt sie wesentliches Verhalten offen, schreib keinen Plan. Nenne die Stelle, warum sie die Planung blockiert und welche Entscheidung fehlt. Ändere die Spec nicht selbst, denn eine fachliche Entscheidung soll nicht unbemerkt in einem Plan fallen.

### 2. Projekt untersuchen

Ein Plan ist nur so gut wie sein Bezug zum echten Code. Lies, statt zu vermuten:

- **Vorgaben:** `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, Architekturdokumente
- **ADRs:** übliche Orte sind `docs/adr/`, `docs/adrs/`, `docs/decisions/`, `doc/adr/` und `adr/`. Akzeptierte sind verbindlich, vorgeschlagene noch nicht. Bei abgelösten gilt der Nachfolger.
- **Code:** betroffene Module, Schnittstellen und Datenmodelle sowie vergleichbare Funktionen, deren Muster sich übernehmen lässt
- **Tests und Werkzeuge:** vorhandene Testarten und die tatsächlichen Befehle für Build, Tests und Linting
- **Bestehende Pläne:** Aufgaben im OpenTodo-Projekt, auch erledigte, wegen Nummerierung und Überschneidungen mit laufender Arbeit. Ältere Pläne liegen unter `docs/plans/`.

Halte zu Beginn den Code-Stand für `base_commit` fest (siehe "Kopf eines Plans").

Bevorzuge vorhandene Muster und Abhängigkeiten. Widersprechen sich Code und ADR, benenne das, statt stillschweigend dem Code zu folgen.

Ist das Projekt noch leer, plane auf Basis von Spec und ADRs. Die grundlegenden Technikentscheidungen sind dann meist ADR-Kandidaten.

### 3. Lösungsweg festlegen

Entscheide dich für einen Weg, der die Spec erfüllt und zum Projekt passt. Wähle die einfachste tragfähige Lösung und plane nichts auf Vorrat.

Technische Entscheidungen triffst du selbst, wenn Code, ADRs oder gängige Praxis sie hergeben. Frag den Nutzer nur, wenn eine Antwort fehlt, die sich dort nicht finden lässt und den Plan wesentlich verändert, zum Beispiel zu Zugängen, Betrieb oder Fremdsystemen. Null Fragen sind der Idealfall, fünf die Obergrenze. Grundlegende Architekturentscheidungen klärst du nicht als Frage, sondern als ADR-Vorschlag mit Empfehlung.

### 4. ADR-Bedarf bewerten

Prüfe jede wesentliche technische Entscheidung und halte das Ergebnis immer fest, auch wenn kein ADR nötig ist.

**Ein neues ADR ist nötig**, wenn es ernsthafte Alternativen gab und mindestens eines zutrifft:

- Die Entscheidung lässt sich später nur mit großem Aufwand umkehren.
- Sie gilt über dieses Vorhaben hinaus, etwa als Muster, Schnittstelle oder neue zentrale Abhängigkeit.

Alles andere gehört mit kurzer Begründung in den Plan. Formatierung und Namensregeln gehören in Werkzeuge und Projektrichtlinien.

**Ein bestehendes ADR ist abzulösen**, wenn die Spec das verlangt oder es einer sinnvollen Umsetzung nachweislich im Weg steht. Prüfe im zweiten Fall zuerst, ob es eine vertretbare Lösung innerhalb des ADR gibt. Unbequem ist kein Ablösegrund.

So gehst du vor:

1. Leg das neue ADR mit Status **Vorgeschlagen** an, im Format der vorhandenen und mit der nächsten freien Nummer. Ohne Vorbild: `docs/adr/NNN-titel.md` mit Status, Datum, Kontext, Entscheidung, Alternativen und Konsequenzen, auch den negativen.
2. Löst es ein altes ab, nenn das im neuen ADR. Übernimm Teile, die weiter gelten sollen, denn das alte wird als Ganzes ungültig. Das alte bleibt vorerst unverändert.
3. Leg dem Nutzer die Vorschläge zur Entscheidung vor. **Nur er akzeptiert ADRs**, sonst könnte ein Agent jede Vorgabe aushebeln, die ihn stört.
4. Stimmt er zu, setz das neue auf **Akzeptiert** und das alte auf **Abgelöst durch ADR-NNN**. Am alten ändern sich nur Status und Verweis, der Inhalt bleibt als Historie stehen. Nimm das ADR danach bei den betroffenen Plänen aus `open_adrs` und trag es unter `adrs` ein. Ist `open_adrs` dann leer, verschieb die Aufgabe nach `ToDo`.
5. Lehnt er ab, setz den Vorschlag auf **Abgelehnt** und überarbeite die betroffenen Pläne.

Solange ein ADR nicht akzeptiert ist, stehen alle Pläne, die darauf aufbauen, in `Needs refinement`.

### 5. Zuschnitt festlegen

Entscheide, ob ein Plan reicht. Ein Plan soll in einer einzigen Agent-Session umsetzbar sein, einschließlich Einlesen, Tests und Fehlersuche. Läuft der Kontext voll, gehen frühe Vorgaben verloren und die Qualität sinkt.

Für eine Aufteilung spricht:

- Das Ergebnis lässt sich nicht in einem Satz beschreiben.
- Es gibt mehr als etwa sieben Umsetzungsschritte oder mehr als etwa zehn wesentlich geänderte Dateien.
- Der Agent müsste mehrere voneinander unabhängige Bereiche im Detail verstehen.
- Teile lassen sich getrennt testen und ausliefern.
- Die Beschreibung wird länger als etwa 15.000 Zeichen. OpenTodo nimmt höchstens 20.000 an.

Die Zahlen sind Richtwerte. Zehn gleichförmige Änderungen passen in einen Plan, drei knifflige vielleicht nicht. Teile nicht künstlich: Ein kleines Vorhaben bekommt genau einen Plan.

Beim Aufteilen gilt:

- **Nach Verhalten schneiden, nicht nach Schichten.** "Nutzer kann Einträge exportieren" ist für sich prüfbar, "alle Datenbankänderungen" meist nicht.
- **Jeder Plan hinterlässt ein lauffähiges System** mit grünen Tests.
- **Kein Plan setzt Wissen voraus**, das nur in einer anderen Session entstanden ist.
- **Überschneidungen benennen.** Pläne, die dieselben Dateien ändern, sind nicht parallel umsetzbar, auch wenn keiner vom anderen abhängt. Nenne die jeweils anderen Pläne unter "Überschneidungen".

Lässt sich die Spec nur in sehr viele Pläne zerlegen, ist sie vermutlich zu groß. Weise darauf hin und schlag eine Teilung der Spec vor.

### 6. Abhängigkeiten festlegen

Prüfe bei mehreren Plänen für jeden: **Welche anderen Pläne müssen vollständig umgesetzt sein, bevor dieser beginnen kann?** Trag ihre Aufgaben im OpenTodo-Feld `blocked_by` ein. So zeigt OpenTodo ohne Lesen des ganzen Plans, was zuerst kommt.

- **Nur echte Abhängigkeiten.** Ein Plan hängt von einem anderen ab, wenn er dessen Ergebnis im Code braucht. Eine bloß angenehme Reihenfolge oder gemeinsam geänderte Dateien gehören unter "Überschneidungen".
- **Nur direkte Vorgänger.** Braucht 03 den Plan 02 und dieser 01, steht bei 03 nur 02, außer 03 nutzt auch Ergebnisse von 01 unmittelbar.
- **Vorgänger aus `docs/plans/`** haben keine Aufgabe und sind umgesetzt. Nenne sie nur unter "Voraussetzungen".
- **Keine Kreise.** Brauchen sich zwei Pläne gegenseitig, schneide sie neu oder leg sie zusammen.
- **Möglichst wenige.** Hängt fast alles in einer Kette, prüfe den Zuschnitt noch einmal.
- **Übergabe beschreiben.** Halte im abhängigen Plan unter "Voraussetzungen" fest, was der Vorgänger liefert. Beide Pläne beschreiben dieselbe Schnittstelle.

Nummeriere so, dass Vorgänger kleinere Nummern haben. Die Nummer allein begründet aber keine Abhängigkeit, maßgeblich ist `blocked_by`.

### 7. Pläne schreiben und anlegen

Die ID eines Plans besteht aus der Nummer der Spec und einer laufenden Nummer, etwa `012-01`.

Schreib alle Pläne fertig und geh die Checkliste durch, bevor du die erste Aufgabe anlegst. Dann:

1. Such die vorgesehenen IDs mit `search_tasks` einschließlich erledigter Aufgaben. Gibt es einen Plan schon, aktualisiere ihn, statt einen zweiten anzulegen. Steht er in `Doing` oder `Done`, frag vorher nach.
2. Leg die Aufgaben mit `create_tasks` im Projekt an, Vorgänger zuerst, damit ihre Aufgaben-IDs für `blocked_by` bekannt sind. Gib je Aufruf eine `client_request_id` mit, damit eine Wiederholung nach einem Abbruch nichts doppelt anlegt.
   - **Titel:** `<Plan-ID>: <Titel>`
   - **Beschreibung:** Kopf und Inhalt nach den Vorlagen unten
   - **Section:** `Needs refinement`, wenn `open_adrs` nicht leer ist, sonst `ToDo`. Offene Vorgänger ändern daran nichts, das Warten ergibt sich aus `blocked_by`.
3. Lies die Aufgaben mit `get_task` zurück und prüfe Section, Vorgänger und ob die Beschreibung vollständig ist.

Leg keine Unteraufgaben für die Umsetzungsschritte an, sie stehen in der Beschreibung. Vergib Termine, Prioritäten und Zuständige nur, wenn der Nutzer das möchte.

Spec und ADRs müssen im Repository liegen, denn der Plan verweist darauf. Sind sie noch nicht committet, sag das bei der Übergabe.

Schreib in der Sprache der Spec. Die Schlüssel im Kopf bleiben unverändert.

**Der richtige Detailgrad:** Leg alles fest, was verschiedene Agenten unterschiedlich entscheiden würden und was dann nicht zusammenpasst: Schnittstellen, Datenstrukturen, Fehlerverhalten, betroffene Stellen. Überlass dem umsetzenden Agent, was er beim Lesen des Codes besser sieht. Kurze Signaturen, Schemata oder Beispiele sind willkommen, ausformulierter Code nicht.

Verweise auf Dateien und Symbole statt auf Zeilennummern, denn die veralten schnell. Schreib nie "wie besprochen" oder "siehe oben im Chat".

### 8. Prüfen und übergeben

Lies jeden Plan so, als würdest du nur ihn, die Spec, die ADRs und den Code kennen. Könntest du sofort anfangen, sobald die Vorgänger umgesetzt sind? Geh dann die Checkliste durch.

Melde knapp:

- welche Aufgaben angelegt oder geändert wurden, wovon sie abhängen und womit man beginnen kann
- warum aufgeteilt wurde oder nicht
- das Ergebnis der ADR-Prüfung
- wesentliche Risiken

Warten ADR-Vorschläge auf eine Entscheidung, ende mit genau dieser Frage. Beginne nicht mit der Umsetzung.

## Kopf eines Plans

Jede Beschreibung beginnt mit diesen Metadaten als YAML-Codeblock. Übernimm die Kommentare mit, denn wer den Plan umsetzt, kennt diesen Skill nicht.

```yaml
id: 012-03
spec: docs/specs/012-berichte.md
covers: [A4, AK6, AK7]   # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-0003]         # bei der Umsetzung zu beachten
open_adrs: []            # noch nicht akzeptiert; verhindern den Start
base_commit: a1b2c3d     # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-01-31
```

Status und Vorgänger stehen nicht im Kopf, sondern nur in Section und `blocked_by` der Aufgabe, damit nichts auseinanderläuft. Pfade gelten ab der Wurzel des Repositorys.

Dieser Skill setzt nur die Sections `Needs refinement` und `ToDo`. `Doing` und `Done` vergibt später der Umsetzungsschritt.

### `covers`

Die IDs der Anforderungen (A) und Akzeptanzkriterien (AK) aus der Spec, die nach diesem Plan erfüllt sind. Daran zeigt sich beim Planen, ob etwas vergessen wurde, und beim Umsetzen, woran das Ergebnis gemessen wird. Wird ein Kriterium erst durch mehrere Pläne zusammen erfüllt, steht es bei dem, der es abschließt.

### `base_commit`

Der Commit, dessen Code bei der Planung gelesen wurde. Alle Aussagen des Plans über den vorhandenen Code beziehen sich auf diesen Stand.

- **Ermitteln:** `git rev-parse --short HEAD` zu Beginn der Planung, bevor ADRs committet werden. Alle Pläne einer Planung haben denselben Wert.
- **Zweck:** Wird ein Plan erst später umgesetzt, zeigt `git diff <base_commit>..HEAD -- <pfade>`, ob sich die betroffenen Stellen seitdem verändert haben und der Plan noch passt. Änderungen durch Vorgänger sind dabei zu erwarten.
- **Nicht gemeint:** Der Commit ist kein Startpunkt für einen Branch und wird nicht ausgecheckt. Umgesetzt wird auf dem aktuellen Stand.
- **Aktualisieren:** Nur wenn der Plan am neueren Code überprüft und bei Bedarf angepasst wurde.
- **Sonderfälle:** Beruht die Planung auf nicht committeten Änderungen, erwähne das unter "Ausgangslage im Code". Ohne Git-Repository oder ohne Commits entfällt das Feld.

## Vorlage für den Inhalt

Der Titel steht im Titel der Aufgabe und wird nicht wiederholt. Lass optionale Abschnitte weg, wenn sie nichts beitragen.

```markdown
## Ergebnis
Ein Satz: Was funktioniert nach diesem Plan, das vorher nicht ging?

## Voraussetzungen (nur bei Abhängigkeiten)
- 012-01 liefert: konkretes Ergebnis im Code, etwa Schnittstelle oder Datenstruktur, und woran man erkennt, dass es da ist

## Zuerst lesen
- Spec und die oben genannten ADRs
- `pfad/zur/datei`: warum sie wichtig ist

## Ausgangslage im Code
Wie der betroffene Teil heute aufgebaut ist und welches Muster als Vorbild dient.

## Lösungsweg
Der Ansatz in wenigen Absätzen, mit Begründung der wesentlichen Entscheidungen.

## Schnittstellen und Daten (optional)
Signaturen, Endpunkte, Schemata, Migrationen, Fehlerfälle.

## Umsetzungsschritte
1. Schritt mit Ergebnis und betroffenen Dateien. Neue Dateien als "neu" kennzeichnen.

## Tests und Abnahme
- AK6: Wie es geprüft wird (Testart und Ort oder manueller Ablauf)
- Befehle: `...`

## Nicht Teil dieses Plans
- Was ein anderer Plan übernimmt oder bewusst unverändert bleibt

## Überschneidungen (optional)
- 012-04 ändert dieselben Dateien: welche, und dass beide nacheinander laufen sollten

## ADR-Prüfung
- Neu, abzulösen oder "kein Bedarf", jeweils mit kurzer Begründung

## Risiken (optional)
- Risiko dieses Vorhabens und woran man merkt, dass der Lösungsweg nicht trägt
```

## Checkliste

- Jede Anforderung und jedes Akzeptanzkriterium der Spec steht bei mindestens einem Plan unter `covers`.
- Kein Plan fügt Funktionen hinzu, die nicht in der Spec stehen.
- Jeder Plan ist ohne Chatverlauf verständlich und in einer Session umsetzbar.
- Die Abhängigkeiten jedes Plans sind geprüft, und es gibt keine Kreise.
- `base_commit` ist der Stand, der bei der Planung wirklich gelesen wurde.
- Was ein Plan von seinen Vorgängern braucht, steht unter "Voraussetzungen" und wird von ihnen wirklich geliefert.
- Jede Beschreibung bleibt unter 20.000 Zeichen.
- Alle genannten Dateien, Symbole und Befehle existieren, sind als neu gekennzeichnet oder werden von einem Vorgänger geliefert.
- Die ADR-Prüfung ist dokumentiert, und in der Spec genannte Ablösungen sind bearbeitet.
- Kein ADR wurde ohne Zustimmung des Nutzers akzeptiert oder abgelöst.
- Pläne, die auf unentschiedenen ADRs beruhen, nennen diese unter `open_adrs` und kommen nach `Needs refinement`.
- Kein Plan enthält offene Fragen oder Platzhalter wie "TBD".
- Nach dem Anlegen: Jeder Plan steht genau einmal in OpenTodo, mit richtiger Section, richtigen Vorgängern und vollständiger Beschreibung.

Der Skill dient dazu aus einem Spec einen konkreten Umsetzungsplan zu erstellen.
