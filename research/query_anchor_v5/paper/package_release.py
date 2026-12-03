"""Create stable PDF, arXiv-source, and full-evidence release artifacts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import tarfile

from build_integrity import require_current_build_inputs


PAPER = Path(__file__).resolve().parent
ROOT = PAPER.parents[1] if PAPER.parent.name == "epu_research_system" else PAPER.parent
OUTPUT = ROOT / "output"
RUN = ROOT / "runs" / "epu-synthetic-phase-v5" if PAPER.parent.name == "epu_research_system" else ROOT / "results"
STUDIES = ROOT / "epu_research_system" if PAPER.parent.name == "epu_research_system" else ROOT
E6 = STUDIES / "e6_gpu_r2"
E7 = STUDIES / "e7_gpu_r1"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def add_tree(archive, root, arc_prefix):
    for path in sorted(root.rglob("*")):
        if path.is_file():
            archive.add(path, arcname=str(Path(arc_prefix) / path.relative_to(root)))


def require_current_verification():
    """Reject stale verification before creating any release output."""
    verification = json.loads((PAPER / "PAPER_VERIFICATION.json").read_text())
    if verification.get("status") != "PASS_FINAL_PAPER_VERIFICATION":
        raise ValueError("verified manuscript required")
    pdf_sha256 = digest(PAPER / "main.pdf")
    if verification.get("pdf_sha256") != pdf_sha256:
        raise ValueError("manuscript PDF changed after verification")
    sources = verification.get("sources", {})
    expected_sources = {"main.tex", "references.bib", "arxiv.sty", "BUILD_RECEIPT.json",
                        "CLAIM_EVIDENCE_MATRIX.csv", "FLAW_REGISTER.md"}
    if set(sources) != expected_sources:
        raise ValueError("verification source hash set is incomplete or unexpected")
    for relative, expected in sources.items():
        if digest(PAPER / relative) != expected:
            raise ValueError(f"paper source changed after verification: {relative}")
    receipt = json.loads((PAPER / "BUILD_RECEIPT.json").read_text())
    if receipt.get("status") != "PASS_PAPER_ASSET_BUILD":
        raise ValueError("paper asset build has not passed")
    require_current_build_inputs(PAPER, receipt)
    outputs = receipt.get("outputs", {})
    expected_outputs = {"generated/v5_results.tex", "generated/v5_hypotheses.tex",
                        "generated/v5_accuracy.pdf", "generated/real_hypotheses.tex",
                        "generated/real_accuracy.tex", "CLAIM_EVIDENCE_MATRIX.csv"}
    if set(outputs) != expected_outputs:
        raise ValueError("paper asset hash set is incomplete or unexpected")
    for relative, expected in outputs.items():
        if digest(PAPER / relative) != expected:
            raise ValueError(f"paper asset changed after verification: {relative}")
    visual_review = verification.get("visual_review")
    if (not isinstance(visual_review, dict)
            or visual_review.get("status") != "PASS_VISUAL_REVIEW"
            or visual_review.get("pdf_sha256") != pdf_sha256
            or any(not isinstance(visual_review.get(key), str) or not visual_review[key].strip()
                   for key in ("reviewer", "reviewed_at", "receipt_sha256"))):
        raise ValueError("current PDF lacks an explicit hash-bound visual-review receipt")
    return verification


def package():
    require_current_verification()
    pdf_dir, arxiv_dir, evidence_dir = OUTPUT / "pdf", OUTPUT / "arxiv", OUTPUT / "evidence"
    for directory in (pdf_dir, arxiv_dir, evidence_dir):
        directory.mkdir(parents=True, exist_ok=True)
    pdf = pdf_dir / "EPU_Query_Anchoring_V5_2026-10-20.pdf"
    shutil.copy2(PAPER / "main.pdf", pdf)
    arxiv = arxiv_dir / "epu-query-anchoring-v5-arxiv-source.tar.gz"
    with tarfile.open(arxiv, "w:gz") as archive:
        for relative in (
            "main.tex", "references.bib", "arxiv.sty", "generated/v5_results.tex",
            "generated/v5_hypotheses.tex", "generated/v5_accuracy.pdf",
            "generated/real_hypotheses.tex", "generated/real_accuracy.tex",
            "CLAIM_EVIDENCE_MATRIX.csv", "FLAW_REGISTER.md", "BUILD_RECEIPT.json",
            "PAPER_VERIFICATION.json", "README.md",
        ):
            archive.add(PAPER / relative, arcname=relative)
    evidence = evidence_dir / "epu-v5-full-evidence.tar.gz"
    with tarfile.open(evidence, "w:gz") as archive:
        add_tree(archive, RUN, "runs/epu-synthetic-phase-v5")
        add_tree(archive, ROOT / "epu_research_system" / "v5", "epu_research_system/v5")
        archive.add(ROOT / "epu_research_system" / "synthetic.py", arcname="epu_research_system/synthetic.py")
        archive.add(ROOT / "epu_research_system" / "configs" / "synthetic_phase_v5.json", arcname="epu_research_system/configs/synthetic_phase_v5.json")
        archive.add(ROOT / "epu_research_system" / "tests" / "test_v5.py", arcname="epu_research_system/tests/test_v5.py")
        for study_root, prefix in ((E6, "epu_research_system/e6_gpu_r2"), (E7, "epu_research_system/e7_gpu_r1")):
            for relative in (
                "PROTOCOL.json", "study.py", "verify_package.py", "verify_results.py",
                "KAGGLE_SUBMISSION_STATUS_20261021.json", "RETAINED_EVIDENCE_VERIFICATION.json",
            ):
                archive.add(study_root / relative, arcname=f"{prefix}/{relative}")
            add_tree(archive, study_root / "results" / "kaggle-v1", f"{prefix}/results/kaggle-v1")
    artifacts = (pdf, arxiv, evidence)
    manifest = {
        "status": "PASS_RELEASE_PACKAGING",
        "artifacts": {str(path.relative_to(ROOT)): {"sha256": digest(path), "bytes": path.stat().st_size} for path in artifacts},
        "paper_verification_sha256": digest(PAPER / "PAPER_VERIFICATION.json"),
        "scientific_disposition": "NEGATIVE_CLASSIFICATION_UTILITY_WITH_POSITIVE_DISPLACEMENT_EFFECT",
        "real_data_status": "E6_EXPLORATORY_AND_E7_WRITER_INDEPENDENT_VERIFIED",
    }
    (OUTPUT / "RELEASE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


if __name__ == "__main__":
    print(json.dumps(package(), sort_keys=True))
