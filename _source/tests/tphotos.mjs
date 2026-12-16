// Checks that a staff save never commits gallery photos to GitHub, while bulletin and newsletter
// PDFs still are (run from the repository root): node _source/tests/tphotos.mjs
// Uses a fake Cloudflare Access sign-in and a fake GitHub API; nothing real is touched.
import worker from "../../_worker/index.js";
const enc = (o) => Buffer.from(typeof o === "string" ? o : JSON.stringify(o)).toString("base64url");
const { publicKey, privateKey } = await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
const jwk = { ...(await crypto.subtle.exportKey("jwk", publicKey)), kid: "k1" };
const h = enc({ alg: "RS256", kid: "k1" }), p = enc({ iss: "https://test.cloudflareaccess.com", aud: ["AUD"], email: "tech@rhbce.org", exp: Date.now() / 1000 + 600 });
const sig = Buffer.from(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", privateKey, new TextEncoder().encode(h + "." + p))).toString("base64url");
const token = h + "." + p + "." + sig;
const BASE = "a".repeat(40), SHA = "b".repeat(40);
let tree = null;
globalThis.fetch = async (u, o = {}) => {
  const url = String(u), body = o.body ? JSON.parse(o.body) : null;
  if (url.endsWith("/cdn-cgi/access/certs")) return Response.json({ keys: [jwk] });
  if (url.includes("/git/ref/heads/")) return Response.json({ object: { sha: BASE } });
  if (url.includes("/git/commits/" + BASE)) return Response.json({ tree: { sha: "c".repeat(40) } });
  if (url.endsWith("/git/blobs")) return Response.json({ sha: "d".repeat(40) });
  if (url.endsWith("/git/trees")) { tree = body.tree; return Response.json({ sha: "e".repeat(40) }); }
  if (url.includes("/contents/data/site.json")) return new Response(JSON.stringify({ photos: [] }));
  if (url.endsWith("/git/commits")) return Response.json({ sha: "f".repeat(40) });
  if (url.includes("/git/refs/heads/")) return Response.json({});
  return new Response("not mocked " + url, { status: 500 });
};
const env = { ACCESS_TEAM: "test.cloudflareaccess.com", ACCESS_AUD: "AUD", GITHUB_TOKEN: "x", ASSETS: { fetch: async () => new Response("") } };
const O = "https://rockyhockbaptistchurch.org";
const r = await worker.fetch(new Request(O + "/api/staff/save", {
  method: "POST",
  headers: { Origin: O, "X-RHBC-Staff": "1", "Cf-Access-Jwt-Assertion": token, "Content-Type": "application/json" },
  body: JSON.stringify({ base: BASE, data: JSON.stringify({ photos: [{ a: "photos/x.jpg" }] }), files: [
    { path: "photos/2026/big.jpg", sha: SHA }, { path: "bulletins/2026/20261220 RHBC Bulletin.pdf", sha: SHA }], uploaded: ["photos/2026/big.jpg", "bulletins/2026/20261220 RHBC Bulletin.pdf"] }),
}), env);
const paths = (tree || []).map((t) => t.path);
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
ok(r.status === 200, "save succeeds (" + r.status + ")");
ok(!paths.some((x) => x.startsWith("photos/")), "photo not committed to GitHub");
ok(paths.includes("bulletins/2026/20261220 RHBC Bulletin.pdf"), "bulletin PDF still committed to GitHub");
ok(paths.includes("data/site.json"), "site.json committed");
console.log(fails ? fails + " failed" : "all passed"); process.exit(fails ? 1 : 0);
