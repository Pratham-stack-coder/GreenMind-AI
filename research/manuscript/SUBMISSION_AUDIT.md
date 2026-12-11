# GreenMind-AI submission audit

**Audit date:** 11 December 2026

**Working branch:** [`pratham/research-reproducibility`](https://github.com/Pratham-stack-coder/GreenMind-AI/tree/pratham/research-reproducibility) (public). The manuscript pins the evaluated code and results to commit [`ed08ae907ceb48b11ad08b744681672779785967`](https://github.com/Pratham-stack-coder/GreenMind-AI/tree/ed08ae907ceb48b11ad08b744681672779785967).
**Decision:** improved research draft, not yet ready for direct journal submission.

## Evidence the manuscript can support

- The code audit, corrected chronological split, aligned baselines, synthetic sensitivity analysis, and Azure trace evaluation are described with explicit limits.
- The external result is limited to one-hour VM request-arrival counts on one logical Azure zone and one contiguous holdout: 268 forecasts, with gradient boosting MAE 555.89 versus 612.99 for origin persistence.
- The Azure trace does not measure runtime utilization, billing, energy, emissions, or geographic region. The paper correctly does not turn this trace into cost/carbon validation or multi-cloud generalization evidence.
- The five GreenMind forecast heads remain synthetic evaluation only. The carbon measure is an assumed synthetic proxy, not metered or provider-reported emissions.

## Corrections made in this audit

- Removed an unnecessary forced page break in the Introduction.
- Removed unused shell assignments from the reproduction listing.
- Updated the data/code statement to point to an immutable Git commit containing the evaluated code and results.
- Kept the generative-AI disclosure accurate and removed the internal reminder about checking venue policy from the manuscript text.
- Updated the author names and omitted the institutional affiliation at the authors' request; confirm approved affiliation details if the target journal requires them. Verified four directly relevant cloud provisioning, resource allocation, VM placement, and orchestration references, and left out the supplied 6G overview and optical-network digital-twin paper because they do not closely support this study. Retained the existing trace and forecast-evaluation references because no target venue or reference/page limit has been selected.
- Rebuilt the PDF and Word versions from the same manuscript source after those changes.

## Submission blockers and author confirmations

1. Create a DOI-backed archive for the exact final manuscript-and-code package if the selected journal requires a persistent research-object citation beyond the pinned Git commit.
2. Confirm the corresponding author's institutional email and author order/affiliations.
3. Obtain author-approved statements for contributions, funding, competing interests, ethics/consent (as applicable), acknowledgments, and any required data-use declarations. No such facts were invented in the draft.
4. Select one journal, apply its current template and declarations, and verify its current Scopus source status and required quartile metric/category.
5. Have all authors verify the repository changes, dataset provenance/license, reported numerical results, references, and final manuscript.
6. Expand the scientific evidence for a stronger Q2 submission: evaluate more independent workload traces, add stronger forecasting baselines and a tuning protocol, report per-period/per-workload behavior, and make the paper's generalizable contribution clearer. The current single-trace case study is candid but narrow.

## Journal shortlist after the audit

Quartiles were checked on 10 December 2026. SCImago/SJR data are the 2025 ranking; CiteScore figures below use the 2025 CiteScore release (June 2026) as reproduced by current public journal-metrics pages. CiteScore quartiles vary by Scopus subject category.

| Journal | Fit and current ranking | Recommendation |
|---|---|---|
| [Software: Practice and Experience](https://onlinelibrary.wiley.com/journal/10.1002/%28ISSN%291097-024X/homepage/ProductInformation.html) | Its official scope includes cloud/distributed systems, completed software projects, and experience reports. It is **Q2 in Software (2025 SJR)** but **Q1 in Software by CiteScore 2025 (81st percentile)**. | Best scope fit if the paper is reframed as a reusable software-practice/reproducibility contribution. Choose it only if Q1 is acceptable or the requirement specifically uses SJR; the current one-project, one-trace evidence still needs strengthening. |
| [Journal of Supercomputing](https://link.springer.com/journal/11227) | Latest visible Scopus category data report **Q2 in Hardware and Architecture (63/245; 74th percentile), Information Systems (134/519; 74th), and Software (137/503; 72nd)**; Theoretical Computer Science is Q1. SCImago also reports Q2 in its 2025 categories. | Clearest verified Q2-by-CiteScore option among this shortlist in the Software/Information Systems categories. Scope centers on advanced computing systems, algorithms, and performance, so the paper needs broader workload/system evaluation and a stronger systems contribution. |
| [Journal of Cloud Computing](https://journalofcloudcomputing.springeropen.com/) | Closest subject fit: cloud applications, systems, and practical cloud research. Latest visible CiteScore data show Q1 (14.7; 96th percentile in Computer Networks and Communications and 94th in Software); SCImago reports Q1 in these categories for 2025. | Strongest scope match, but not a Q2 target in these categories. Consider if Q1 is acceptable and the scientific contribution is strengthened. |

Scopus explains that CiteScore is a four-year citation metric and that CiteScore percentiles are category-specific. Therefore, “Q2 in Scopus” is not a paper-level label; it must be tied to a journal, metric, year, and category. Confirm exact rankings directly in Scopus Sources immediately before choosing a venue. See [Scopus's CiteScore guidance](https://service.elsevier.com/app/answers/detail/a_id/14880/supporthub/scopus/), [Journal of Supercomputing category rankings](https://journalcompass.com/en/journals/journal-of-supercomputing-09208542.html), [Software: Practice and Experience category ranking](https://journalcompass.com/en/journals/software-practice-experience-00380644.html), and [Journal of Cloud Computing's current source metrics](https://journalindexes.com/journal-of-cloud-computing-2192113X/).

## Overall assessment

This version is substantially more reproducible and more careful about what the evidence does and does not show. It is **not submission-ready today** because author declarations and the corresponding email are missing, and no journal template has been applied. A Q2 label alone will not solve the paper's main publication risk: the contribution and real-world validation are still narrow. No journal acceptance or error/flag-free outcome can be guaranteed.
