# Maintaining the group website

This guide is for group members who keep the website up to date. No programming and no Git on your own computer are needed. Everything happens on github.com.

## Before you start

- You need a GitHub account and membership of the `clowersresearch` organization. Ask Brian for an invitation.
- Forms are under **Issues › New issue** in the `crg-website` repository.
- Nothing you submit appears on the public site until a maintainer merges it.

## How every change works

1. **Submit.** Fill in a form under Issues › New issue and click **Create**.
2. **Pull request.** Within about two minutes, the **Intake** workflow comments on your issue with a link to a pull request. The pull request holds the new or changed page files, and its description lists what to check.
3. **Merge.** A maintainer checks the pull request and merges it.
4. **Live.** About two minutes after merging, the **Site** workflow rebuilds the site. The issue closes by itself.

If step 2 does not happen within five minutes, see "When something goes wrong" below.

## The forms

| Form | Use it for | What to check before merging |
|---|---|---|
| News item | Awards, defenses, talks, new papers or grants | Headline, date and summary. Ticking *Feature this item* puts it on the home page until the *Feature until* date (30 days by default). |
| New group member | Someone joining the group | Name, role, start year, bio and photo. |
| Add former member | Someone who graduated or left before the site listed them | Name, role, end year, degree, thesis title and current position. |
| Member departure | Someone who graduated or left | End year, degree, thesis title and next position. The person moves to Former members. Nothing is deleted. |
| Add publication | A paper that should appear now, before the weekly ORCID check | Title, authors, journal and year against the paper, and the topics. |
| Add TOC graphic | A graphical abstract for a paper already on the site | That the image is the right one and is readable. |
| Remove an item | Taking one news item, paper, software or hardware entry, or person off the site | That the files listed are the ones meant to go. |
| Page correction | Anything wrong that you are not fixing yourself | No automation. It stays open as a to-do. |

### Images

Every image field accepts a pasted screenshot. Click in the box and press **Cmd+V** (Mac) or **Ctrl+V** (Windows). Dragging a PNG or JPEG file in works too. If the download fails, the pull request says so and names the file to add by hand.

### Adding a TOC graphic

Open the paper on the website and click **Add TOC graphic** under its title. The form opens with the DOI filled in. Paste the screenshot and click Create. Graphics are optional: a paper without one shows as a plain citation.

### Removing something

Open the page on the website, copy its address from the browser, and paste it into the **Remove an item** form with a short reason.

- **Papers:** the DOI is added to `publications/excluded.txt`, so the weekly ORCID check does not add the paper back. Delete that line to allow it again.
- **People:** use **Member departure** for anyone listed who graduated or left, and **Add former member** for anyone who left before the site listed them. Remove a person completely only by ticking the box under *People only*. The PI's page cannot be removed this way.
- **Research areas, section pages, the home page and Join** cannot be removed with the form. They are part of the site's structure.
- **Undoing a removal:** open the merged pull request and click **Revert**. That opens a new pull request that puts the files back.

## Merging a pull request (maintainers)

1. Wait for the **build** check to pass. Pull requests opened by the automation sometimes show *Expected, waiting for status* and never start. Close the pull request and reopen it to start the check. (Adding the `BOT_TOKEN` secret, README step 7, makes this unnecessary.)
2. Open **Files changed** and read the page as it will appear. The pull request description says what to look at for that form.
3. Click **Merge pull request**. For your own submission, GitHub does not allow self-approval. Tick *Merge without waiting for requirements to be met* (only admins see this).
4. To reject a submission, close the pull request without merging and close the issue.

## Editing a page directly

Every page has an **Edit this page** link at the bottom. It opens the page's text file on GitHub. Make the change, choose **Create a new branch** when committing, and open the pull request GitHub offers. The same merge steps apply.

Useful header fields:

- `featured: true` on a paper puts it in a card at the top of the Publications page.
- `topics:` on a paper, software or hardware entry places it on the matching research page. Allowed values are listed in `config/site.yml`.

## Automated checks

These open issues labelled `maintenance` and assign them to the maintainers in `config/site.yml`.

| Check | When | What to do |
|---|---|---|
| New publications | Mondays | Review the pull request, choose topics, merge. |
| Publications that could not be added | When Crossref refuses DOIs | Usually clears the next week. Add a stubborn one with the Add publication form. |
| Publication check failed | When ORCID or the workflow fails | The issue says why. ORCID works must be visible to *Everyone*. |
| Broken links | Mondays | Fix or remove each link listed. |
| Roster review | 10 January and 10 August | Tick who is still in the group. File a Member departure for anyone who left. |
| Pages to review | 15 January and 15 July | Read each page listed and fix anything out of date. |
| Site build failed | When a merge breaks the build | The previous site stays live. Open the run log linked in the issue and fix the error. |

## When something goes wrong

- **No comment on my issue after five minutes.** Check the labels at the top right of the issue. Each form adds an `intake:` label. If it is missing, the labels have not been created: run **Actions › Create labels**, add the label to the issue by hand, then run **Actions › Intake › Run workflow** with the issue number.
- **The comment says something is missing or wrong.** Edit the issue's text (the **...** menu on the first post, then **Edit**), fix it, then run **Actions › Intake › Run workflow** with the issue number.
- **The build check fails on a pull request.** Open **Details** next to the check. The first lines starting with `crg:` or `ERROR` say what is wrong and in which file.
- **Something else.** Open a Page correction issue describing what happened, with a link to the issue or pull request involved.
