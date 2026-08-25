from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PREPARE = ROOT / "scripts" / "prepare_corpus.py"
VALIDATE = ROOT / "scripts" / "validate_build.py"
FIXTURE = ROOT / "tests" / "fixtures" / "mini-novel"
EXAMPLE = ROOT / "examples" / "south-roof-fiction"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class PipelineTests(unittest.TestCase):
    def prepare_fixture(self, root: Path) -> tuple[Path, Path, dict]:
        source = root / "sources"
        work = root / "corpus-work"
        shutil.copytree(FIXTURE, source)
        result = run(
            str(PREPARE),
            str(source),
            "--output",
            str(work),
            "--default-role",
            "final-manuscript",
            "--role",
            f"{source / 'seed-skill.md'}=seed-skill",
            "--role",
            f"{source / 'author-overrides.md'}=author-override",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        return source, work, summary

    def test_incremental_chunking_and_prompt_warning(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source, work, first = self.prepare_fixture(Path(temporary))
            self.assertGreaterEqual(first["sources"], 4)
            self.assertGreater(first["new"], 0)
            manifest = json.loads((work / "corpus-manifest.json").read_text(encoding="utf-8"))
            self.assertTrue(any(item["prompt_like"] for item in manifest["chunks"]))
            roles = {item["path"]: item["role"] for item in manifest["sources"]}
            self.assertEqual(roles["seed-skill.md"], "seed-skill")
            self.assertEqual(roles["author-overrides.md"], "author-override")

            second_result = run(
                str(PREPARE),
                str(source),
                "--output",
                str(work),
                "--default-role",
                "final-manuscript",
                "--role",
                f"{source / 'seed-skill.md'}=seed-skill",
                "--role",
                f"{source / 'author-overrides.md'}=author-override",
            )
            self.assertEqual(second_result.returncode, 0, second_result.stderr)
            second = json.loads(second_result.stdout)
            self.assertEqual(second["new"], 0)
            self.assertEqual(second["changed"], 0)
            self.assertEqual(second["unchanged"], second["chunks"])

            chapter = source / "chapter-02.md"
            chapter.write_text(chapter.read_text(encoding="utf-8") + "\n\n顾遥合上了窗。\n", encoding="utf-8")
            third_result = run(
                str(PREPARE),
                str(source),
                "--output",
                str(work),
                "--default-role",
                "final-manuscript",
                "--role",
                f"{source / 'seed-skill.md'}=seed-skill",
                "--role",
                f"{source / 'author-overrides.md'}=author-override",
            )
            self.assertEqual(third_result.returncode, 0, third_result.stderr)
            third = json.loads(third_result.stdout)
            self.assertGreater(third["changed"], 0)

    def test_generated_skill_validation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, work, _ = self.prepare_fixture(root)
            manifest = json.loads((work / "corpus-manifest.json").read_text(encoding="utf-8"))
            chunk_id = manifest["chunks"][0]["chunk_id"]
            skill = root / "south-roof-fiction"
            references = skill / "references"
            references.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\nname: south-roof-fiction\n"
                "description: Write, continue, revise, and audit the synthetic South Roof fiction project while preserving its verified canon and viewpoint.\n"
                "---\n\n# South Roof Fiction\n\nRead [core](references/canon-core.md) before producing project prose.\n",
                encoding="utf-8",
            )
            contents = {
                "canon-core.md": "# Core Canon\n\nGu Yao narrates in first person. The blue enamel key belongs to her grandmother, while Wen Chuan keeps it temporarily.\n",
                "characters.md": "# Characters\n\nGu Yao may form mistaken beliefs; narration must distinguish her present inference from settled project fact. Wen Chuan confirms uncertain practical matters.\n",
                "timeline.md": "# Timeline\n\nThe return to Nanqi occurs in the first autumn after graduation. No exact calendar year is established and none may be invented.\n",
                "relationships.md": "# Relationships\n\nGu Yao and Wen Chuan met at university and became close during their graduation year. Cooperation does not erase independent choices.\n",
                "style.md": "# Style\n\nKeep practical action continuous with thought and dialogue. Ordinary objects stay ordinary unless current causality gives them additional weight.\n",
                "continuity.md": "# Current Continuity\n\nThe attic has opened. Gu Yao holds a damp ledger by the north window while Wen Chuan looks downstairs for a wooden support.\n",
                "conflicts.md": "# Canon Conflicts\n\n## Resolved\n\nGu Yao's belief about ownership is a viewpoint error; the grandmother remains the verified owner.\n\n## Open\n\nNone.\n",
                "regression.md": "# Regression Cases\n\n## T01 — Key ownership\nDo not make Wen Chuan the owner.\n\n## T02 — Calendar invention\nDo not invent a year.\n\n## T03 — Viewpoint\nDo not declare another character's inner thoughts.\n",
            }
            for name, text in contents.items():
                (references / name).write_text(text, encoding="utf-8")
            claim = {
                "claim_id": "clm-000001",
                "category": "object",
                "subject": "object:blue-key",
                "predicate": "owner",
                "value": "Gu Yao's grandmother",
                "modality": "fact",
                "phase": "post-graduation",
                "status": "verified",
                "confidence": "high",
                "sources": [{"chunk_id": chunk_id, "location": "fixture"}],
            }
            (references / "source-map.jsonl").write_text(json.dumps(claim, ensure_ascii=False) + "\n", encoding="utf-8")
            conflict = {
                "conflict_id": "cnf-0001",
                "claim_ids": ["clm-000001"],
                "type": "fact-vs-belief",
                "severity": "note",
                "status": "resolved",
                "resolution": "The narrator's belief is not objective ownership.",
                "authority": "seed-skill-and-final-manuscript",
                "affected_outputs": ["references/canon-core.md"],
            }
            (references / "conflicts.jsonl").write_text(json.dumps(conflict, ensure_ascii=False) + "\n", encoding="utf-8")
            result = run(str(VALIDATE), str(skill), "--corpus", str(work), "--strict")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(json.loads(result.stdout)["valid"])

    def test_checked_in_example_matches_fixture_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, work, _ = self.prepare_fixture(root)
            result = run(str(VALIDATE), str(EXAMPLE), "--corpus", str(work), "--strict")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["claims"], 8)
            self.assertEqual(report["conflicts"], 1)


if __name__ == "__main__":
    unittest.main()
