# Paper release integrity: 3 December 2026

## Problem and correction

PR #13 at `243762416b83892d43e308f82237c1b77b345423` contains the V5 paper
tooling. Its verifier always wrote a dated rendered-page PASS despite performing
only automated PDF checks. Its packager trusted the verification status without
checking whether the PDF, declared sources, or generated assets had since changed.

The verifier now records that visual review was not performed unless supplied
with an explicit reviewer, review time, and attestation for the exact PDF hash.
The packager checks current PDF, complete declared source, and complete generated
asset identities before creating output. Both verifier and packager validate the
complete six-input set already declared by the asset builder: manifest, aggregate,
hypotheses, audit and retained E6/E7 verification receipts. Old unbound visual PASS
strings fail this gate. The claim matrix's C1 test path now matches its evidence
archive member.

## Validation

From `research/query_anchor_v5`:

```sh
python3 -B -m unittest discover -s paper -p test_release_integrity.py -v
python3 -B -m unittest discover -s epu_research_system/tests -p test_v5.py -v
```

All **16 release-integrity tests** and **3 existing V5 tests** passed. Coverage
includes missing/mismatched visual attestations, changed PDF/source/assets,
incomplete hash sets, rejection before output creation, changing each declared
evidence input, missing/extra input keys, and a successful complete
synthetic package with checked archive contents and manifest hashes. The V5 CI
workflow now runs the new suite with `pypdf==6.21.4`. AST and whitespace checks pass.

The actual asset builder and Tectonic compilation also passed in an isolated
working copy using the retained source inputs. All 12 rendered pages were
inspected. The plot's original labels shrank below 4 pt in the manuscript; its
generator now uses fonts that render at 7.83 pt. The final figure was re-inspected,
and the other 11 rendered pages were pixel-identical to the inspected versions.
No clipping, overlaps, or missing glyphs were found. The exact-PDF attestation
identifies the reviewer as an AI assistant and records the scope as visual layout.

The new verifier and packager accepted this locally reviewed PDF. All three
output hashes/sizes and the C1 archive path were checked. The local PDF hash is
`0759be1e23989cf74195b9d59a058dd8b161d6ff262a51a3abe28c72ddd79927`.
The source hashes, artifact hashes and detailed scope are recorded in
`research/RELEASE_INTEGRITY_20261203.json`.

Independent source review reproduced a gap in the first repair: appending a
newline to the E6 verification receipt still allowed packaging because only
the builder's outputs were checked. The shared standard-library-only
`build_integrity.py` now checks all six existing input hashes in both entry
points. New regressions reject every input mutation and missing/extra input
sets. The actual reviewed PDF is unchanged; verification and packaging passed
again with the stronger gate and its original exact-PDF visual attestation.

## Boundaries

This is a stacked code repair targeting the existing PR #13 branch. The dated
repository artifact receipts and archives remain historical; the reviewer build
was generated separately and is not a new public release. No study, raw record,
frozen protocol, manuscript prose, or scientific outcome was changed. No GPU
campaign, independent scientific reproduction, author approval or submission
occurred. PR #13 integration and its scientific release decisions remain open.

The gate validates the declared paper boundary. It does not independently
re-audit every raw evidence archive member. Future rebuilds require their own
matching visual attestation; this review does not automatically approve them.

## Hosted verification and review-branch integration

The unchanged repair head `2e5bb653fae5369f6172ad9e524beed5819585d5`
passed [Reference smoke](https://github.com/THE-BU1LD/EPU/actions/runs/47093450742):
48 reference tests, both retained golden checks, and real Icarus parity for all
eight retained steps. The workflow explicitly checked out and asserted that head.
[V5 verification](https://github.com/THE-BU1LD/EPU/actions/runs/47093450720)
passed the 3 V5 and 16 release-integrity tests. It checked out synthetic merge
`f1f8c1fb7afbdd5c2a53ee8afdc272012a2cd30b`; the merge tree was independently
verified to equal the reviewed head tree `240d4fd5f436ff02259c94ec8642cabe0ac4ae53`.

Independent agent review inspected all ten changed files and verified every one
of the 166 local file blobs against GitHub. There are no deleted files and the
other 156 prior files are unchanged. No blocking defect was found within this
repair's declared scope. This is engineering review, not author approval or
scientific peer review; no tests or scientific studies were rerun for the review.

[PR14](https://github.com/THE-BU1LD/EPU/pull/14) was merged into the existing
PR13 review branch at `8a3536e449512a2d0600122f3a63b401b0a1b7f1`.
The resulting tree exactly equals the reviewed/tested tree. PR13 remains open,
and main remains `d4ec3647a203b6c7dc38df80381c908b8db43269`. The preceding
draft-status statements are historical; they are superseded only for this
engineering integration. Main integration, manuscript approval and external
release/submission remain open. The detailed hosted identities and log excerpts
are appended to the existing JSON record.
