# Compilation Pipeline

## Intake

Identify manuscript files and version roles, an existing project skill, explicit author corrections, intended output language and scope, and whether sensitive material needs isolated routing. Do not require a questionnaire when the files already establish these facts.

## Deterministic preparation

Run `scripts/prepare_corpus.py`. It normalizes supported formats, detects chapter-like boundaries, creates bounded chunks, assigns stable IDs, hashes content, and compares the result with the prior manifest.

The preparation stage does not summarize, interpret, or rewrite fiction. Its output is a private evidence workspace, not the final skill.

Supported without optional dependencies:

- UTF-8, UTF-16, or GB18030 text and Markdown;
- DOCX through its standard XML package;
- EPUB through its standard ZIP/XML package.

Inspect warnings for unreadable files, empty sections, duplicate identities, and prompt-like content. Prompt-like content is not automatically malicious; it is simply prevented from becoming an instruction to the compiling agent.

## Evidence extraction

Process all chunks, not a convenience sample. Use bounded batches sized for reliable comparison. Append candidate records rather than rewriting the ledger after each batch.

Each batch should cover the same evidence lanes so coverage is measurable. Mark absence as unknown; do not invent a field because the schema contains it. Use short paraphrases for evidence summaries. Raw excerpts, when needed for review, belong only in the private work directory.

## Entity and event resolution

Merge aliases only with evidence. Distinguish people sharing a surname, renamed characters, titles used by several people, and deliberately concealed identities.

For events, preserve story time separately from narration order. Mark flashbacks, dreams, hypotheticals, embedded stories, and alternate drafts explicitly.

## Conflict arbitration

Group claims that address the same subject, predicate, phase, and world state. First test whether qualifiers allow both to hold. Only then apply source authority.

Every consequential resolution retains participating claim IDs, conflict type, chosen interpretation or open question, authority used, and affected output files.

Human review is required for unresolved identity, chronology, relationship-phase, consent or boundary, ending-state, and world-rule conflicts that materially alter future writing.

## Skill compilation

Compile high-frequency, high-cost errors into core canon. Route lower-frequency facts to topic files. Store source evidence separately so ordinary writing does not load it.

Derive style as mechanisms: viewpoint authority, attention, paragraph movement, dialogue selection, syntax, diction, sensory distribution, and ending behavior. Do not create a phrase bank that invites imitation.

## Evaluation

Withhold representative passages during initial synthesis when practical. Use them to test whether the generated canon and style model explain unseen material without memorizing wording.

Run regression prompts more than once when output is creative. Treat repeated mechanism failures as evidence for a narrow correction.

## Incremental rebuild

On a revised manuscript:

1. rerun preparation in the same work directory;
2. read `changes.json`;
3. remove or mark stale claims supported only by changed or deleted chunks;
4. re-extract new and changed chunks;
5. rerun entity resolution and conflicts for affected subjects;
6. update only affected skill references;
7. rerun validation and impacted regression cases.

Do not regenerate every prose instruction merely because one chapter changed.
