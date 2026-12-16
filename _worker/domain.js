// The church's own address (launch on rockyhockbaptistchurch.org).
// - www.rockyhockbaptistchurch.org goes to rockyhockbaptistchurch.org.
// - Addresses from the old Sharefaith (WordPress) site go to the matching page of the new site,
//   so bookmarks, search results and printed links keep working.
// - Unknown page addresses go to the home page (notFound); http goes to https.
// - Search engines may list only the church's address; the workers.dev address, preview versions
//   and test pages get a "noindex" header.
// - When SEND_TO_DOMAIN is "yes" (wrangler.jsonc), the main workers.dev address sends visitors to
//   the church's address too (staff sign-in and saving are left alone, so no one loses edits).

export const DOMAIN = "rockyhockbaptistchurch.org";

// Old site page (the part between the slashes) → new site page (after the #).
const OLD_PAGES = {
  "about-us": "about",
  "our-beliefs": "beliefs",
  "our-mission": "mission",
  "our-history": "history",
  "our-staff": "staff",
  "our-schedule": "schedule",
  "welcome": "welcome",
  "directions": "directions",
  "contact-us": "contact",
  "careers": "careers",
  "online-giving": "give",
  "worship-services": "worship",
  "sermons": "worship",
  "whats-going-on": "calendar",
  "special-events": "special-events",
  "golf-tourney-save": "special-events",
  "weekly-bulletins": "bulletins",
  "monthly-newsletters": "newsletters",
  "resources": "resources",
  "recommended-links": "links",
  "our-ministries": "ministries",
  "grow": "ministries",
  "adults": "adults",
  "adult-sunday-school": "adults",
  "adult-discipleship": "adults",
  "young-at-heart-adult-bible-study": "adults",
  "senior-adults": "seniors",
  "senior-adult-sunday-school": "seniors",
  "vertical-student-ministry": "students",
  "youth-sunday-school": "students",
  "youth-ism": "students",
  "latest-youth-events": "students",
  "remind-notifications": "kids-remind",
  "foundations-kids-ministry": "kids",
  "children-sunday-school": "kids",
  "latest-children-events": "kids",
  "children-remind-notifications": "kids-remind",
  "mission-friends": "kids-mf",
  "girls-in-action": "kids-ga",
  "royal-ambassadors": "kids-ra",
  "bible-drill": "kids-bible-drill",
  "music-ministry": "music",
  "sanctuary-choir": "sanctuary-choir",
  "hand-bell-choir": "hand-bells",
  "praise-band": "praise-band",
  "children-choirs": "childrens-choirs",
  "creative-ministry": "creative",
  "our-missions": "missions",
  "baptist-men": "baptist-men",
  "baptist-women": "baptist-women",
  "prayer-shawl": "prayer-shawl",
  "joy-group": "joy-group",
};

// Old WordPress paths with no matching page go to the home page.
const OLD_PREFIXES = [/^\/(category|author|tag|feed|comments)(\/|$)/, /^\/wp-/, /^\/(footer|when-fear-strikes-again|the-lord-is-good-all-the-time|i-am-the-way-and-the-life)\/?$/];

const moved = (to) => new Response(null, { status: 301, headers: { Location: to, "Cache-Control": "max-age=3600" } });

// The main workers.dev address (not preview versions, whose addresses start with a version name).
const mainWorkersDev = (host) => /^rhbc-website\.[a-z0-9-]+\.workers\.dev$/.test(host);

// Returns a redirect, robots.txt or sitemap response, or null to carry on as usual.
export function route(request, env, url) {
  const host = url.hostname, p = url.pathname;
  const page = request.method === "GET" || request.method === "HEAD";

  if (host === "www." + DOMAIN || (host === DOMAIN && url.protocol === "http:")) {
    return moved("https://" + DOMAIN + p + url.search);
  }

  if (page && env.SEND_TO_DOMAIN === "yes" && mainWorkersDev(host) && !p.startsWith("/api/") && p !== "/sign-in") {
    return moved("https://" + DOMAIN + p + url.search);
  }
  if (!page) return null;

  if (p === "/robots.txt") {
    const body = host === DOMAIN
      ? "User-agent: *\nAllow: /\nSitemap: https://" + DOMAIN + "/sitemap.xml\n"
      : "User-agent: *\nDisallow: /\n";
    return new Response(body, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
  }
  if (p === "/sitemap.xml" && host === DOMAIN) {
    return new Response(
      '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url><loc>https://' + DOMAIN + '/</loc></url>\n</urlset>\n',
      { headers: { "Content-Type": "application/xml; charset=utf-8" } });
  }

  const m = p.toLowerCase().match(/^\/([a-z0-9-]+)(\/.*)?$/);
  if (m && OLD_PAGES[m[1]] && (!m[2] || m[2] === "/" || m[1] === "sermons")) {
    return moved(url.origin + "/#" + OLD_PAGES[m[1]]);
  }
  if (OLD_PREFIXES.some((r) => r.test(p.toLowerCase()))) return moved(url.origin + "/");
  return null;
}

// Any other address that isn't a file on the site (no file ending such as .pdf or .json)
// goes to the home page instead of a blank "not found" page.
export function notFound(request, response, url) {
  const page = request.method === "GET" || request.method === "HEAD";
  const last = url.pathname.split("/").pop();
  if (response.status === 404 && page && !last.includes(".") && !url.pathname.startsWith("/api/")) {
    return moved(url.origin + "/");
  }
  return response;
}

// Adds "noindex" everywhere except the church's own address (and its test pages).
export function finish(response, url) {
  const listable = url.hostname === DOMAIN && !/-test\.html$/i.test(url.pathname);
  if (listable) return response;
  const r = new Response(response.body, response);
  r.headers.set("X-Robots-Tag", "noindex");
  return r;
}
