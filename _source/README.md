# Website Source (for editing the site)

This folder holds the files used to build the website. Visitors never need it, and nothing on the site links to it.

| File | What it is |
| --- | --- |
| `rhbc/src2.html` | The master source for the whole site: pages, design and code. Edit this, never `index.html` directly. |
| `build_gh.py` | Turns `rhbc/src2.html` into the published `index.html`. |
| `logo/`, `logo3/`, `artifact-files/` | Images the build copies in. |
| `tests/` | Browser tests (Playwright). `tsplit.py` fakes GitHub so staff saving can be tested safely; `tabc.py` tests schedule editing; `tdoc.py` tests bulletins and newsletters. |
| `evening_notes.py` | Evening and weekday recordings (revival nights, Christmas programs): reads that week's bulletin and writes `data/evenings.json` (Special Day, speaker or choir, and a title when the bulletin gives one). Run by the Vimeo update in `.github/workflows/vimeo-services.yml`; needs `pdftotext` (poppler-utils). Staff notes from Edit Details win over it. |

## Build and publish

Since the launch on rockyhockbaptistchurch.org, the live site is built **without** `--noindex`: the Worker (`_worker/domain.js`) adds a "noindex" header everywhere except the church's address, so only rockyhockbaptistchurch.org is listed by search engines. Test pages still use `--noindex`. `_worker/domain.js` also sends www and the old Sharefaith page addresses to the matching new pages; test it with `node _source/tests/tdomain.mjs` from the repository root.

```bash
cd _source
python3 build_gh.py RockyHockBaptistChurch rhbc-website out ../data/site.json
cp out/index.html ../index.html      # only index.html; never copy out/data
cd .. && git add index.html _source && git commit -m "…" && git push
```

- Copy **only** `out/index.html`. The live calendar, bulletins and other content live in `data/site.json`, which staff update with **Save Changes** — never overwrite it from `out/`.
- If you add a new pop-up dialog (`overlay16`, `overlay17`…), add its id to the overlay lists in `build_gh.py` too.
- In the page script, use `var` (not `let`/`const`) for anything `renderAll` touches early, to avoid start-up errors. Also define it near the top of the script (next to `ORD`): a `var` defined further down is still empty when the page first draws. If start-up code fails, the page silently falls back to the built-in sample content (old events), so run `tests/tcalview.py` after any change; it checks both Calendar views (Full Calendar and Agenda).
- After pushing, check that "Workers Builds: rhbc-website" on the commit succeeds (1 to 3 minutes). If it fails on Cloudflare's side, push an empty commit to `main`. GitHub Pages was turned off December 15, 2026.

## Testing before publishing

```bash
cd _source/tests
python3 tabc.py      # builds must be in ../out first
python3 tseries.py   # Worship Services: sermon series, By Series and Year, part numbers, evening details
```

`node _source/tests/tscr.mjs` (from the repository root) checks how Scripture references are read, typed or from a bulletin PDF, and which verses each bubble opens.

`tbanner.py` checks the Special Service Banner (first run `python3 tests/make_banner_test.py out/index.html out/banner-test.html` from `_source`).

`trooms.py` checks Rooms & Resources (first run `python3 tests/make_rooms_test.py out/index.html out/rooms-test.html` from `_source`).

`tseries.py` and `tsearch.py` need the recordings in the build folder: copy `data/services.json` and `data/evenings.json` into `out/data` first (the build doesn't copy them).

Test pages for Sam to review are published as an unlinked file (for example `print-test.html` with a gold "TEST SITE" bar), then removed when approved.

## Staff sign-in

The same `index.html` works two ways:

- **On the church's address (and the `workers.dev` address):** staff press **Staff Sign In**, which opens `/sign-in`. Cloudflare Access asks for their email and sends a code; only emails on the Access policy get in. The Worker (`_worker/index.js`) checks the Access sign-in token on every staff request and saves with the church's GitHub key (Worker secret `GITHUB_TOKEN`), so staff never see a key. Each save is one commit to `data/site.json`. Its title is the staff member's name and what changed in plain English (for example "Site Administrator: Hid special event "CentriFuge Camp"" or "… (and 3 more)"), the full list of changes follows in the commit, and a `Saved-By:` line ends it; the name comes from their email on the Our Staff page, or the `STAFF_NAMES` variable. The change list is made by `_worker/changes.js` (comparing the saved data with the version before it); if that fails, the save still goes through with the plain message "Update website content (saved by Name)". To see the log: GitHub → `data/site.json` → History. Test: `node _source/tests/tchanges.mjs` (run from the repository root). New bulletins, newsletters and photos go straight to R2. Keep `COPY_UPLOADS_TO_GITHUB` set to `"yes"` in `wrangler.jsonc`: new bulletin and newsletter PDFs are then also committed to GitHub, as a backup and because the evening details (`evening_notes.py`) read them there. Gallery photos stay in R2 only.
- **In the local tests:** the old sign-in key dialog, unchanged. (It was also used on GitHub Pages, now turned off.)

Worker settings (Cloudflare dashboard → Workers & Pages → `rhbc-website` → Settings → Variables and Secrets): `ACCESS_TEAM` (team domain, for example `rhbc.cloudflareaccess.com`), `ACCESS_AUD` (the Access application's Audience tag), `GITHUB_TOKEN` (secret), optional `STAFF_NAMES` (`{"email": "Name"}`). `keep_vars` in `wrangler.jsonc` keeps them across deploys. The Access application covers only `/sign-in` and `/api/staff/*`, never the whole site.

Staff endpoints: `/sign-in`, `/api/me`, `/api/sign-out`, `/api/staff/exists`, `/api/staff/upload` (R2), `/api/staff/blob`, `/api/staff/save`. Changes require the site's own Origin and the `X-RHBC-Staff` header.

## Security

Never put a staff sign-in key, the Vimeo token, a Cloudflare key or any other key in these files. Keys live only in each person's browser, the repository's GitHub **Secrets**, or the Worker's **Variables and Secrets** in Cloudflare.

## When something breaks (self-correcting start-up and the Website Check)

- Each section of the page loads on its own through `safe()` in `src2.html`. Wrap any new render call in `safe("Section Name",renderX,"containerId")`.
- If a section fails, the page clears the visitor's remembered choices (Calendar view) and tries again. If it still fails, only that section shows "This section couldn't load right now", and signed-in staff see a **Staff Only: Website Error** bar on every page naming the page, plus a red note on the section.
- If start-up itself fails, the page reloads once with remembered choices cleared, then shows a red "Part of this page couldn't load" bar. If the data can't download after two tries, a red "We couldn't load the latest church information" bar shows. The built-in sample content is never shown.
- `.github/workflows/website-check.yml` runs `tests/site_check.py` after every change to `index.html` or `data/site.json`, every 6 hours, and by hand. If a page has an error (or an error that fixed itself), it opens a GitHub issue labeled `website-error` that @mentions the site administrator (`ADMIN` in the workflow), so GitHub emails them. It closes the issue when the check passes.
- Tests: `tests/tstartup.py` (demos; needs a test page made by `tests/make_startup_test.py out/index.html out/startup-test.html`) and `tests/tstartup.py --net` (reload safety net).

