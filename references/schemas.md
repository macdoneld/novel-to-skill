# Evidence and Conflict Schemas

Use JSON Lines for private ledgers and the final source map. One object per line keeps large builds appendable and reviewable.

## Source record

```json
{"source_id":"src-novel","path":"novel.md","role":"final-manuscript","sha256":"...","format":"markdown"}
```

## Evidence claim

```json
{
  "claim_id":"clm-000001",
  "category":"character",
  "subject":"character:lin-yi",
  "predicate":"height_cm",
  "value":178,
  "modality":"fact",
  "phase":"adult",
  "status":"candidate",
  "confidence":"high",
  "sources":[{"chunk_id":"src-novel-s003-c001","location":"paragraph 4"}],
  "review":"none"
}
```

Required fields are `claim_id`, `category`, `subject`, `predicate`, `value`, `modality`, `status`, `confidence`, and non-empty `sources` unless explicitly identified as model inference.

Categories: `identity`, `character`, `event`, `timeline`, `relationship`, `knowledge`, `world`, `object`, `continuity`, and `style`.

Modalities: `fact`, `belief`, `speech`, `memory`, `dream`, `hypothetical`, `author-rule`, `style-observation`, and `inference`.

Statuses: `candidate`, `verified`, `superseded`, `disputed`, and `rejected`. Confidence is `high`, `medium`, or `low`; it describes evidence strength, not narrative importance.

## Entity record

```json
{"entity_id":"character:lin-yi","type":"character","canonical_name":"林一","aliases":["小一"],"claim_ids":["clm-000001"],"review":"verified"}
```

Do not merge entities solely because their names are similar.

## Event record

```json
{
  "event_id":"evt-0001",
  "label":"relationship confirmation",
  "story_time":"high-school-year-2-spring",
  "narration_order":["src-novel-s004-c002"],
  "participants":["character:a","character:b"],
  "location":null,
  "claim_ids":["clm-000101","clm-000102"],
  "certainty":"settled"
}
```

Use relative story time when exact dates are not established. Do not manufacture calendar dates.

## Conflict record

```json
{
  "conflict_id":"cnf-0001",
  "claim_ids":["clm-000021","clm-000145"],
  "type":"phase-difference",
  "severity":"warning",
  "status":"resolved",
  "resolution":"Both apply in different relationship phases.",
  "authority":"phase-qualification",
  "affected_outputs":["references/relationships.md"]
}
```

Conflict types: `direct`, `phase-difference`, `fact-vs-belief`, `version-supersession`, `ambiguous`, `continuity-error`, and `insufficient-evidence`.

Severity is `blocking`, `warning`, or `note`. Status is `open` or `resolved`.

## Final source map

`references/source-map.jsonl` contains only verified or deliberately retained disputed claims. Remove raw excerpts by default. Retain claim ID, compact paraphrase, phase, source role, source identifier, and chunk ID.

The source map is for audits and maintenance. Ordinary fiction generation must not load it.
