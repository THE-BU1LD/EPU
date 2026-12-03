# EPU manuscript build

This manuscript is a complete negative efficacy report covering the corrected
V5 synthetic study, the verified E6 R2 GPU study, and the verified E7 official
writer-independent partition study. It does not claim state-of-the-art
performance, unrestricted generalization, or independent reproduction.

The local `arxiv.sty` is adapted from the user's existing Navier-Stokes style
shim at SHA-256 `88526db365f082e0bf591ef75a9bb0fcc8c0ace5dac15380235259b66ca12593`.
The project title/date header was changed for EPU.

Build from this directory after the V5 audit exists:

```sh
python3 build_assets.py
tectonic main.tex
```

`BUILD_RECEIPT.json` binds generated tables, the plotted PDF, the claim matrix,
the audited V5 inputs, and the E6/E7 retained verification receipts. The
compiled `main.pdf` must be rendered and visually inspected before delivery.

The claim matrix uses paths inside `output/evidence/epu-v5-full-evidence.tar.gz`.
In the repository, synthetic `runs/epu-synthetic-phase-v5/` evidence is under
`research/query_anchor_v5/results/`; the archived `epu_research_system/e6_gpu_r2/`
and `epu_research_system/e7_gpu_r1/` trees are the repository's sibling study
directories under `research/query_anchor_v5/`.

`verify_paper.py` performs automated checks and does not perform visual review.
To retain an actual review, pass `--visual-review-receipt` with a JSON record
containing `status` equal to `PASS_VISUAL_REVIEW`, the reviewed file's exact
`pdf_sha256`, the actual `reviewer`, and `reviewed_at` timestamp. Without that
receipt the automated result explicitly records that no visual review was
performed. `package_release.py` requires the matching review receipt and rejects
PDF, source, or generated-asset changes made after verification. Both checks also
require the complete six-input set in `BUILD_RECEIPT.json` and compare its hashes
with the current manifest, aggregate, hypotheses, audit and E6/E7 verification
receipts. Changed evidence cannot be paired with an unchanged reviewed PDF.

After changing the generator or manuscript, rebuild assets, compile the PDF,
render and review that PDF, run the verifier with its actual review receipt,
and regenerate release artifacts. The existing dated verification records and
archives describe their original files; source edits do not update those records
or establish a new visual review.

Run the release-integrity regressions from `research/query_anchor_v5` with
`python3 -m unittest discover -s paper -p test_release_integrity.py -v`.
They require `pypdf` (CI pins version 6.21.4) and use synthetic temporary files;
they do not run studies or approve a real manuscript.
