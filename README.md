# Spare Edge
An independent exact graph-sampling study inspired by Andrew McGregor's *Matchings via Random Greedy Independent Set: A Simpler Algorithm and Analysis*, arXiv2608.11163v1.

Collision-aware allocation gains an average 0.8125 percentage points over uniform donor allocation on all 1,023 nonempty labeled five-vertex graphs; it is worse on 30 graphs. Three extra-request methods use the same request budget. This is a tiny exact cohort, not a new theorem or dynamic graph stream implementation.

- [Application](https://harsh23kashyap.github.io/spare-edge/)
- [Counterexample147](https://harsh23kashyap.github.io/spare-edge/?case=147&method=collision&outcome=5#desk)
- [Findings](FINDINGS.md),[protocol](PROTOCOL.md),[source reading](docs/SOURCE_LEDGER.md),[QA](QA.md).

Python 3.11+ standard library only. Run `python3 study/run.py --output results/reproduced`, then `python3 study/check.py results/reproduced`. Scientific JSON under results/original must match byte-for-byte; runtime/independent timing reports are environment-specific. Source PDF and renders are not distributed. Site is static: serve with `python3 -m http.server 8000 --directory site`. Saved results replay, no model or inference service.

The original prospective seal commit precedes implementation and scoring. The manifest hashes the reviewed public files except itself. It is not a signature or external scientific approval. Contact and MS eligibility are separate from this study; no opening or endorsement implied.
