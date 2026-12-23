---
name: write-implementation-plan
description: Leite aus einer Spec konkrete, eigenständig umsetzbare Implementationspläne für das Projekt ab und erstelle bei Bedarf ADR-Vorschläge. Verwende den Skill für die technische Planung einer vorhandenen Spec, ohne Produktivcode zu schreiben oder die Spec fachlich zu ändern.
---

# Implementationsplan schreiben

Leite aus einer Spec ab, **wie** sie in diesem Projekt umgesetzt wird. Das **Was** steht in der Spec und wird hier weder geändert noch wiederholt.

Das Ergebnis sind ein oder mehrere Implementationspläne und bei Bedarf ADR-Vorschläge. Ein Plan ist vergleichbar mit einem Ticket: Ein Agent setzt ihn später in einer frischen Session um. Er kennt dann nur Plan, Spec, ADRs und Code, nicht diesen Chat. Was er wissen muss und dort nicht findet, fehlt ihm.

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
- **Bestehende Pläne:** Ablageort, Format, Nummerierung und Überschneidungen mit laufender Arbeit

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
4. Stimmt er zu, setz das neue auf **Akzeptiert** und das alte auf **Abgelöst durch ADR-NNN**. Am alten ändern sich nur Status und Verweis, der Inhalt bleibt als Historie stehen. Nimm das ADR danach bei den betroffenen Plänen aus `blocked_by` und trag es unter `adrs` ein. Ist `blocked_by` dann leer, setz den Plan auf `bereit`.
5. Lehnt er ab, setz den Vorschlag auf **Abgelehnt** und überarbeite die betroffenen Pläne.

Solange ein ADR nicht akzeptiert ist, haben alle Pläne, die darauf aufbauen, den Status `blockiert`.

### 5. Zuschnitt festlegen

Entscheide, ob ein Plan reicht. Ein Plan soll in einer einzigen Agent-Session umsetzbar sein, einschließlich Einlesen, Tests und Fehlersuche. Läuft der Kontext voll, gehen frühe Vorgaben verloren und die Qualität sinkt.

Für eine Aufteilung spricht:

- Das Ergebnis lässt sich nicht in einem Satz beschreiben.
- Es gibt mehr als etwa sieben Umsetzungsschritte oder mehr als etwa zehn wesentlich geänderte Dateien.
- Der Agent müsste mehrere voneinander unabhängige Bereiche im Detail verstehen.
- Teile lassen sich getrennt testen und ausliefern.

Die Zahlen sind Richtwerte. Zehn gleichförmige Änderungen passen in einen Plan, drei knifflige vielleicht nicht. Teile nicht künstlich: Ein kleines Vorhaben bekommt genau einen Plan.

Beim Aufteilen gilt:

- **Nach Verhalten schneiden, nicht nach Schichten.** "Nutzer kann Einträge exportieren" ist für sich prüfbar, "alle Datenbankänderungen" meist nicht.
- **Jeder Plan hinterlässt ein lauffähiges System** mit grünen Tests.
- **Kein Plan setzt Wissen voraus**, das nur in einer anderen Session entstanden ist.
- **Überschneidungen benennen.** Pläne, die dieselben Dateien ändern, sind nicht parallel umsetzbar, auch wenn keiner vom anderen abhängt.

Lässt sich die Spec nur in sehr viele Pläne zerlegen, ist sie vermutlich zu groß. Weise darauf hin und schlag eine Teilung der Spec vor.

### 6. Abhängigkeiten festlegen

Prüfe bei mehreren Plänen für jeden: **Welche anderen Pläne müssen vollständig umgesetzt sein, bevor dieser beginnen kann?** Trag ihre IDs im Kopf des Plans unter `depends_on` ein. So ist ohne Lesen des ganzen Plans erkennbar, was zuerst kommt.

- **Nur echte Abhängigkeiten.** Ein Plan hängt von einem anderen ab, wenn er dessen Ergebnis im Code braucht. Eine bloß angenehme Reihenfolge oder gemeinsam geänderte Dateien gehören in die Übersicht.
- **Nur direkte Vorgänger.** Braucht 03 den Plan 02 und dieser 01, steht bei 03 nur 02, außer 03 nutzt auch Ergebnisse von 01 unmittelbar.
- **Immer angeben.** Ohne Abhängigkeit steht dort `[]`. So ist klar, dass sie geprüft und nicht vergessen wurde.
- **Keine Kreise.** Brauchen sich zwei Pläne gegenseitig, schneide sie neu oder leg sie zusammen.
- **Möglichst wenige.** Hängt fast alles in einer Kette, prüfe den Zuschnitt noch einmal.
- **Übergabe beschreiben.** Halte im abhängigen Plan unter "Voraussetzungen" fest, was der Vorgänger liefert. Beide Pläne beschreiben dieselbe Schnittstelle.

Nummeriere so, dass Vorgänger kleinere Nummern haben. Die Nummer allein begründet aber keine Abhängigkeit, maßgeblich ist `depends_on`.

### 7. Pläne schreiben

Folge der Konvention des Projekts. Gibt es keine, verwende `docs/plans/NNN-name-der-spec/01-kurzer-name.md`, wobei `NNN` die Nummer der Spec ist. Die ID eines Plans setzt sich aus beiden Nummern zusammen, etwa `012-01`. Bei mehreren Plänen kommt eine `README.md` als Übersicht dazu. Überschreibe keine Pläne, an denen schon gearbeitet wird, ohne nachzufragen. Ohne Dateizugriff gib die Pläne als Markdown aus.

Schreib in der Sprache der Spec. Die Schlüssel und Statuswerte im Kopf bleiben unverändert, damit Werkzeuge sie auswerten können.

**Der richtige Detailgrad:** Leg alles fest, was verschiedene Agenten unterschiedlich entscheiden würden und was dann nicht zusammenpasst: Schnittstellen, Datenstrukturen, Fehlerverhalten, betroffene Stellen. Überlass dem umsetzenden Agent, was er beim Lesen des Codes besser sieht. Kurze Signaturen, Schemata oder Beispiele sind willkommen, ausformulierter Code nicht.

Verweise auf Dateien und Symbole statt auf Zeilennummern, denn die veralten schnell. Schreib nie "wie besprochen" oder "siehe oben im Chat".

### 8. Prüfen und übergeben

Lies jeden Plan so, als würdest du nur ihn, die Spec, die ADRs und den Code kennen. Könntest du sofort anfangen, sobald die Vorgänger umgesetzt sind? Geh dann die Checkliste durch.

Melde knapp:

- welche Pläne es gibt, wovon sie abhängen und womit man beginnen kann
- warum aufgeteilt wurde oder nicht
- das Ergebnis der ADR-Prüfung
- wesentliche Risiken

Warten ADR-Vorschläge auf eine Entscheidung, ende mit genau dieser Frage. Beginne nicht mit der Umsetzung.

## Kopf eines Plans

Jeder Plan beginnt mit diesen Metadaten. Übernimm die Kommentare mit, denn wer den Plan umsetzt, kennt diesen Skill nicht.

```yaml
---
id: 012-03
title: Export als CSV
status: bereit
depends_on: [012-01, 012-02]  # Pläne, die vorher umgesetzt sein müssen
blocked_by: []                # ADRs, die noch nicht akzeptiert sind
spec: ../../specs/012-berichte.md
covers: [A4, AK6, AK7]        # Anforderungen und Akzeptanzkriterien der Spec, die dieser Plan erfüllt
adrs: [ADR-003]               # bei der Umsetzung zu beachten
base_commit: a1b2c3d          # Code-Stand bei der Planung, nur zum Vergleich; nicht auschecken
created: 2026-01-31
---
```

### `status`

Dieser Skill setzt nur zwei Werte:

- `bereit`: Der Plan ist vollständig, alle nötigen Entscheidungen sind gefallen.
- `blockiert`: Mindestens ein ADR aus `blocked_by` ist noch nicht akzeptiert.

Die Werte `in-arbeit` und `umgesetzt` vergibt später der Umsetzungsschritt. Offene Vorgänger machen einen Plan nicht `blockiert`, denn das Warten ergibt sich schon aus `depends_on`: Ein Plan kann beginnen, wenn er `bereit` ist und alle Pläne aus `depends_on` `umgesetzt` sind.

### `covers`

Die IDs der Anforderungen (A) und Akzeptanzkriterien (AK) aus der Spec, die nach diesem Plan erfüllt sind. Daran zeigt sich beim Planen, ob etwas vergessen wurde, und beim Umsetzen, woran das Ergebnis gemessen wird. Wird ein Kriterium erst durch mehrere Pläne zusammen erfüllt, steht es bei dem, der es abschließt.

### `base_commit`

Der Commit, dessen Code bei der Planung gelesen wurde. Alle Aussagen des Plans über den vorhandenen Code beziehen sich auf diesen Stand.

- **Ermitteln:** `git rev-parse --short HEAD` zu Beginn der Planung, bevor Pläne oder ADRs committet werden. Alle Pläne einer Planung haben denselben Wert.
- **Zweck:** Wird ein Plan erst später umgesetzt, zeigt `git diff <base_commit>..HEAD -- <pfade>`, ob sich die betroffenen Stellen seitdem verändert haben und der Plan noch passt. Änderungen durch Pläne aus `depends_on` sind dabei zu erwarten.
- **Nicht gemeint:** Der Commit ist kein Startpunkt für einen Branch und wird nicht ausgecheckt. Umgesetzt wird auf dem aktuellen Stand.
- **Aktualisieren:** Nur wenn der Plan am neueren Code überprüft und bei Bedarf angepasst wurde.
- **Sonderfälle:** Beruht die Planung auf nicht committeten Änderungen, erwähne das unter "Ausgangslage im Code". Ohne Git-Repository oder ohne Commits entfällt das Feld.

## Vorlage für den Inhalt

Lass optionale Abschnitte weg, wenn sie nichts beitragen.

```markdown
# 012-03: Titel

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

## Risiken (optional)
- Risiko dieses Vorhabens und woran man merkt, dass der Lösungsweg nicht trägt
```

## Vorlage für die Übersicht bei mehreren Plänen

Der Kopf der einzelnen Pläne ist maßgeblich. Die Übersicht fasst ihn zusammen und nennt keinen Status, damit nichts auseinanderläuft.

```markdown
# 012: Pläne zu [Titel der Spec]

- Spec: Link
- Aufgeteilt, weil: ein Satz

| Plan | Ergebnis | Covers | Depends on |
|---|---|---|---|
| 012-01 | ... | A1, AK1 | keine |
| 012-02 | ... | A2, AK2 | keine |
| 012-03 | ... | A4, AK6, AK7 | 012-01, 012-02 |

## Reihenfolge
1. 012-01 und 012-02, parallel möglich
2. 012-03

## Überschneidungen (optional)
- Pläne, die dieselben Dateien ändern und deshalb nacheinander laufen sollten

## ADR-Prüfung
- Neu, abzulösen oder "kein Bedarf", jeweils mit kurzer Begründung
```

Bei nur einem Plan kommt der Abschnitt "ADR-Prüfung" direkt in den Plan.

## Checkliste

- Jede Anforderung und jedes Akzeptanzkriterium der Spec steht bei mindestens einem Plan unter `covers`.
- Kein Plan fügt Funktionen hinzu, die nicht in der Spec stehen.
- Jeder Plan ist ohne Chatverlauf verständlich und in einer Session umsetzbar.
- Jeder Plan hat ein ausgefülltes `depends_on`, notfalls `[]`. Alle genannten IDs existieren, und es gibt keine Kreise.
- `base_commit` ist der Stand, der bei der Planung wirklich gelesen wurde.
- Was ein Plan von seinen Vorgängern braucht, steht unter "Voraussetzungen" und wird von ihnen wirklich geliefert.
- Die Übersicht stimmt mit den Köpfen der Pläne überein.
- Alle genannten Dateien, Symbole und Befehle existieren, sind als neu gekennzeichnet oder werden von einem Vorgänger geliefert.
- Die ADR-Prüfung ist dokumentiert, und in der Spec genannte Ablösungen sind bearbeitet.
- Kein ADR wurde ohne Zustimmung des Nutzers akzeptiert oder abgelöst.
- Pläne, die auf unentschiedenen ADRs beruhen, sind `blockiert` und nennen diese unter `blocked_by`.
- Kein Plan enthält offene Fragen oder Platzhalter wie "TBD".

Der Skill dient dazu aus einem Spec einen konkreten Umsetzungsplan zu erstellen.
