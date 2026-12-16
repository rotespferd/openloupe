# Repository-Anweisungen

@/Users/mhahne/.codex/RTK.md

## Architekturentscheidungen und ADRs

Verwende den lokalen Skill
[adr-authoring](.agents/skills/adr-authoring/SKILL.md), wenn wichtige
Architekturentscheidungen getroffen oder wesentlich geändert werden, die später
nicht ohne Weiteres oder nur mit erheblichen Kosten rückgängig gemacht werden
können. Dazu zählen beispielsweise Entscheidungen mit Datenmigrationen,
langfristigen Schnittstellenzusagen oder umfangreichen notwendigen Umbauten.

Die Anwendung des Skills verpflichtet zur Abwägung, nicht automatisch zur
Erstellung eines neuen ADR. Prüfe, ob die konkreten Wechselkosten einen ADR
rechtfertigen, ein bestehender ADR genügt oder eine leicht umkehrbare Entscheidung
besser im Code, README oder Commit erklärt wird. Halte die Zahl aktiver ADRs klein.

Dokumentiere das Ergebnis dieser Abwägung kurz in der Arbeitszusammenfassung.
Erforderliche ADRs werden mit dem Template des Skills unter `docs/adr/` gepflegt.
