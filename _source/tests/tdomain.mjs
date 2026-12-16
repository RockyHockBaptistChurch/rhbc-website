// Checks the church-address handling in _worker/domain.js and _worker/index.js (run from the repository root):
// node _source/tests/tdomain.mjs
import worker from "../../_worker/index.js";
let fails = 0;
const ok = (c, m) => { if (!c) { fails++; console.log("FAIL", m); } else console.log("ok  ", m); };
const MISSING = ["/some-old-hidden-page/", "/data/missing.json", "/images/gone.png"];
const ASSETS = { fetch: async (r) => MISSING.includes(new URL(r.url).pathname) ? new Response("", { status: 404 }) : new Response("<html>site</html>", { headers: { "Content-Type": "text/html" } }) };
const go = (u, env = {}, method = "GET") => worker.fetch(new Request(u, { method, redirect: "manual" }), { ASSETS, ...env });
const D = "https://rockyhockbaptistchurch.org", W = "https://rhbc-website.tech-3fe.workers.dev";

let r = await go(D + "/");
ok(r.status === 200 && !r.headers.get("X-Robots-Tag"), "church home page: served, can be listed");
r = await go("https://www.rockyhockbaptistchurch.org/#calendar");
ok(r.status === 301 && r.headers.get("Location") === D + "/", "www goes to the plain address");
r = await go("https://www.rockyhockbaptistchurch.org/online-giving/?x=1");
ok(r.headers.get("Location") === D + "/online-giving/?x=1", "www keeps the path");
for (const [o, n] of [["/online-giving/", "give"], ["/Our-Beliefs/", "beliefs"], ["/vertical-student-ministry", "students"], ["/sermons/light-to-the-world/", "worship"], ["/weekly-bulletins/", "bulletins"], ["/hand-bell-choir/", "hand-bells"]]) {
  r = await go(D + o);
  ok(r.status === 301 && r.headers.get("Location") === D + "/#" + n, "old " + o + " → #" + n);
}
for (const o of ["/wp-content/uploads/2022/04/x.pdf", "/category/news/", "/when-fear-strikes-again/", "/feed/"]) {
  r = await go(D + o); ok(r.status === 301 && r.headers.get("Location") === D + "/", "old " + o + " → home");
}
for (const o of ["/index.html", "/data/site.json", "/images/logo-wide.png", "/staff/x.jpg", "/our-beliefs/extra"]) {
  r = await go(D + o); ok(r.status === 200, "new site file left alone: " + o);
}
r = await go(D + "/wording-test.html");
ok(r.headers.get("X-Robots-Tag") === "noindex", "test page on church address: noindex");
r = await go(W + "/");
ok(r.status === 200 && r.headers.get("X-Robots-Tag") === "noindex", "workers.dev: served, noindex");
r = await go(W + "/", { SEND_TO_DOMAIN: "yes" });
ok(r.status === 301 && r.headers.get("Location") === D + "/", "workers.dev sends visitors on when SEND_TO_DOMAIN is yes");
r = await go("https://abc123-rhbc-website.tech-3fe.workers.dev/", { SEND_TO_DOMAIN: "yes" });
ok(r.status === 200, "preview versions are not sent on");
r = await go(W + "/sign-in", { SEND_TO_DOMAIN: "yes" });
ok(r.status === 302 && r.headers.get("Location").startsWith("/?staff="), "workers.dev sign-in still works");
r = await go(W + "/api/me", { SEND_TO_DOMAIN: "yes" });
ok(r.status === 200, "workers.dev staff requests still work");
r = await go(D + "/robots.txt"); const t = await r.text();
ok(t.includes("Allow: /") && t.includes("Sitemap: " + D + "/sitemap.xml"), "church robots.txt");
r = await go(W + "/robots.txt"); ok((await r.text()).includes("Disallow: /"), "workers.dev robots.txt");
r = await go(D + "/sitemap.xml"); ok(r.status === 200 && (await r.text()).includes("<loc>" + D + "/</loc>"), "sitemap");
r = await go(D + "/our-beliefs/", {}, "POST"); ok(r.status === 200, "non-GET requests are not redirected");
r = await go(D + "/some-old-hidden-page/");
ok(r.status === 301 && r.headers.get("Location") === D + "/", "unknown page address → home");
r = await go(D + "/data/missing.json"); ok(r.status === 404, "missing data file still reports 404");
r = await go(D + "/images/gone.png"); ok(r.status === 404, "missing image still reports 404");
r = await go("http://rockyhockbaptistchurch.org/#give");
ok(r.status === 301 && r.headers.get("Location") === D + "/", "http goes to https");
console.log(fails ? fails + " failed" : "all passed"); process.exit(fails ? 1 : 0);
