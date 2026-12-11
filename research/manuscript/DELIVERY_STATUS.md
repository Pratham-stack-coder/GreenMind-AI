# GreenMind-AI research package status

## Manuscript

**Title:** Evidence Boundaries in a Multi-Cloud Cost and Carbon Forecasting Prototype: A Reproducibility and Trace-Evaluation Case Study

The manuscript is a general article-style draft, not yet formatted for a selected journal or conference. The author order is Vipin Kumar Jaiswal (corresponding author), Sunil Kumar Vishwakarma, Pratham Gupta, Rahul Jaiswal, and Raunit Bakshi. Venue-specific formatting, anonymization, and disclosure requirements remain to be checked.

The institutional affiliation is omitted at the authors' request. Confirm the authors' approved affiliation details before submission if the journal requires them.

## Evidence completed

- Synthetic seed-42 evaluation: 4,600 training rows, 1,152 test rows, and four purged forecast origins.
- Ten synthetic generator seeds (0--9): per-target means and sample standard deviations are reported as sensitivity to generated noise only.
- Azure Trace for Packing 2020, revision 1: official CC BY 4.0 release, one logical zone, 14 days, 5,559,800 request rows. The adapter validates schema and archive checksum and records provenance, coverage, split, software, source hashes, metrics, and output hashes.
- Azure task: 60-minute VM request-arrival count forecast, 1,068 training origins and 268 held-out forecasts. Gradient boosting MAE was 555.89 requests per 15-minute bin versus 612.99 for origin persistence in the single held-out period.
- The Azure trace does not supply measured utilization, billing, energy, emissions, or a geographic region. The external result does not validate the five original GreenMind-AI target heads or multi-cloud cost/carbon claims.
- Focused backend checks: `tests/test_ml.py` and `tests/test_copilot.py`, 14 passed.
- Frontend production build: passed. Vite reported a large-bundle advisory; `npm ci` also reported six dependency advisories. An automatic audit remediation attempt could not reach the registry advisory endpoint; no major dependency upgrades were applied.
- Manuscript PDF built with Tectonic and visually inspected (11 pages); editable Word copy rendered and visually inspected (8 pages).

## Limits and remaining author review

- The complete backend test suite, live cloud APIs/actions, billing reconciliation, energy measurement, user study, and recommendation outcomes were not evaluated.
- The Azure test uses one contiguous holdout from one logical zone; it does not establish cross-workload or cross-region generalization, and no significance test is claimed.
- The corrective branch is published on [GitHub](https://github.com/Pratham-stack-coder/GreenMind-AI/tree/pratham/research-reproducibility). The manuscript pins the evaluated code and results to [commit `ed08ae907ceb48b11ad08b744681672779785967`](https://github.com/Pratham-stack-coder/GreenMind-AI/tree/ed08ae907ceb48b11ad08b744681672779785967); create a DOI-backed archive if the selected journal requires it.
- All authors should verify author order, affiliations, citations, implementation, results, and claims. Select a venue and apply its formatting, anonymity, ethics, and AI-disclosure policy.
- The corresponding author's institutional email is not in the manuscript. Confirm the correct address, author-contribution statement, funding, competing interests, ethics/consent status, and acknowledgments with the authors; do not infer or invent these declarations.
- The manuscript is not ready for direct submission until the exact code/artifact revision is archived, the target journal is selected, journal-specific formatting and required declarations are completed, and all authors approve the final text and results.
- The truthful generative-AI disclosure is retained in concise manuscript wording. Confirm any venue-specific formatting against the selected journal's policy.

## Journal fit reviewed 10 December 2026

- Closest topical fit identified: *Journal of Cloud Computing*. Its scope includes cloud systems, applications, and practical cloud research; SCImago lists it as Q1 in its 2025 Computer Networks and Communications and Software categories, so it is not a Q2-ranked target in those categories.
- *Software: Practice and Experience* is Q2 in Software by SCImago 2025 SJR, but its 2025 CiteScore percentile is Q1 in Software (81st percentile). It explicitly includes cloud/distributed systems and experience reports; strong software-practice fit, but the contribution and public artifacts need strengthening.
- *Journal of Supercomputing* is a verified Q2 in Software, Information Systems, and Hardware and Architecture in the latest visible Scopus CiteScore category rankings (June 2026 release); Theoretical Computer Science is Q1. Its advanced systems/performance focus is a weaker fit unless the evaluation expands beyond one trace.
- *Journal of Cloud Computing* is the closest subject fit but Q1 in its cloud/software categories (2025 SJR; current CiteScore sources also show Q1), not a Q2 target in those categories.
- Quartile depends on metric, subject category, and year; verify the requirement's exact basis directly in Scopus Sources before submission.
