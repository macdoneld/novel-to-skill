# Dedicated Skill Compilation

## Output contract

The output is a project-specific writing skill, not a searchable archive and not a summary of the novel.

Minimum tree:

```text
project-fiction-skill/
|-- SKILL.md
|-- agents/openai.yaml
`-- references/
    |-- canon-core.md
    |-- characters.md
    |-- timeline.md
    |-- relationships.md
    |-- world.md
    |-- style.md
    |-- continuity.md
    |-- conflicts.md
    |-- regression.md
    `-- source-map.jsonl
```

Remove `world.md` or another topic file when the corpus has no decisions for that domain. Add a domain file only with a distinct trigger and verified content.

## Entrypoint

Keep `SKILL.md` focused on exact activation boundaries, default viewpoint or phase, minimum always-read files, trigger-to-reference routing, authority and conflicts, relevant task modes, and final verification. Do not list every fact in the entrypoint.

## Core canon

Include only facts that are frequently needed or costly to violate. A controlled summary may repeat a topic fact only when the duplication prevents a common serious error. Mark the topic file as authoritative.

## Characters

Separate hard facts, stable decision patterns, phase-qualified behavior, knowledge and blind spots, speech tendencies, and common stereotype failures. Avoid adjective stacks and fixed choreography.

## Timeline and relationships

Store chronology as settled sequence plus interpretation rules. Distinguish behavioral firsts from identity or status firsts. Describe relationship phase, permissions, boundaries, responsibilities, conflict mechanisms, and demonstrated repairs without turning old scenes into templates.

## World and objects

Store capabilities, limits, costs, ownership, access, locations, and state transitions that change decisions. Avoid encyclopedic lore with no downstream effect.

## Style

Extract mechanisms rather than surface mimicry:

- viewpoint authority and narrative distance;
- how attention moves;
- paragraph boundaries and sentence movement;
- when dialogue remains direct;
- function of interiority, description, and action;
- diction and sensory distribution;
- how scenes enter, grow, transition, and stop;
- demonstrated model failure patterns.

Short authorized samples may be retained only when mechanisms cannot be specified adequately. They must not become reusable plot material.

## Continuity

Record the durable end state of the supplied manuscript: locations, knowledge, relationships, injuries, object state, open commitments, and the final concrete beat relevant to continuation. Do not repeat the complete plot.

## Conflicts and tests

`conflicts.md` separates resolved decisions from open author questions. Ordinary generation reads it only when the prompt touches an affected subject.

Generate regression cases from real evidence and likely failures. Include expected reference routing, hard invariants, forbidden contamination, and conflict behavior. Do not require exact output text.

## No-empty-shell rule

Every retained project file must contain verified project-specific content. Delete placeholder sections, unused files, example names, and scaffold instructions before validation.
