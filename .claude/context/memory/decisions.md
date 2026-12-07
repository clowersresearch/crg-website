# Decisions

- 2026-12-06 Layout: storyboard option A (crimson top bar, conventional section order: research, software, publications, join). Chosen by Brian.
- 2026-12-06 Framework: Quarto website, deployed with GitHub Pages through Actions. One folder per entry, header fields as the single source of truth.
- 2026-12-06 Publication source: Brian's ORCID record (0000-0002-5809-9379). Google Scholar ruled out: no API and robots rules block automated access. New DOIs arrive as a pull request for review, never straight to main.
- 2026-12-06 Repository home: a group GitHub organization, so student access can be granted and removed without touching a personal account.
- 2026-12-06 Photos: attached in issue forms. If the download fails, the intake workflow comments on the pull request asking for the file. No silent skip.
- 2026-12-06 GitHub repository statistics (stars, last push, language) are fetched in the visitor's browser from the public GitHub API, not at build time. Reason: Quarto listing templates cannot read build-time JSON without extra plumbing, and client-side data is always current. On failure the card says the data is unavailable.
- 2026-12-06 Fonts: system sans-serif stack, no web font download. WSU's wordmark typeface is not licensed for general web use from this repo, and system fonts keep the site self-contained.
- 2026-12-06 The WSU logo is not drawn or recreated here. The official horizontal lockup file must be downloaded from brand.wsu.edu and placed in assets/wsu/.
- 2026-12-06 Intake workflows only act on issues opened by repository members or collaborators, so a public repo cannot be used to generate pull requests by outsiders.
- 2026-12-06 Website copy is plain description of research, methods and people. No slogan-style clauses and no startup or pitch framing.
- 2026-12-07 GitHub organization name: `clowersresearch` (matches the existing clowersresearch.com domain). Repository: `crg-website`, public, so free-plan GitHub Pages can publish it. Site address until a custom domain is set: https://clowersresearch.github.io/crg-website/
