# GreenMind-AI manuscript package

This is a general article-style reproducibility case study; it is not formatted for a selected journal or conference. The current author order is Vipin Kumar Jaiswal (corresponding author), Sunil Kumar Vishwakarma, Pratham Gupta, Rahul Jaiswal, and Raunit Bakshi. The institutional affiliation is omitted at the authors' request and must be confirmed before submission if the selected journal requires it.

An editable Word copy is included at the manuscript root. Its 17 numbered references follow the citation order in the LaTeX source.

The paper reports two distinct evidence tracks: a corrected five-target synthetic evaluation and one public Azure VM request-arrival evaluation. The Azure trace does not provide measured utilization, billing, energy, emissions, or a geographic region; it does not validate GreenMind-AI's original five forecast heads or multi-cloud cost/carbon claims. See [EXPERIMENT_PROTOCOL.md](EXPERIMENT_PROTOCOL.md), [DELIVERY_STATUS.md](DELIVERY_STATUS.md), [SUBMISSION_AUDIT.md](SUBMISSION_AUDIT.md), and `../realworld/azure_packing/` for methods, readiness findings, venue fit, and artifacts.

Build the PDF from this directory with `tectonic -o build main.tex`. The source uses `references.bib`; venue-specific formatting, author verification, and the venue's AI-disclosure policy remain to be checked before submission.
