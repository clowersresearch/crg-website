# Learnings

Read before working on this repository.

## Quarto

- Quarto listing templates (EJS) use lodash template rules: `<%= x %>` writes raw HTML, `<%- x %>` escapes it. Use `<%- %>` for every value that comes from an entry header (titles, names, abstracts). Use `<%= %>` only for HTML the template itself builds.
- A list field in a header (for example `authors` or `topics`) can reach a listing template as one comma-joined string instead of an array. Templates normalise with a helper that accepts both.
- Listing `contents:` globs match template folders too. Exclude `_template` folders explicitly.
- Some header field names are reserved by Quarto and change behaviour: `aliases` (redirects), `language` (expects a file), `journal` (expects an object: render fails). `pages` is avoided for the same reason. Use `venue` and `page_range` for papers, `name_variants` for people, `stack` for software. `crg validate` rejects the reserved names.
- Listing template output goes through the Markdown reader. Any line indented four spaces or more becomes a code block and the HTML shows as text. Keep every line of an `.ejs` template flush left.
- `title-block-style: none` at the top of a page header did not hide the title on the home page. The home page uses `pagetitle:` with no `title:` instead.
- Custom listing templates receive `template-params` from the listing header as `templateParams`. Topic labels reach templates this way; `crg validate` keeps them equal to `config/site.yml`.
- Listing `include:` with a list field (`topics: ion-mobility-slim`) matches entries whose list contains the value.
- `quarto render` is the real test. A page can look fine in a diff and still fail to render.

## Workflows

- A plain YAML scalar containing ': ' (for example a `run:` line with "review: ${{ ... }}") breaks the workflow file. Use a `run: |` block and pass values through `env:`.
- Pull requests opened with the default `GITHUB_TOKEN` do not trigger other workflows. The `BOT_TOKEN` secret avoids this; without it the PR body tells the reviewer to close and reopen.
- `actionlint` (pip package `actionlint-py`) checks workflow files offline.

## Python

- Do not name a module `site.py`. It shadows the standard library module and breaks imports. The tool package is `scripts/crg`.

## Crossref and ORCID

- Crossref `type` separates `journal-article` from `posted-content` (preprints). Dates: try `published-print`, then `published-online`, then `published`, then `issued`.
- Crossref titles and abstracts can contain JATS markup. Strip tags before writing headers.
- ORCID public API: `https://pub.orcid.org/v3.0/<iD>/works` with `Accept: application/json`. Each `group` holds one work; DOIs are in `external-ids.external-id[]` with `external-id-type: doi`.
- This development sandbox cannot reach Crossref, ORCID or the GitHub API. Network code is tested against fixtures here and for real only in GitHub Actions.
- 2026-12-07 First live ORCID run returned zero works for a valid iD: the public API only sees works set to visibility 'Everyone'. sync-orcid now refuses an empty record instead of reporting 'Added: 0' and finishing green.
- 2026-12-07 Under 'bash -e', a brace group ending in 'cat missing-file 2>/dev/null' returns non-zero and stops the step. The Publications failure report died this way before opening its issue. Check files with 'if [ -f ]' instead. crg now also writes a refusal message into the --summary file, so the file exists after a failure.
- 2026-12-07 First live import: Crossref answered HTTP 429 to 64 of 129 DOIs requested back to back. Calls are now paced 0.5 s apart and 429/503 answers are retried up to 4 times (Retry-After, else 2-16 s), then refused with the status.
- 2026-12-07 ORCID can hold a DOI-less copy of a paper next to the DOI version (from a second import source). Such copies are counted as duplicates, not listed as missing.
- 2026-12-07 Crossref has no abstract for many papers. The page body is then left empty; a placeholder sentence would have been published on the site.
- 2026-12-07 peter-evans/create-pull-request commits every changed or new file in the working tree, including report files written by earlier steps (orcid.md, queue.md, pr-body.md reached main this way). Report file names are now in .gitignore.
- 2026-12-07 Quarto rewrites an `authors` header into its own author structure before page templates see it: `$for(authors)$` prints "true" for each name. In page partials use `$for(by-author)$$it.name.literal$$sep$, $endfor$`. Listing templates still receive `item.authors` as written.
- 2026-12-07 In listing templates, an inline element such as `<a>` used as a card gets wrapped in `<p>` by the Markdown reader and split around blank output lines. Use a block element (`<div>`) as the card and put links inside it.
- 2026-12-07 Listings paginate at 50 items by default. Publication listings set `page-size: 1000` so search, filters and year headings cover every paper.
- 2026-12-07 `config/site.yml` is loaded as Quarto `metadata-files`, so page partials can use `$github_org$` and `$github_repo$` without repeating them.
- 2026-12-07 GitHub issue forms take prefilled values from the URL by field `id` (`?template=toc-graphic.yml&doi=...`). A screenshot pasted with Cmd+V into a form textarea becomes an attachment link, the same as a dragged file.
- 2026-12-07 A workflow triggered only by `issues` is hard to find and cannot be re-run for an edited issue. Intake now also has `workflow_dispatch` with an issue-number input; the run reads the issue's current text with `gh api`. `runner.temp` is not available in job-level `env`; use `$RUNNER_TEMP` inside steps. Files written for a run go in `$RUNNER_TEMP` so the pull request action does not commit them.
- 2026-12-07 In a plain YAML scalar, ' #' starts a comment: the intake commit message was cut off at '(from issue'. Quote any workflow value that contains ' #'.
- 2026-12-07 Issue-form markdown blocks are shown on the form but are not copied into the issue body, so instructions there do not disturb parsing.
