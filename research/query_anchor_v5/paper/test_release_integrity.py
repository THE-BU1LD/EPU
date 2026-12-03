"""Focused release-integrity checks using synthetic files; no research execution."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest import mock

import package_release
import verify_paper
from build_integrity import build_input_paths


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class ReleaseIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.paper = self.root / "paper"
        self.paper.mkdir()
        (self.paper / "generated").mkdir()
        self.sources = ("main.tex", "references.bib", "arxiv.sty",
                        "CLAIM_EVIDENCE_MATRIX.csv", "FLAW_REGISTER.md")
        self.assets = ("generated/v5_results.tex", "generated/v5_hypotheses.tex",
                       "generated/v5_accuracy.pdf", "generated/real_hypotheses.tex",
                       "generated/real_accuracy.tex", "CLAIM_EVIDENCE_MATRIX.csv")
        for name in (*self.sources, *self.assets, "main.pdf"):
            (self.paper / name).write_bytes(f"synthetic fixture: {name}\n".encode())
        self.inputs = build_input_paths(self.paper)
        for name, path in self.inputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"synthetic evidence input: {name}\n")
        build = {"status": "PASS_PAPER_ASSET_BUILD",
                 "inputs": {name: digest(path) for name, path in self.inputs.items()},
                 "outputs": {name: digest(self.paper / name) for name in self.assets}}
        (self.paper / "BUILD_RECEIPT.json").write_text(json.dumps(build))
        self.visual_receipt = self.root / "visual-review.json"
        self.visual = {"status": "PASS_VISUAL_REVIEW", "reviewer": "TEST FIXTURE",
                       "reviewed_at": "2000-01-01T00:00:00Z",
                       "pdf_sha256": digest(self.paper / "main.pdf")}
        self.visual_receipt.write_text(json.dumps(self.visual))
        self.verification = {
            "status": "PASS_FINAL_PAPER_VERIFICATION",
            "pdf_sha256": digest(self.paper / "main.pdf"),
            "sources": {name: digest(self.paper / name)
                        for name in (*self.sources, "BUILD_RECEIPT.json")},
            "visual_review": self.visual | {"receipt_sha256": digest(self.visual_receipt)},
        }
        self.write_verification()
        for module, name, value in ((verify_paper, "HERE", self.paper),
                                    (package_release, "PAPER", self.paper),
                                    (package_release, "OUTPUT", self.root / "output")):
            patcher = mock.patch.object(module, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_verification(self):
        (self.paper / "PAPER_VERIFICATION.json").write_text(json.dumps(self.verification))

    def assert_packaging_rejected_without_output(self):
        with self.assertRaises(ValueError):
            package_release.package()
        self.assertFalse((self.root / "output").exists())

    def test_automated_verification_does_not_claim_visual_review(self):
        text = ("Query Anchoring Stabilizes Associative Retrieval RECURRENT-UTILITY "
                "27,648 UTILITY 107,820 writer-independent "
                "cross-runtime negative-control mismatch V4 remains historical evidence. ")
        reader = mock.Mock(pages=[mock.Mock(extract_text=lambda: text)] * 12)
        with mock.patch.object(verify_paper, "PdfReader", return_value=reader):
            result = verify_paper.verify()
        self.assertEqual(result["visual_review"]["status"],
                         "NOT_PERFORMED_BY_AUTOMATED_VERIFIER")
        self.assertNotIn("reviewed_at", result["visual_review"])
        self.assert_packaging_rejected_without_output()

    def test_explicit_matching_visual_receipt_is_bound(self):
        result = verify_paper.visual_review_record(self.visual_receipt,
                                                  self.visual["pdf_sha256"])
        self.assertEqual(result["reviewer"], "TEST FIXTURE")
        self.assertEqual(result["reviewed_at"], "2000-01-01T00:00:00Z")
        self.assertEqual(result["receipt_sha256"], digest(self.visual_receipt))

    def test_visual_receipt_for_another_pdf_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            verify_paper.visual_review_record(self.visual_receipt, "0" * 64)

    def test_incomplete_visual_receipt_is_rejected(self):
        for missing in ("status", "reviewer", "reviewed_at"):
            with self.subTest(missing=missing):
                record = self.visual.copy()
                del record[missing]
                self.visual_receipt.write_text(json.dumps(record))
                with self.assertRaises(ValueError):
                    verify_paper.visual_review_record(self.visual_receipt,
                                                      self.visual["pdf_sha256"])

    def test_unchanged_verified_inputs_are_accepted(self):
        self.assertEqual(package_release.require_current_verification(), self.verification)
        self.assertFalse((self.root / "output").exists())

    def test_verified_fixture_packages_expected_files_and_manifest(self):
        """Exercise real archive creation after the gate with synthetic inputs."""
        (self.paper / "README.md").write_text("Synthetic packaging fixture only.\n")
        files = [
            "results/fixture.json",
            "epu_research_system/v5/model.py",
            "epu_research_system/synthetic.py",
            "epu_research_system/configs/synthetic_phase_v5.json",
            "epu_research_system/tests/test_v5.py",
        ]
        for study in ("e6_gpu_r2", "e7_gpu_r1"):
            files.extend(f"{study}/{name}" for name in (
                "PROTOCOL.json", "study.py", "verify_package.py", "verify_results.py",
                "KAGGLE_SUBMISSION_STATUS_20261021.json", "RETAINED_EVIDENCE_VERIFICATION.json",
                "results/kaggle-v1/fixture.json",
            ))
        for name in files:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_text("synthetic fixture\n")
        with mock.patch.multiple(package_release, ROOT=self.root, RUN=self.root / "results",
                                 E6=self.root / "e6_gpu_r2", E7=self.root / "e7_gpu_r1"):
            manifest = package_release.package()
        self.assertEqual(manifest["status"], "PASS_RELEASE_PACKAGING")
        self.assertEqual(len(manifest["artifacts"]), 3)
        for relative, record in manifest["artifacts"].items():
            path = self.root / relative
            self.assertEqual(record["sha256"], digest(path))
            self.assertEqual(record["bytes"], path.stat().st_size)
        with tarfile.open(self.root / "output/arxiv/epu-query-anchoring-v5-arxiv-source.tar.gz") as archive:
            self.assertEqual(archive.extractfile("main.tex").read(), (self.paper / "main.tex").read_bytes())
        with tarfile.open(self.root / "output/evidence/epu-v5-full-evidence.tar.gz") as archive:
            self.assertIn("epu_research_system/tests/test_v5.py", archive.getnames())
            self.assertIn("runs/epu-synthetic-phase-v5/fixture.json", archive.getnames())

    def test_changed_pdf_is_rejected_before_packaging(self):
        (self.paper / "main.pdf").write_bytes(b"changed after verification")
        self.assert_packaging_rejected_without_output()

    def test_changed_sources_are_rejected_before_packaging(self):
        for name in (*self.sources, "BUILD_RECEIPT.json"):
            with self.subTest(path=name):
                path = self.paper / name
                original = path.read_bytes()
                path.write_bytes(original + b"changed")
                self.assert_packaging_rejected_without_output()
                path.write_bytes(original)

    def test_changed_generated_assets_are_rejected_before_packaging(self):
        for name in self.assets:
            with self.subTest(path=name):
                path = self.paper / name
                original = path.read_bytes()
                path.write_bytes(original + b"changed")
                self.assert_packaging_rejected_without_output()
                path.write_bytes(original)

    def test_missing_source_hash_is_rejected(self):
        del self.verification["sources"]["main.tex"]
        self.write_verification()
        self.assert_packaging_rejected_without_output()

    def assert_verification_and_packaging_reject_inputs(self, message):
        before = (self.paper / "PAPER_VERIFICATION.json").read_bytes()
        with self.assertRaisesRegex(ValueError, message):
            verify_paper.verify()
        self.assertEqual((self.paper / "PAPER_VERIFICATION.json").read_bytes(), before)
        with self.assertRaisesRegex(ValueError, message):
            package_release.package()
        self.assertFalse((self.root / "output").exists())

    def test_changed_build_inputs_are_rejected_by_verifier_and_packager(self):
        for name, path in self.inputs.items():
            with self.subTest(input=name):
                original = path.read_bytes()
                path.write_bytes(original + b"changed after build")
                self.assert_verification_and_packaging_reject_inputs(f"input changed.*{name}")
                path.write_bytes(original)

    def test_missing_build_input_hash_is_rejected_by_verifier_and_packager(self):
        path = self.paper / "BUILD_RECEIPT.json"
        build = json.loads(path.read_text())
        del build["inputs"]["e6_retained_verification"]
        path.write_text(json.dumps(build))
        self.verification["sources"]["BUILD_RECEIPT.json"] = digest(path)
        self.write_verification()
        self.assert_verification_and_packaging_reject_inputs("input hash set")

    def test_unexpected_build_input_hash_is_rejected_by_verifier_and_packager(self):
        path = self.paper / "BUILD_RECEIPT.json"
        build = json.loads(path.read_text())
        build["inputs"]["unexpected"] = "0" * 64
        path.write_text(json.dumps(build))
        self.verification["sources"]["BUILD_RECEIPT.json"] = digest(path)
        self.write_verification()
        self.assert_verification_and_packaging_reject_inputs("input hash set")

    def test_missing_asset_hash_is_rejected(self):
        path = self.paper / "BUILD_RECEIPT.json"
        build = json.loads(path.read_text())
        del build["outputs"]["generated/v5_accuracy.pdf"]
        path.write_text(json.dumps(build))
        self.verification["sources"]["BUILD_RECEIPT.json"] = digest(path)
        self.write_verification()
        self.assert_packaging_rejected_without_output()

    def test_legacy_unbound_visual_pass_is_rejected(self):
        self.verification["visual_review"] = "PASS_12_RENDERED_PAGES_2026-10-22"
        self.write_verification()
        self.assert_packaging_rejected_without_output()

    def test_visual_receipt_hash_mismatch_is_rejected(self):
        self.verification["visual_review"]["pdf_sha256"] = "0" * 64
        self.write_verification()
        self.assert_packaging_rejected_without_output()


if __name__ == "__main__":
    unittest.main()
