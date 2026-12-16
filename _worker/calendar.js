// The church calendar feed for Subscribe to Calendar: https://rockyhockbaptistchurch.org/calendar.ics
// Made by the Worker on each request from data/site.json, so it always matches the site
// right after a Save Changes is deployed (no separate file or GitHub job).
// It follows the same rules as the Calendar page (src2.html): weekly activities, monthly events,
// one-time events, canceled dates (Cancel All, Cancel All Evening Activities, some activities,
// schedule changes), one-date changes and labels (special days, attached events).
// Each date is its own event (no repeat rules), from 2 months back through 12 months ahead.

const TZ = "America/New_York";
const NAME = "Rocky Hock Baptist Church";
const ADDRESS = "113 Rocky Hock Church Road, Edenton, NC 27932";
const SITE = "https://rockyhockbaptistchurch.org/#calendar";
const DAYNAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const CATS = ["worship", "bible", "music", "missions", "fellowship", "prayer", "outreach", "meetings"];

// ---- dates (all as "YYYY-MM-DD", worked out in UTC so there are no time zone surprises) ----
const fromKey = (k) => new Date(Date.UTC(+k.slice(0, 4), +k.slice(5, 7) - 1, +k.slice(8, 10)));
const keyOf = (d) => d.toISOString().slice(0, 10);
const addDays = (k, n) => { const d = fromKey(k); d.setUTCDate(d.getUTCDate() + n); return keyOf(d); };
const dow = (k) => fromKey(k).getUTCDay();
const dim = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate(); // m is 1-12
function todayNY(now) {
  const p = new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(now);
  return p.slice(0, 10);
}

export function calendarFeed(st, now = new Date()) {
  const weekly = st.weekly || [], monthly = st.monthly || [], events = st.events || [];
  const changes = st.schedChanges || [], overrides = st.overrides || [], bulletins = st.bulletins || [];
  const evCats = (e) => (Array.isArray(e.cats) ? e.cats : e.cat ? [e.cat] : []).filter((c) => CATS.includes(c));

  // ---- monthly events (moMatches / moOn) ----
  function moMatches(m, k) {
    const d = fromKey(k), ym = k.slice(0, 7);
    if (m.from && ym < m.from) return false;
    if (m.until && ym > m.until) return false;
    if ((m.skip || []).includes(k)) return false;
    if (m.mode === "day") return d.getUTCDate() === +m.day;
    if (d.getUTCDay() !== +m.dow) return false;
    const n = dim(d.getUTCFullYear(), d.getUTCMonth() + 1);
    return +m.n === -1 ? d.getUTCDate() + 7 > n : Math.ceil(d.getUTCDate() / 7) === +m.n;
  }
  const moMove = (m, k) => (m.moves || []).find((x) => x.to === k);
  const moOn = (m, k) => (moMove(m, k) ? true : (m.moves || []).some((x) => x.from === k) ? false : moMatches(m, k));

  // ---- canceled weekly activities (partOfDay / isSideAct / cxIds / canceledOn) ----
  const partOfDay = (t) => (!t ? "" : t >= "16:00" ? "evening" : t >= "12:00" ? "afternoon" : "morning");
  const isSideAct = (w) => /\b(practices?|rehearsals?|meetings?)\b/i.test(w.title || "") || evCats(w).includes("meetings");
  function cxIds(c, wd) {
    if (!c || !["all", "some", "main"].includes(c.mode)) return [];
    const its = weekly.filter((w) => w.dow === wd), day = its.map((w) => w.id);
    if (c.mode === "all") return day;
    const extra = (c.ids || []).filter((i) => day.includes(i));
    if (c.mode === "main") return [...new Set([...its.filter((w) => !isSideAct(w) && (!c.part || partOfDay(w.start) === c.part)).map((w) => w.id), ...extra])];
    return extra;
  }
  function canceledOn(k) {
    const wd = dow(k), out = new Set(), add = (c) => cxIds(c, wd).forEach((i) => out.add(i));
    events.forEach((e) => { if (e.date === k && e.cancels) add(e.cancels); });
    monthly.forEach((m) => { if (m.title && m.cancels && moOn(m, k)) add(m.cancels); });
    changes.forEach((c) => { if (c.date === k) add(c); });
    return out;
  }
  const andList = (a) => (a.length > 1 ? a.slice(0, -1).join(", ") + " & " + a[a.length - 1] : a[0] || "");
  // "Replaces all regular Wednesday evening activities" (cxLine with CX_WORD "all")
  function cxLine(c, wd, e) {
    if (!c) return "";
    const ids = cxIds(c, wd);
    if (!ids.length) return "";
    const its = weekly.filter((w) => ids.includes(w.id)).sort((a, b) => (a.start || "").localeCompare(b.start || "")), n = its.map((w) => w.title);
    const part = c.part || partOfDay(e && e.start) || (its.length && its.every((w) => partOfDay(w.start) === partOfDay(its[0].start)) ? partOfDay(its[0].start) : "");
    const main = weekly.filter((w) => w.dow === wd && !isSideAct(w) && (!part || partOfDay(w.start) === part)).map((w) => w.id);
    const coversMain = c.mode === "all" || c.mode === "main" || (main.length > 0 && main.every((i) => ids.includes(i)));
    if (!coversMain) return "Replaces " + andList(n);
    const parts = new Set(its.map((w) => partOfDay(w.start)).filter(Boolean));
    const pd = parts.size === 1 ? [...parts][0] : parts.size ? "" : partOfDay(e && e.start);
    return "Replaces all regular " + DAYNAMES[wd] + (pd ? " " + pd : "") + " activities";
  }

  // ---- labels on weekly activities (attachOK / mainWorshipId / labelsFor) ----
  const attachOK = (e) => {
    if (!e.attach) return false;
    const w = weekly.find((x) => x.id === e.attach);
    return !!w && w.dow === dow(e.date) && !canceledOn(e.date).has(w.id);
  };
  const sun = weekly.filter((w) => w.dow === 0);
  const mw = sun.find((w) => w.id === "worship") || sun.find((w) => evCats(w).includes("worship") && (w.start || "") >= "10:00" && (w.start || "") <= "12:30") || sun.find((w) => /worship/i.test(w.title || ""));
  const MAIN = mw ? mw.id : "";
  function labelsFor(wid, k) {
    const out = events.filter((e) => e.date === k && e.attach === wid).map((e) => e.title);
    if (wid && wid === MAIN) {
      const b = bulletins.find((x) => x.d && x.d.slice(0, 10) === k && x.t);
      if (b && !out.some((t) => t.trim().toLowerCase() === b.t.trim().toLowerCase())) out.unshift(b.t);
    }
    return out;
  }

  // ---- writing the feed ----
  const esc = (s) => String(s || "").replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r/g, "").replace(/\n/g, "\\n");
  const stamp = now.toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "");
  const local = (k, hm) => k.replace(/-/g, "") + "T" + hm.replace(":", "") + "00";
  const plusHour = (k, hm) => { const [h, m] = hm.split(":").map(Number); return h >= 23 ? [addDays(k, 1), String(h - 23).padStart(2, "0") + ":" + String(m).padStart(2, "0")] : [k, String(h + 1).padStart(2, "0") + ":" + String(m).padStart(2, "0")]; };
  const items = [];
  function add(uid, k, title, start = "", end = "", loc = "", desc = "", url = "") {
    const L = ["BEGIN:VEVENT", "UID:" + uid + "@rockyhockbaptistchurch.org", "DTSTAMP:" + stamp];
    if (start) {
      const [ek, et] = end && end > start ? [k, end] : plusHour(k, start);
      L.push("DTSTART;TZID=" + TZ + ":" + local(k, start), "DTEND;TZID=" + TZ + ":" + local(ek, et));
    } else {
      L.push("DTSTART;VALUE=DATE:" + k.replace(/-/g, ""), "DTEND;VALUE=DATE:" + addDays(k, 1).replace(/-/g, ""), "TRANSP:TRANSPARENT");
    }
    L.push("SUMMARY:" + esc(title));
    if (loc) L.push("LOCATION:" + esc(loc));
    const body = [String(desc || "").trim(), url].filter(Boolean).join("\n\n");
    if (body) L.push("DESCRIPTION:" + esc(body));
    if (url) L.push("URL:" + url);
    L.push("END:VEVENT");
    items.push({ s: k + (start || "") + title, L });
  }

  const today = todayNY(now);
  let y = +today.slice(0, 4), mo = +today.slice(5, 7) - 2;
  if (mo < 1) { mo += 12; y--; }
  const first = y + "-" + String(mo).padStart(2, "0") + "-01";
  let ly = +today.slice(0, 4), lm = +today.slice(5, 7) + 12;
  while (lm > 12) { lm -= 12; ly++; }
  const last = ly + "-" + String(lm).padStart(2, "0") + "-" + String(dim(ly, lm)).padStart(2, "0");

  for (let k = first; k <= last; k = addDays(k, 1)) {
    const wd = dow(k), cx = canceledOn(k);
    // one-time events (an event attached to a weekly activity shows as its label instead)
    for (const e of events) {
      if (e.date !== k || !e.title || attachOK(e)) continue;
      const desc = [cxLine(e.cancels, wd, e), e.desc || ""].filter(Boolean).join("\n");
      add("e-" + e.id, k, e.title, e.start || "", e.end || "", e.loc || "", desc, e.url || "");
    }
    // monthly events
    for (const m of monthly) {
      if (!m.title || !moOn(m, k)) continue;
      const mv = moMove(m, k);
      let s = m.start || "", en = m.end || "";
      if (mv && mv.start) { s = mv.start; en = mv.end || ""; }
      const desc = [cxLine(m.cancels, wd, { start: s }), m.note || ""].filter(Boolean).join("\n");
      add("m-" + m.id + "-" + k, k, m.title, s, en, m.loc || "", desc);
    }
    // weekly activities, minus canceled ones, with one-date changes and labels
    for (const w of weekly) {
      if (w.dow !== wd || cx.has(w.id)) continue;
      let s = w.start || "", en = w.end || "", loc = w.loc || "";
      const ov = overrides.find((o) => o.wid === w.id && o.date === k);
      if (ov) { if (ov.start) { s = ov.start; en = ov.end || ""; } if (ov.loc) loc = ov.loc; }
      const labels = labelsFor(w.id, k);
      add("w-" + w.id + "-" + k, k, w.title + (labels.length ? " – " + labels.join(", ") : ""), s, en, loc, w.note || "");
    }
    // schedule changes (holiday weeks, weather and other cancellations)
    for (const c of changes) {
      if (c.date !== k) continue;
      const ids = cxIds(c, wd), n = weekly.filter((w) => ids.includes(w.id)).map((w) => w.title);
      if (!n.length) continue;
      const t = c.mode === "all" ? "No Regular " + DAYNAMES[wd] + " Activities" : n.length === 1 ? n[0] + " Canceled" : "Some " + DAYNAMES[wd] + " Activities Canceled";
      add("c-" + c.id, k, t, "", "", "", [c.note || "", c.mode === "all" ? "" : "Canceled: " + andList(n)].filter(Boolean).join("\n"));
    }
  }
  items.sort((a, b) => (a.s < b.s ? -1 : a.s > b.s ? 1 : 0));

  const head = [
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Rocky Hock Baptist Church//Church Calendar//EN",
    "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
    "X-WR-CALNAME:" + esc(NAME), "X-WR-TIMEZONE:" + TZ,
    "X-WR-CALDESC:" + esc(NAME + ", " + ADDRESS + ". Full calendar: " + SITE),
    "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H",
    // Eastern Time, with the US daylight saving rules in use since 2007
    "BEGIN:VTIMEZONE", "TZID:" + TZ,
    "BEGIN:DAYLIGHT", "TZOFFSETFROM:-0500", "TZOFFSETTO:-0400", "TZNAME:EDT", "DTSTART:20070311T020000", "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU", "END:DAYLIGHT",
    "BEGIN:STANDARD", "TZOFFSETFROM:-0400", "TZOFFSETTO:-0500", "TZNAME:EST", "DTSTART:20071104T020000", "RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU", "END:STANDARD",
    "END:VTIMEZONE",
  ];
  const lines = [...head, ...items.flatMap((i) => i.L), "END:VCALENDAR"];
  return { text: lines.map(fold).join("\r\n") + "\r\n", count: items.length, first, last };
}

// Wrap long lines at 75 bytes, as the calendar standard requires.
const enc = new TextEncoder();
function fold(line) {
  if (enc.encode(line).length <= 75) return line;
  const parts = [];
  let cur = "", size = 0;
  for (const ch of line) {
    const n = enc.encode(ch).length;
    if (size + n > (parts.length ? 74 : 75)) { parts.push(cur); cur = ""; size = 0; }
    cur += ch; size += n;
  }
  parts.push(cur);
  return parts.join("\r\n ");
}

// The /calendar.ics response. ASSETS serves data/site.json from the repository.
export async function serveCalendar(request, env, url) {
  const r = await env.ASSETS.fetch(new Request(new URL("/data/site.json", url.origin)));
  if (!r.ok) return new Response("Calendar unavailable", { status: 503, headers: { "Retry-After": "600" } });
  const feed = calendarFeed(await r.json());
  return new Response(request.method === "HEAD" ? null : feed.text, {
    headers: {
      "Content-Type": "text/calendar; charset=utf-8",
      "Content-Disposition": 'inline; filename="RHBC Calendar.ics"',
      "Cache-Control": "public, max-age=900",
      "Access-Control-Allow-Origin": "*",
    },
  });
}
