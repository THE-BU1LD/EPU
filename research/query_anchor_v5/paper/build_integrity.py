"""Validate the evidence inputs already declared by the paper asset builder."""
from __future__ import annotations

import hashlib
from pathlib import Path


def build_input_paths(paper):
    paper = Path(paper)
    if paper.parent.name == "epu_research_system":
        root = paper.parents[1]
        run = root / "runs" / "epu-synthetic-phase-v5"
        studies = root / "epu_research_system"
    else:
        root = paper.parent
        run = root / "results"
        studies = root
    audit = run / "audit" / "ADVERSARIAL_AUDIT.json"
    if not audit.exists():
        audit = run / "ADVERSARIAL_AUDIT.json"
    return {
        "manifest": run / "MANIFEST.json",
        "aggregate": run / "AGGREGATE.json",
        "hypotheses": run / "HYPOTHESES.json",
        "audit": audit,
        "e6_retained_verification": studies / "e6_gpu_r2" / "RETAINED_EVIDENCE_VERIFICATION.json",
        "e7_retained_verification": studies / "e7_gpu_r1" / "RETAINED_EVIDENCE_VERIFICATION.json",
    }


def require_current_build_inputs(paper, receipt):
    """Reject missing, extra or stale declared inputs without replaying studies."""
    paths = build_input_paths(paper)
    inputs = receipt.get("inputs")
    if not isinstance(inputs, dict) or set(inputs) != set(paths):
        raise ValueError("paper build input hash set is incomplete or unexpected")
    for name, path in paths.items():
        try:
            current = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as exc:
            raise ValueError(f"paper build input is unavailable: {name}") from exc
        if inputs[name] != current:
            raise ValueError(f"paper build input changed after asset generation: {name}")
