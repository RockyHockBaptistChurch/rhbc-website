# Rocky Hock Baptist Church website

The public website for Rocky Hock Baptist Church, 113 Rocky Hock Church Road, Edenton, NC.

## How it’s organized

| Folder | What’s in it |
|---|---|
| `index.html` | The website itself (all pages) |
| `data/site.json` | Editable content: events, banners, alert, weekly schedule, staff, special events, careers, photo captions, bulletin and newsletter lists |
| `bulletins/` | Weekly bulletin PDFs |
| `newsletters/` | Monthly newsletter PDFs |
| `photos/` | Older photo gallery pictures (new ones are stored in Cloudflare only) |
| `staff/` | Staff photos |
| `files/` | Other PDFs (league rules, job descriptions, flyers) |
| `images/` | Site images such as the logo |

## Editing the site

Staff edit the site from the website itself: scroll to the bottom of any page of https://rockyhockbaptistchurch.org, click **Staff Sign In**, enter your email, type the code Cloudflare emails you, and use the edit buttons. Pressing **Save Changes** updates `data/site.json`, and the public site refreshes a minute or two later. New bulletins and newsletters are stored in Cloudflare and copied to the folders above; new gallery photos are stored in Cloudflare only.

Staff never need a GitHub key. To add or remove a staff member, or for help, contact the site administrator at tech@rhbce.org.

## Hosting

Cloudflare hosts the site and redeploys it on every push to `main`. GitHub keeps the code, the content and their history. To change the site's design or code, see `_source/README.md`.
