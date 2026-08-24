# Novel to Skill

`novel-to-skill` compiles an existing fiction corpus into a dedicated Agent Skill. It accepts manuscripts, an optional prior project skill, and author corrections; then guides an agent through evidence extraction, canon reconciliation, phase-aware modeling, style distillation, skill compilation, and behavioral evaluation.

It is designed for long-running fiction where sending the entire manuscript with every request is expensive and unreliable.

## What makes it different

- Processes every chapter-sized chunk instead of sampling the beginning, middle, and end.
- Keeps claims linked to stable source chunk IDs.
- Separates narrative fact, character belief, speech, memory, dream, and inference.
- Preserves relationship and character changes by story phase.
- Records unresolved contradictions instead of silently choosing one version.
- Compiles a progressively loaded project skill rather than a flat summary.
- Supports incremental rebuilds when manuscript files change.
- Generates behavior-based regression cases instead of exact-text snapshots.
- Keeps raw manuscripts and private build artifacts outside the generated skill.

## Inputs and outputs

Inputs may include TXT, Markdown, DOCX, or EPUB manuscripts, a previous project-specific Skill, notes, alternate drafts, and explicit author corrections.

The output is an installable fiction Skill containing routed canon references, style mechanisms, current continuity, conflicts, a source map, and regression cases. The manuscript itself is not copied into the output.

## Workflow

1. Install or place this directory in a compatible Agent Skills location.
2. Invoke `$novel-to-skill` and point it at the authorized source files.
3. The host agent runs the local corpus preparation script.
4. The agent extracts and reconciles evidence in bounded batches.
5. The agent compiles and validates the dedicated project Skill.
6. The author reviews blocking conflicts and consequential inferences.

The repository includes `examples/south-roof-fiction/`, a fully compiled synthetic project Skill. It demonstrates evidence-backed canon, a resolved fact-versus-belief conflict, phase-aware continuity, source mapping, and project-specific regression cases; it is not a second blank scaffold.

Deterministic preparation can also be run directly:

```text
python scripts/prepare_corpus.py manuscript/ --output corpus-work
```

Validate a generated Skill:

```text
python scripts/validate_build.py generated-project-skill --corpus corpus-work
```

Run the bundled end-to-end regression suite:

```text
python -m unittest discover -s tests -v
```

The preparation and validation scripts make no network or model calls. Semantic extraction is performed by the host agent and follows that model provider's data terms.

## Source roles

The default authority order is:

1. author corrections;
2. hard canon in a prior project Skill;
3. final manuscript;
4. draft manuscript;
5. notes and alternate material;
6. model inference.

Authority is applied only after distinguishing objective story facts from character beliefs, lies, dreams, speculation, and figurative language.

## Privacy

Do not commit `corpus-work/`, private manuscripts, extracted chunks, or private generated skills. Publishing this compiler never implies permission to publish its inputs. The included test fixture is synthetic.

## Design influences

This implementation is independent, but its architecture learns from several public projects:

- [bookskill](https://github.com/veyralabsgroup/bookskill): deterministic document extraction, chapter-aware progressive loading, and incremental hashes.
- [corpus-to-skill](https://github.com/nicholasswhite/corpus-to-skill): claim ledgers, provenance, explicit disagreements, and skill compilation.
- [xnovelist](https://github.com/giapnguyen74/xnovelist): evidence-backed characters, filtered Story Bible context, and position-dependent continuity.
- [Story Skills](https://github.com/danjdewhurst/story-skills): structured story state and deterministic continuity checks.
- [Bookwright](https://github.com/jmorenobl/bookwright): plain-text source of truth and spec-driven long-form authoring.

No source code from these projects is copied here.

## Status

This is an MVP Agent Skill and local deterministic toolchain. It validates structure and traceability, but literary and semantic quality still require model-based evaluation and author review.

## License

MIT. The license covers this compiler, not manuscripts or generated project knowledge supplied by users.

