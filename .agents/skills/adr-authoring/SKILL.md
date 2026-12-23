---
name: adr-authoring
description: Bewertet für OpenLoupe, ob eine Architekturentscheidung einen neuen ADR, die Pflege eines bestehenden ADR oder keinen ADR rechtfertigt, und erstellt bei Bedarf ADRs mit dem Projekt-Template. Verwenden bei ADR-Anfragen und Entscheidungen mit erheblichen Folgekosten einer späteren Umkehr.
---

# ADR-Erstellung

Halte die Zahl aktiver ADRs klein. Ein ADR ist das Ergebnis einer Abwägung,
kein automatisches Nebenprodukt einer Codeänderung oder Technologiewahl.
Ein begründetes „kein ADR erforderlich“ ist ein vollständiges Ergebnis.

Halte Werkzeugausgaben klein: Suche mit engen Begriffen und lass dir nur die
Zeilen oder den Abschnitt ausgeben, die du brauchst. Weite die Suche erst aus,
wenn der erste Blick nicht reicht. Deine Recherche sieht später niemand: Was
davon für die Entscheidung zählt, muss im ADR oder in deiner Begründung stehen.

Gehört ein Zitat oder Codeblock zu einem Listenpunkt, rücke ihn unter diesem
Punkt ein, damit die Liste zusammenhängend bleibt.

## Kontext und vorhandene Entscheidungen

Lies den [ADR-Index](../../../docs/adr/README.md), thematisch passende ADRs
einschließlich abgelöster Entscheidungen sowie den betroffenen Code und relevante
Tests. Beziehe die bisherige Unterhaltung und ausdrückliche Vorgaben ein.
Unterscheide getroffene Entscheidungen, beobachtetes Verhalten und offene Vorschläge.
Nutze bestehende ADRs als Kontext, nicht als Beleg, dass jede ähnlich große Änderung
ebenfalls einen ADR verdient.

## Relevanz vor dem Schreiben abwägen

Beantworte für die konkrete Entscheidung:

- Welche längerfristige Bindung entsteht? Benenne betroffene Daten, öffentliche
  Schnittstellen, Integrationen, installierte Systeme oder tragende Abhängigkeiten.
- Wie würde eine spätere Umkehr praktisch aussehen? Benenne notwendige Migrationen,
  Kompatibilitätszusagen, koordinierte Änderungen oder umfangreiche Umbauten.
- Reicht stattdessen eine lokale Codeänderung mit überschaubarer Prüfung?
  Dann ist die Entscheidung in der Regel zu leicht umkehrbar für einen ADR.
- Welches dauerhafte Warum ginge ohne ADR verloren? Könnten README, Codekommentar,
  Issue oder Commit-Nachricht die nötige Erklärung angemessen festhalten?
- Ist das Problem bereits durch einen bestehenden ADR abgedeckt?

Erstelle einen neuen ADR nur, wenn eine konkrete, erhebliche Bindung oder ein
schwer rückgängig zu machender Zielkonflikt erkennbar ist und die zusätzliche
Dokumentation dafür langfristig nützlich ist. Codeumfang, ein neuer Paketname,
das Wort „Architektur“ und hypothetisches zukünftiges Wachstum reichen nicht.
Bei kleinen Änderungen und schwacher Evidenz bevorzuge keinen neuen ADR.
Fehlen für eine tatsächlich folgenreiche Entscheidung entscheidende Informationen,
benenne diese gezielt; erfinde keine Migrationskosten.

## Zwischen keinem, bestehendem und neuem ADR wählen

| Ergebnis | Wann es passt | Vorgehen |
| --- | --- | --- |
| Kein ADR | Lokal und leicht umkehrbar oder kein eigenständiger Architekturentscheid | Kurz begründen; bei Bedarf die vorhandene technische Dokumentation aktualisieren. Keine zusätzliche Nicht-Entscheidungsdatei anlegen. |
| Bestehenden ADR pflegen | Dieselbe Entscheidung gilt weiter; Nachweise, Grenzen oder Fakten brauchen Ergänzung | Den passenden ADR gezielt ergänzen, Datum aktualisieren und die ursprüngliche Entscheidung erhalten. |
| Bestehenden Entwurf überarbeiten | Ein passender `proposed`-ADR beschreibt dieselbe noch offene Entscheidung | Den Entwurf weiterführen, keinen parallelen ADR eröffnen. |
| Neuen ADR anlegen | Eine eigenständige Entscheidung besteht die Relevanzprüfung und wird noch nicht erfasst | Einen fokussierten ADR mit Alternativen, Wechselkosten und Folgen verfassen. |
| Bestehenden ADR ablösen | Eine maßgebliche neue Entscheidung widerspricht einer bisher akzeptierten | Einen Nachfolger erstellen, den Vorgänger als abgelöst kennzeichnen und beide verlinken. |

Eine neue Implementierung innerhalb einer geltenden Entscheidung braucht keinen
Nachfolge-ADR. Ändert sich eine akzeptierte Entscheidung tatsächlich, überschreibe
ihre historische Begründung nicht stillschweigend. Fällt die Änderung selbst unter
die Relevanzschwelle, erläutere das knapp und dokumentiere die Abweichung im
bestehenden ADR statt automatisch einen neuen zu erzeugen.

Beispiele zur Kalibrierung:

- Ein anderes Polling-Intervall oder korrigierte Widget-Abmessungen: üblicherweise kein ADR.
- Ein zusätzlicher Hardwaretest bestätigt eine bisher offene Plattform:
  „Confirmation“ des vorhandenen ADR ergänzen.
- Eine lokal austauschbare Hilfsbibliothek ohne Daten- oder Schnittstellenbindung:
  üblicherweise Commit-Begründung statt ADR.
- Ein neues persistentes Datenmodell mit nötiger Migration vorhandener
  Benutzerkonfigurationen: Kandidat für einen neuen oder ablösenden ADR;
  zuerst tatsächliche Migration und bestehende Datenhaltungsentscheidung prüfen.

Benenne vor dem Schreiben knapp das Ergebnis, den passenden bestehenden ADR
(falls vorhanden), die konkreten Wechselkosten und den Grund für oder gegen
einen neuen Record. Arbeite bei ausreichender Evidenz ohne zusätzliche
Bestätigungsrunde weiter. Erzeuge keine zusätzlichen aktiven ADRs allein,
um jede im Gespräch erwähnte Alternative oder Beobachtung abzubilden.

## ADRs verfassen und pflegen

Nutze [assets/adr-template.md](assets/adr-template.md). Die Vorlage entspricht
[docs/adr/template.md](../../../docs/adr/template.md); halte beide bei einer
ausdrücklich gewünschten Template-Änderung konsistent.

- Schreibe nach `docs/adr/NNNN-beschreibender-titel.md` mit der nächsten freien
  vierstelligen Nummer. Verwende Deutsch für den Inhalt und die englischen
  Abschnittsnamen des Templates.
- Setze `proposed` für offene Vorschläge und `accepted` für bereits getroffene
  Entscheidungen. Rückwirkende Erfassung ist möglich, muss aber als solche
  erkennbar sein. Verwende das tatsächliche Aktualisierungsdatum.
- Beschreibe Problem und Entscheidung, keine vollständige Implementierungsanleitung.
  Ein ADR behandelt einen zusammenhängenden Zielkonflikt; verteile eine
  Entscheidung nicht unnötig auf mehrere Records.
- Nenne ernsthafte Alternativen und nachvollziehbare Vor- und Nachteile.
  Behaupte keine Evaluation, Benchmarks oder Teamzustimmung, die nicht stattgefunden haben.
- Beschreibe insbesondere spätere Wechselkosten, akzeptierte Nachteile und
  konkrete Anlässe zur Neubewertung.
- Verlinke relevante Implementierung und Nachweise relativ zur ADR-Datei.
  Trenne in „Confirmation“ vorhandene Tests, manuelle Beobachtungen und offene
  Prüfungen. Simulierte Tests belegen keine echte Hardware- oder Plattformkompatibilität.
- Entferne optionale Abschnitte ohne Mehrwert und alle Platzhalter aus fertigen ADRs.
- Pflege den Index. Markiere einen ersetzten ADR erst mit
  `superseded by ADR-NNNN`, wenn der Nachfolger akzeptiert ist; ein vorgeschlagener
  Nachfolger setzt die geltende Entscheidung noch nicht außer Kraft.

## Abschlussprüfung

Prüfe nochmals, ob ein vorhandener ADR genügt und ob der neue Record seine
dauerhaften Pflegekosten rechtfertigt. Prüfe Status, Datum, Nummerierung,
relative Links, Widersprüche zum Code und zur Unterhaltung sowie den Index.
Bei reinen Dokumentationsänderungen genügt eine passende Dokumentationsprüfung.

Berichte knapp, welche ADRs neu angelegt, ergänzt oder abgelöst wurden und warum
andere Kandidaten keinen ADR erhalten haben. Starte keine Repository-weite
Bereinigung bestehender ADRs, sofern nur eine konkrete Entscheidung angefragt ist.
