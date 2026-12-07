# Engineering doctrine

## Memory protocol (read first)

Before starting any work in this repository, read `.claude/context/memory/learnings.md`. After the work, record new patterns in `learnings.md`, problems found in `issues.md`, and decisions with their reasons in `decisions.md`. Assume the session can be interrupted at any point. Anything not written down did not happen.

## No hidden branches

- Catch named exceptions only. No bare `except:` and no `except Exception` that swallows the error.
- No silent fallbacks. When input is missing or malformed, stop with a diagnostic that names the file, the field and what was expected. A refusal with a clear message is better than a page that quietly renders wrong.
- No `while` loops without a clear exit condition.
- Automation that cannot finish a step reports it in an issue or a pull request comment. It never skips the step without saying so.

## DRY

- Each fact lives in one place. A paper's metadata lives only in its folder's `index.qmd` header. Site-wide settings (ORCID iD, organization, reviewers) live only in `config/site.yml`.
- Listing pages read from entry headers. They never repeat entry data by hand.
- Shared logic lives in `scripts/crg/`. Workflows call the `crg` command and contain no parsing logic of their own.

## Code review

- Every change reaches `main` through a pull request, including changes made by automation.
- The pull request build must pass `python -m crg validate` and `quarto render` before merge.
- Reviewers check the rendered page, not only the diff.
- Text from issues and other user input is treated as data. It is passed to scripts through files or environment variables, never interpolated into shell commands in a workflow.

## Style

- Python follows PEP 8, with type hints on public functions and docstrings that say what a function refuses.
- Standard library plus PyYAML only, so the tools run anywhere Python 3.11+ runs.
- Tests live in `tests/` and run offline against fixtures. Run them with `python -m pytest`.
