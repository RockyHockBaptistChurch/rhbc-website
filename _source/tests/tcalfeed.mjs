// Checks the Subscribe to Calendar feed (_worker/calendar.js) against the real data (run from the repository root):
// node _source/tests/tcalfeed.mjs
import worker from "../../_worker/index.js";
import { calendarFeed } from "../../_worker/calendar.js";
import fs from "fs";
let fails = 0;
const ok = (c, m) => { if (!c) { fails++; console.log("FAIL", m); } else console.log("ok  ", m); };
const data = fs.readFileSync("data/site.json", "utf8"), st = JSON.parse(data);
const f = calendarFeed(st);
ok(f.text.startsWith("BEGIN:VCALENDAR\r\n") && f.text.endsWith("END:VCALENDAR\r\n"), "feed starts and ends correctly");
ok(f.count > 300, "feed has events: " + f.count + " (" + f.first + " to " + f.last + ")");
ok(f.text.split("\r\n").every((l) => new TextEncoder().encode(l).length <= 75), "every line is 75 bytes or less");
ok((f.text.match(/BEGIN:VEVENT/g) || []).length === (f.text.match(/END:VEVENT/g) || []).length, "events open and close");
// a made-up week: Cancel All Evening Activities keeps practices, a schedule change cancels a day, labels and one-date changes
const w = [
  { id: "ss", title: "Sunday School", dow: 0, start: "09:45" }, { id: "worship", title: "Morning Worship", dow: 0, start: "11:00", end: "12:00" },
  { id: "seeds", title: "Worship Seeds", dow: 3, start: "19:00" }, { id: "choir", title: "Choir Practice", dow: 3, start: "20:00" },
  { id: "mw", title: "Mission Friends", dow: 3, start: "19:00", loc: "Room 4" },
];
const t = calendarFeed({
  weekly: w,
  events: [{ id: "e1", title: "Live Nativity", date: "2027-01-06", start: "19:00", end: "20:30", cancels: { mode: "main", part: "evening" } },
           { id: "e2", title: "Special Offering", date: "2027-01-10", attach: "worship" }],
  bulletins: [{ d: "2027-01-10", t: "Senior Adults Sunday" }],
  schedChanges: [{ id: "c1", date: "2027-01-13", mode: "all", note: "Snow" }],
  overrides: [{ wid: "mw", date: "2027-01-20", start: "18:30", loc: "Gym" }],
  monthly: [{ id: "m1", title: "Baptist Men's Breakfast", mode: "nth", n: 2, dow: 0, start: "08:00" }],
}, new Date("2026-12-20T12:00:00Z")).text;
const on = (day) => t.split("BEGIN:VEVENT").filter((e) => e.includes(":" + day)).map((e) => (e.match(/SUMMARY:(.*)/) || [])[1]);
ok(JSON.stringify(on("20270106").sort()) === JSON.stringify(["Choir Practice", "Live Nativity"]), "Cancel All Evening Activities keeps the practice: " + on("20270106"));
ok(t.includes("Replaces all regular Wednesday evening activities"), "replaced activities named in the event's details");
ok(on("20270110").includes("Morning Worship – Senior Adults Sunday\\, Special Offering"), "labels on Morning Worship: " + on("20270110"));
ok(on("20270110").includes("Baptist Men's Breakfast"), "monthly event on the 2nd Sunday");
ok(JSON.stringify(on("20270113")) === JSON.stringify(["No Regular Wednesday Activities"]), "schedule change cancels the day: " + on("20270113"));
ok(/DTSTART;TZID=America\/New_York:20270120T183000[\s\S]*?LOCATION:Gym/.test(t), "one-date change of time and place");
ok(/DTSTART;TZID=America\/New_York:20270106T190000\r\nDTEND;TZID=America\/New_York:20270106T203000/.test(t), "Eastern time with end time");
// through the Worker
const ASSETS = { fetch: async (r) => new URL(r.url).pathname === "/data/site.json" ? new Response(data, { headers: { "Content-Type": "application/json" } }) : new Response("x") };
let r = await worker.fetch(new Request("https://rockyhockbaptistchurch.org/calendar.ics"), { ASSETS });
ok(r.status === 200 && r.headers.get("Content-Type").startsWith("text/calendar") && (await r.text()).includes("X-WR-CALNAME:Rocky Hock Baptist Church"), "/calendar.ics served by the Worker");
r = await worker.fetch(new Request("https://www.rockyhockbaptistchurch.org/calendar.ics", { redirect: "manual" }), { ASSETS });
ok(r.status === 301 && r.headers.get("Location") === "https://rockyhockbaptistchurch.org/calendar.ics", "www address forwards to the feed");
console.log(fails ? fails + " FAILED" : "all passed");
process.exit(fails ? 1 : 0);
