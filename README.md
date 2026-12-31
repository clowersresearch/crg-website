# Clowers Research Group website

Source for the group website. Built with [Quarto](https://quarto.org) and published with GitHub Pages. Every page is a text file with a short header, every change goes through a pull request, and scheduled checks open issues when something needs attention.

Group members keeping the site up to date: read `MAINTAINING.md`, a step-by-step guide to every form. Read `ENGINEERING.md` before changing code or workflows.

## One-time setup

Steps 1 to 4 can only be done in the GitHub web interface.

1. **Create the repository.** In the `clowersresearch` organization, create an empty **public** repository named `crg-website` (no README, no license, no .gitignore). GitHub Pages on the free plan publishes only from public repositories. Push this folder to it:
   ```
   git remote add origin https://github.com/clowersresearch/crg-website.git
   git push -u origin main
   ```
2. **Organization name.** Already set to `clowersresearch` in `config/site.yml` and `_quarto.yml`. If the repository gets a different name, change `github_repo` in `config/site.yml` and the two URLs at the top of `_quarto.yml`.
3. **Turn on Pages and Actions permissions.**
   - Settings › Pages › Source: **GitHub Actions**.
   - Settings › Actions › General › Workflow permissions: **Read and write**, and tick **Allow GitHub Actions to create and approve pull requests**.
4. **Protect `main`.** Settings › Branches › Add rule for `main`: require a pull request, require one approval, and require the status check **Site / build**. Only people allowed to approve can publish.
5. **Create the labels.** Actions tab › **Create labels** › Run workflow.
6. **Add the WSU logo.** Download the official horizontal lockup (white version, for the crimson bar) from brand.wsu.edu. Save it in `assets/wsu/`, then add under `website: navbar:` in `_quarto.yml`:
   ```yaml
   logo: assets/wsu/<file name>
   logo-alt: "Washington State University"
   ```
   Keep it at least 150 px wide and do not edit the file. Brand rules: <https://brand.wsu.edu/logos/>.
7. **Optional: `BOT_TOKEN` secret.** Pull requests opened by workflows with the default token do not start other workflows, so their build check does not run until someone closes and reopens the pull request. To avoid that, create a fine-grained personal access token limited to this repository with *Contents* and *Pull requests* read/write, and save it as the repository secret `BOT_TOKEN`. Without it everything still works, and each automated pull request says so.

## Day-to-day

| Task | How | Who reviews |
|---|---|---|
| News item, new member, former member, departure, paper | **Issues › New issue**, pick the form, submit. A pull request appears within a minute. | Brian or a maintainer merges |
| Fix text on any page | "Edit this page" link at the bottom of the page, then propose the change | Same |
| Paper not yet on the site | Wait for the Monday ORCID check, or add its DOI to `publications/queue.txt`, or use the paper form | Same |
| Graphical abstract for a paper | **Add TOC graphic** link on the paper's page, then paste a screenshot (Cmd+V) into the form | Same |
| Highlight a paper | Add `featured: true` to its header ("Edit this page"); it appears as a card at the top of Publications | Same |
| Take something off the site | **Remove an item** form with the page's address. A removed paper's DOI goes into `publications/excluded.txt` so ORCID does not re-add it | Same |
| Something wrong, no time to fix | **Page correction** form | Whoever picks it up |

Automated issues all carry the `maintenance` label and are assigned to the people in `config/site.yml`:

- **New publications** (pull request, Mondays): papers found on ORCID. Add topics before or after merging. A TOC graphic is optional.
- **Publications that could not be added**: DOIs Crossref could not resolve. Retried weekly.
- **Broken links** (Mondays): links that did not answer.
- **Roster review** (10 January, 10 August): tick who is still in the group, file a departure form for anyone who left.
- **Pages to review** (15 January, 15 July): pages not edited for 18 months.
- **Site build failed**: the last good version stays live until the error is fixed.

Only issues opened by members and collaborators of the repository are turned into pull requests.

All seven automated forms (News item, New group member, Add former member, Member departure, Add publication, Add TOC graphic, Remove an item) are handled by one workflow, **Intake**. It starts by itself when a form is submitted. To run it again for an issue, for example after fixing the issue's text, go to Actions › Intake › Run workflow and enter the issue number. The **Page correction** form has no automation: it stays an issue until someone fixes the page.

The forms only work once their labels exist. After adding a new form, run Actions › Create labels.

## Where things live

```
config/site.yml          ORCID iD, organization, maintainers, topics: edit settings here
index.qmd, join.qmd      home page and Join page (_join-section.qmd is shared by both)
research/<topic>/        one page per research area; folder name = topic slug
publications/<slug>/     one folder per paper: index.qmd, plus featured.png if it has a TOC graphic
publications/queue.txt   DOIs waiting to be added
software/<name>/         one page per code repository. `home: true` also shows it on the home page; `unlisted: true` keeps it off the Software page
hardware/<name>/         one page per instrument, or per design file repository (`kind: repository`, with the same fields as software)
people/<name>/           one page per person; status: current or alumni
news/<date-slug>/        one page per news item
_templates/              listing layouts
assets/                  styles, the small site script, WSU logo
scripts/crg/             maintenance tool used by the workflows
.github/                 issue forms and workflows
```

Header fields for each kind of page are documented by example in the existing pages and checked by `crg validate`. Some names are reserved by Quarto and must not be used: `journal` (use `venue`), `pages` (use `page_range`), `aliases`, `language`.

Topic labels appear in `config/site.yml`, in four listing headers (`index.qmd`, `hardware/index.qmd`, `software/index.qmd`, `publications/index.qmd`) and in the publication issue form. `crg validate` fails if any copy differs from `config/site.yml`.

## Working locally

```
pip install -r requirements.txt
PYTHONPATH=scripts python -m crg validate     # check every page
python -m pytest -q                           # test the tools
quarto preview                                # live preview at localhost
PYTHONPATH=scripts python -m crg add-doi 10.1016/j.chroma.2023.464207
```

Quarto 1.11.9 was used to build and test this version.

## Known limits

- GitHub statistics on software cards (language, stars, last commit) are read in each visitor's browser from the public GitHub API, which allows 60 requests per hour per visitor. When it refuses, the card says so.
- Featured news disappears from the home page based on the visitor's clock, after its `feature_until` date. The news item itself stays.
- Photo download from issue forms depends on GitHub attachment links. When it fails, the pull request says which file to add by hand.
- The ORCID and Crossref code was tested against hand-written fixtures. The first real run is the first live test; see `.claude/context/memory/issues.md`.
- Content from the old site (clowersresearch.com) has not been migrated yet.
