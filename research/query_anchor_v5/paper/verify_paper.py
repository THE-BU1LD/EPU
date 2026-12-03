"""Verify the compiled EPU manuscript and bind its final evidence inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from pypdf import PdfReader

from build_integrity import require_current_build_inputs


HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def visual_review_record(receipt_path, pdf_sha256):
    """Accept an explicit review attestation; automated PDF checks cannot create one."""
    if receipt_path is None:
        return {"status": "NOT_PERFORMED_BY_AUTOMATED_VERIFIER", "pdf_sha256": pdf_sha256}
    receipt_path = Path(receipt_path)
    record = json.loads(receipt_path.read_text())
    if not isinstance(record, dict) or record.get("status") != "PASS_VISUAL_REVIEW":
        raise ValueError("explicit passing visual-review receipt required")
    if record.get("pdf_sha256") != pdf_sha256:
        raise ValueError("visual-review receipt does not match the current PDF")
    for key in ("reviewer", "reviewed_at"):
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"visual-review receipt missing {key}")
    return {key: record[key] for key in ("status", "pdf_sha256", "reviewer", "reviewed_at")} | {
        "receipt_sha256": digest(receipt_path)
    }


def verify(visual_review_receipt=None):
    receipt = json.loads((HERE / "BUILD_RECEIPT.json").read_text())
    if receipt.get("status") != "PASS_PAPER_ASSET_BUILD":
        raise ValueError("paper asset build has not passed")
    require_current_build_inputs(HERE, receipt)
    for relative, expected in receipt["outputs"].items():
        if digest(HERE / relative) != expected:
            raise ValueError(f"paper asset changed: {relative}")
    reader = PdfReader(HERE / "main.pdf")
    if not 11 <= len(reader.pages) <= 14:
        raise ValueError(f"unexpected page count: {len(reader.pages)}")
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    if any(len(page) < 100 for page in pages):
        raise ValueError("blank or nearly blank manuscript page")
    text = "\n".join(pages)
    normalized = " ".join(text.replace("-\n", "").split()).lower()
    required = (
        "Query Anchoring Stabilizes Associative Retrieval",
        "RECURRENT-UTILITY",
        "27,648",
        "UTILITY",
        "107,820",
        "writer-independent",
        "cross-runtime negative-control mismatch",
        "V4 remains historical evidence",
    )
    missing = [phrase for phrase in required if phrase.lower() not in normalized]
    if missing:
        raise ValueError(f"required manuscript evidence missing: {missing}")
    if "�" in text:
        raise ValueError("replacement character found in extracted PDF text")
    pdf_sha256 = digest(HERE / "main.pdf")
    result = {
        "status": "PASS_FINAL_PAPER_VERIFICATION",
        "pages": len(reader.pages),
        "nonempty_pages": len(pages),
        "pdf_sha256": pdf_sha256,
        "sources": {name: digest(HERE / name) for name in ("main.tex", "references.bib", "arxiv.sty", "BUILD_RECEIPT.json", "CLAIM_EVIDENCE_MATRIX.csv", "FLAW_REGISTER.md")},
        "required_phrases_verified": list(required),
        "visual_review": visual_review_record(visual_review_receipt, pdf_sha256),
        "claim_boundary": "Negative efficacy result from source-bound synthetic, exploratory real-data, and writer-independent partition studies; no SOTA, unrestricted generalization, or independent reproduction claim.",
    }
    (HERE / "PAPER_VERIFICATION.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visual-review-receipt", type=Path,
                        help="JSON attestation from an actual visual review of this exact PDF")
    args = parser.parse_args()
    print(json.dumps(verify(args.visual_review_receipt), sort_keys=True))
