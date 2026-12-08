# Issues

Open problems and known limitations. Close an entry by moving it to the bottom with the date and how it was resolved.

## Open

- 2026-12-06 ORCID and Crossref fixtures in `tests/fixtures/` were written by hand from the documented response formats, not captured from live responses. The first real `sync-orcid` run in Actions is the first live test. Replace the fixtures with captured responses after that run.
- 2026-12-06 Photo download from issue-form attachments depends on GitHub's attachment URLs and token handling. Untested outside Actions. The intake workflow reports failures on the pull request.
- 2026-12-06 The official WSU logo file is not in the repo. The navbar shows the group name as text until `assets/wsu/` holds the lockup.
- 2026-12-06 Several software repository URLs are unconfirmed (marked `repo_confirmed: false`). `crg validate` lists them.
- 2026-12-06 Content from the old site (clowersresearch.com) has not been migrated. It could not be reached from the development sandbox.
- 2026-12-06 A development session stalled for about 90 minutes with tool calls hanging. Files written before the stall were intact. Write files one at a time and check the disk after any long gap.
- 2026-12-07 The CRG wordmark and tab icon use WSU's block athletic-style letters, taken from images Brian supplied. Confirm with WSU Marketing and Communications that an academic group may use them. If not, replace the two files in assets/wsu/; nothing else depends on them.

## Closed

- 2026-12-07 Organization placeholder: Brian created the `clowersresearch` organization; name set in config/site.yml and _quarto.yml.
