---
name: write-spec
description: Verdichte den bisherigen Chatverlauf zu einer eigenständig verständlichen Spezifikation des Was und Warum. Verwende den Skill, wenn eine Spec aus dem Gespräch erstellt werden soll; melde bei wesentlichen Lücken stattdessen konkreten Klärungsbedarf.
---

# Spec schreiben

Verdichte den bisherigen Chatverlauf zu einer Spezifikation. Die Spec hält fest, **was** entstehen soll und **warum**. Das **Wie** entscheidet ein späterer Planungsschritt. Wer die Spec liest, kennt den Chat nicht: Sie muss für sich allein verständlich sein.

Eine Spec ist eine verlässliche Grundlage für alles Weitere. Deshalb gibt es nur zwei mögliche Ergebnisse:

1. **Eine Spec-Datei ohne offene Fragen**, wenn zu 90 bis 95 % klar ist, was der Nutzer will.
2. **Keine Spec**, sondern ein genauer Hinweis, was noch geklärt werden muss.

Ein Entwurf mit Lücken ist kein drittes Ergebnis. Schreibe auch keinen Code, keinen Implementierungsplan und keine Aufgabenliste.

Halte Werkzeugausgaben klein, wenn du im Projekt nachsiehst: Suche mit engen Begriffen und lass dir nur die Zeilen oder den Abschnitt ausgeben, die du brauchst. Weite die Suche erst aus, wenn der erste Blick nicht reicht. Den Chatverlauf und relevante ADRs wertest du trotzdem vollständig aus. Deine Recherche sieht später niemand: Was davon für das Vorhaben zählt, muss in der Spec stehen.

Gehört ein Zitat oder Codeblock zu einem Listenpunkt, rücke ihn unter diesem Punkt ein, damit die Liste zusammenhängend bleibt.

## Ablauf

### 1. Chatverlauf auswerten

Geh den gesamten Verlauf durch, nicht nur die letzten Nachrichten. Sammle Problem, Ziele, Nutzergruppen, Funktionen, Regeln, Grenzfälle, Ausschlüsse und technische Hinweise.

Achte dabei auf die Herkunft jeder Aussage:

- **Vom Nutzer gesagt oder ausdrücklich bestätigt:** gehört in die Spec.
- **Vom Agent vorgeschlagen, nie bestätigt:** ist keine Anforderung. Lass es weg, außer das Vorhaben ist ohne diese Entscheidung nicht klar. Dann ist es eine wesentliche Lücke (Schritt 3).
- **Später korrigiert oder verworfen:** Es gilt der letzte Stand. Bewusst Verworfenes ist oft ein gutes Nicht-Ziel.

Enthält der Verlauf keine erkennbare Idee, etwa in einer frischen Session, sag das und bitte um eine Beschreibung. Erfinde kein Feature. Wurde der Verlauf zusammengefasst oder gekürzt, weise darauf hin, dass Details fehlen können.

### 2. ADRs und bestehende Specs einbeziehen

Suche im Projekt nach Architecture Decision Records. Übliche Orte sind `docs/adr/`, `docs/adrs/`, `docs/decisions/`, `doc/adr/` und `adr/`. Beachte auch Hinweise in `CLAUDE.md`, `AGENTS.md` oder `README.md`. Lies zuerst Titel und Status, dann die relevanten ADRs vollständig.

| Status | Umgang |
|---|---|
| Akzeptiert | Verbindliche Rahmenbedingung |
| Vorgeschlagen | Nicht bindend; bei Relevanz unter den technischen Hinweisen nennen |
| Abgelöst, veraltet, abgelehnt | Nicht anwenden; bei abgelösten ADRs den Nachfolger lesen |

Übernimm aus einem ADR nur, was es für dieses Vorhaben bedeutet, und verweise auf die Datei. Kopiere seinen technischen Inhalt nicht in die Anforderungen.

Widerspricht eine Anforderung einem akzeptierten ADR, ist das eine wesentliche Lücke: Der Nutzer muss entscheiden, was gilt. Löse den Konflikt nicht stillschweigend auf. Hat der Nutzer im Chat schon entschieden, frag nicht erneut.

Soll ein akzeptiertes ADR für dieses Vorhaben nicht mehr gelten, halte das unter "Rahmenbedingungen" als Auftrag an die Planung fest: "ADR-NNN steht A3 entgegen und ist laut Nutzer in der Planung abzulösen." Damit ist der Konflikt für die Spec geklärt.

Ändere selbst keine ADRs, auch nicht ihren Status, und lege keine neuen an. ADRs halten Wie-Entscheidungen fest und entstehen deshalb erst in der Planung.

Sieh dir auch vorhandene Specs an, um Ablageort, Nummerierung, Begriffe und Überschneidungen zu erkennen. Gibt es keine ADRs, vermerke das kurz und mach weiter.

### 3. Reife prüfen

Entscheide vor dem Schreiben, ob der Stand für eine Spec reicht. Die 90 bis 95 % sind keine Rechengröße, sondern bedeuten: **Der Nutzer würde die fertige Spec lesen und höchstens Kleinigkeiten ändern.** Das ist der Fall, wenn all das klar ist:

- Welches Problem gelöst wird, für wen und mit welchem Ziel
- Was dazugehört und wo die Grenze verläuft
- Wie sich jede Funktion im Normalfall verhält
- Was in den Fehler- und Grenzfällen geschieht, die das Ergebnis spürbar verändern
- Woran man für jede Anforderung erkennt, dass sie erfüllt ist
- Dass sich weder Aussagen untereinander noch Anforderungen und akzeptierte ADRs ungeklärt widersprechen

Klar ist ein Punkt auch dann, wenn er sich aus dem Zusammenhang eindeutig ergibt. Der Nutzer muss nicht jeden einzeln ausgesprochen haben. Die Liste ist ein Prüfraster und kein Fragebogen.

Eine Lücke ist nur dann **wesentlich**, wenn beides zutrifft:

1. Mehrere Antworten sind ähnlich plausibel, und der Zusammenhang spricht für keine davon deutlich.
2. Je nach Antwort entstünde eine spürbar andere Spec.

Alles andere ist keine Lücke, sondern höchstens eine Annahme. Ausnahme: Ein Widerspruch zu einem akzeptierten ADR ist immer wesentlich, solange der Nutzer nicht entschieden hat. Offene Fragen zur technischen Umsetzung zählen nicht, denn sie gehören in die Planung.

Sei in beide Richtungen ehrlich: Überdecke keine echte Unsicherheit, aber suche auch nicht nach Lücken, um gründlich zu wirken.

| Ergebnis | Nächster Schritt |
|---|---|
| Keine wesentliche Lücke | Ohne Rückfrage und ohne Bestätigung weiter mit Schritt 5 |
| Eine bis fünf wesentliche Lücken, die sich mit kurzen Antworten schließen lassen | Schritt 4 |
| Mehr als fünf, oder das Vorhaben ist im Kern unklar | Keine Spec, sondern Klärungsbedarf melden |

### 4. Rückfragen stellen, nur falls nötig

Dieser Schritt entfällt, wenn die 90 bis 95 % schon erreicht sind. **Null Fragen sind der Idealfall.** Der Nutzer hat sein Vorhaben meist schon im Chat geklärt, und jede überflüssige Frage kostet ihn Zeit.

Stelle genau die Fragen, deren Antwort zu den 90 bis 95 % fehlt. Fünf ist die Obergrenze, kein Richtwert: Fehlt ein Punkt, stell eine Frage. Fülle nicht mit weiteren auf, nur weil du ohnehin gerade fragst.

Nicht fragen:

- um Verstandenes bestätigen zu lassen ("Habe ich richtig verstanden, dass ...?")
- um eine Erlaubnis zum Schreiben einzuholen
- um zusätzliche Funktionen ins Spiel zu bringen
- nach Einzelheiten, die du als Annahme festhalten kannst
- nach etwas, das Chat oder Projekt schon beantworten
- zur technischen Umsetzung

Bündle die Fragen in einer Nachricht, jeweils mit einem Vorschlag, und warte auf die Antworten.

Prüfe danach die Reife erneut. Bleibt eine wesentliche Lücke, weil Antworten fehlen, ausweichen oder neue Unklarheit schaffen, melde Klärungsbedarf. Hänge keine zweite Fragerunde an. Dasselbe gilt, wenn gerade niemand antworten kann.

### 5. Spec schreiben

Folge der Konvention des Projekts. Gibt es keine, verwende `docs/specs/NNN-kurzer-name.md` mit der nächsten freien Nummer. Überschreibe keine bestehende Spec ungefragt: Existiert zu diesem Vorhaben schon eine und geht aus dem Chat nicht hervor, ob sie aktualisiert werden soll, frag nach. Ohne Dateizugriff gib die Spec als Markdown aus.

Schreib in der Sprache bestehender Specs, sonst in der Sprache des Chats.

Für die verbleibenden Kleinigkeiten darfst du naheliegende Annahmen treffen. Halte sie unter "Annahmen" als klare Aussage fest, nicht als Frage. Stößt du beim Schreiben doch noch auf eine wesentliche Lücke, geh zurück zu Schritt 3, statt sie als Annahme zu tarnen.

### 6. Prüfen und übergeben

Geh die Checkliste unten durch und korrigiere, was nicht passt. Melde dann knapp den Ablageort, die getroffenen Annahmen, die berücksichtigten ADRs und solche, die in der Planung abzulösen sind. Wiederhole nicht den Inhalt der Spec und hänge keine Fragen an.

## Klärungsbedarf melden

Reicht der Stand nicht, sag ausdrücklich, dass du keine Spec geschrieben hast. Lege keine Datei an und liefere auch keinen Teilentwurf. Antworte so:

```markdown
**Keine Spec geschrieben: Das Vorhaben ist noch nicht klar genug.**

Bisher klar: Ein bis drei Sätze zum gesicherten Stand.

Noch zu klären:
1. **Thema:** Was genau fehlt oder sich widerspricht.
   - Warum es zählt: Was sich je nach Antwort ändert
   - Gebraucht wird: Welche Entscheidung oder Angabe, gern mit zwei oder drei Optionen

Nächster Schritt: Womit der Nutzer am besten anfängt.
```

Nenne alle wesentlichen Lücken und nur diese, die wichtigste zuerst, und fasse Verwandtes zusammen. Bleib konkret: "Anforderungen genauer beschreiben" hilft niemandem. "Was passiert mit den Dateien, wenn ein Nutzerkonto gelöscht wird: mitlöschen, übertragen oder aufbewahren?" lässt sich beantworten.

## Was und Wie trennen

Prüffrage für jede Anforderung: **Könnte ein Team sie mit einem völlig anderen Tech-Stack erfüllen?** Wenn nein, steckt vermutlich Umsetzung darin. Formuliere dann das beobachtbare Verhalten und verschiebe das technische Detail in die Hinweise.

| Aus dem Chat | In den Anforderungen | In den technischen Hinweisen |
|---|---|---|
| "Sessions in Redis mit 30 Minuten TTL" | Nach 30 Minuten Inaktivität muss man sich neu anmelden. | Redis mit TTL wurde als Session-Speicher genannt. |
| "Per WebSocket ans Frontend pushen" | Neue Einträge erscheinen ohne manuelles Neuladen. | WebSockets wurden als Übertragungsweg genannt. |

Eine Technik darf in den Anforderungen stehen, wenn sie selbst Teil des gewünschten Ergebnisses ist, zum Beispiel "Export als CSV" oder "funktioniert mit vorhandenen CalDAV-Kalendern". Verbindliche Vorgaben aus ADRs oder der Umgebung gehören unter "Rahmenbedingungen".

Technische Hinweise sind Material für die Planung, keine Vorgabe. Gib sie so wieder, wie sie im Chat fielen, samt Begründung, falls es eine gab. Ergänze keine eigenen Lösungsideen. Hat der Nutzer eine Technik ausdrücklich als zwingend bezeichnet, nimm sie als Rahmenbedingung auf und nenne ihn als Quelle.

## Vorlage

Lass optionale Abschnitte weg, wenn es nichts zu sagen gibt. Passe den Umfang dem Vorhaben an: Ein kleines Feature braucht eine Seite, keine zehn.

```markdown
# NNN: Titel

- Status: Entwurf
- Datum: JJJJ-MM-TT
- Relevante ADRs: Links oder "keine"

## Zusammenfassung
Zwei bis vier Sätze: Was entsteht, für wen und wozu?

## Ausgangslage und Problem
Wie ist es heute, und was stört daran?

## Ziele
- Z1: Angestrebtes Ergebnis, nicht die Funktion

## Nicht-Ziele
- Was bewusst nicht dazugehört, mit kurzem Grund, falls bekannt

## User-Stories (optional)
- US1: Als [Rolle] möchte ich [Fähigkeit], damit [Nutzen].

## Anforderungen
- A1: Beobachtbares Verhalten oder fachliche Regel

## Akzeptanzkriterien
- [ ] AK1 (A1): Gegeben [Ausgangslage], wenn [Ereignis], dann [beobachtbares Ergebnis].

## Rahmenbedingungen (optional)
- Verbindliche Vorgabe und ihre Folge für dieses Vorhaben (Quelle: ADR-NNN oder Nutzervorgabe)
- ADR-NNN steht [Anforderung] entgegen und ist laut Nutzer in der Planung abzulösen.

## Annahmen (optional)
- Kleinigkeit, die im Chat nicht zur Sprache kam und hier so festgelegt ist

## Technische Hinweise, unverbindlich (optional)
Im Gespräch genannte Ideen zur Umsetzung. Die Planung darf davon abweichen.
- Hinweis und Begründung, falls genannt
```

**User-Stories** lohnen sich, wenn Rollen oder Nutzen erklären, warum etwas gebraucht wird. Erfinde keine Rollen, um das Format zu füllen.

**Nicht-Ziele** grenzen naheliegende Erwartungen ab. Nimm nur Abgrenzungen auf, die der Nutzer genannt oder bestätigt hat. Gibt es keine, schreib "Keine benannt", statt danach zu fragen.

**Akzeptanzkriterien** müssen ohne Blick in den Code eindeutig mit Ja oder Nein prüfbar sein. Decke neben dem Normalfall auch die besprochenen Fehler- und Grenzfälle ab. Ersetze "schnell" oder "benutzerfreundlich" durch etwas Prüfbares. Fehlt dafür ein Wert, halte einen üblichen als Annahme fest. Nur wenn der genaue Wert das Vorhaben spürbar verändert, ist er eine wesentliche Lücke.

## Checkliste

- Die Spec enthält keine offenen Fragen, auch nicht versteckt als "TBD", "noch zu klären", "ggf." oder als Annahme mit großer Tragweite.
- Jede Anforderung lässt sich auf den Nutzer, ein ADR oder eine markierte Annahme zurückführen.
- Jede Anforderung hat mindestens ein Akzeptanzkriterium.
- Ziele, Anforderungen und Kriterien bestehen die Prüffrage zum Tech-Stack.
- Kein technischer Hinweis aus dem Chat ging verloren, und keiner liest sich wie eine Vorgabe.
- Spätere Korrekturen des Nutzers haben frühere Aussagen ersetzt.
- Kein Widerspruch zu einem akzeptierten ADR ist ungeklärt. Abzulösende ADRs stehen unter "Rahmenbedingungen".
- Die Spec ist ohne den Chat verständlich.
