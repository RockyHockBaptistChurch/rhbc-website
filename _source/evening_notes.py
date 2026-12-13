"""Evening and weekday recordings: details from that week's bulletin.

Worship Services matches a bulletin's Message only to the Sunday morning recording. Recordings saved after 3 PM
(revival nights, Christmas programs, Christmas Eve, Good Friday) get their details here instead: the event's name
and speaker, read from the "This Week at RHBC" list on page 1 of that week's bulletin (or, if that week has no
bulletin, the "Next Week" list of the bulletin before it).

    python3 _source/evening_notes.py [repository root]

Writes data/evenings.json: {videoId: {"t": "Revival", "by": "Rev. Keith Nuckolls", "src": "20261004"}}, plus "title"
when the bulletin gives one after a dash ("Children's Christmas Musical – Christmas in the Chaos").
"t" is the Special Day (the red label above the service, and a choice in Special Service), "by" the Speaker:
the evangelist for revival nights, or the group for a choir program ("Children's Choir", "Handbell Choir"). Without a title
the service keeps "Sunday Evening Service" and so on. Staff details in svcNotes (Edit Details)
take priority over this file. Needs pdftotext (poppler-utils).
"""
import datetime, json, os, re, subprocess, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']
# a day heading: "Sunday, October 4", "Monday - Wednesday, October 5 - 7", "*Tues., Dec. 24th"
DAY = re.compile(r'^\*?\s*(?:Sun|Mon|Tue|Wed|Thu|Fri|Sat)[a-z]*\.?(?:\s*[-–]\s*(?:Sun|Mon|Tue|Wed|Thu|Fri|Sat)[a-z]*\.?)?,?\s+'
                 r'([A-Z][a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:\s*[-–]\s*(?:([A-Z][a-z]+)\.?\s+)?(\d{1,2}))?')
# a time line: "6 PM – Revival with ...", "5:30 – 7 PM - ...", "10 AM - ..."
TIME = re.compile(r'^(\d{1,2})(?::(\d\d))?\s*(AM|PM)?\s*(?:[-–]\s*\d{1,2}(?::\d\d)?\s*)?(AM|PM)\s*[-–]\s*(.+)$', re.I)
SKIP = re.compile(r'\b(meal|supper|dinner|breakfast|practice|rehearsal|meeting|mtg|reserved|set ?up|clean ?up|class|circle|party|sunday school|bible study|deep dive|worship seeds|ga.s|ra.s|mission friends|drill)\b', re.I)
PLACE = re.compile(r'\s*[-–]\s*(?:(?:everyone|adults|all)(?: meets?)? in\b.*$|(?:in )?(?:the )?(?:rhbc )?(?:sanctuary|special function room|s\.\s*f\.\s*room|fellowship hall|gym|multi-purpose building|mp bldg\.?|youth suite|senior adult building)\b.*$)', re.I)
GROUP = re.compile(r"\b((?:Children's|Sanctuary|Adult|Youth|Senior Adult) Choirs?|Handbell Choir|Praise Band|Heaven's Bells)\b")
TITLE_SMALL = {'a', 'an', 'and', 'at', 'for', 'in', 'of', 'on', 'or', 'the', 'to', 'with'}


def month(name):
    name = (name or '').lower()[:3]
    return next((i for i, m in enumerate(MONTHS, 1) if m.startswith(name)), None) if name else None


def page1(day):
    f = os.path.join(ROOT, 'bulletins', str(day.year), f'{day:%Y%m%d} RHBC Bulletin.pdf')
    if not os.path.exists(f):
        return None
    return subprocess.run(['pdftotext', '-layout', '-f', '1', '-l', '1', f, '-'], capture_output=True, text=True).stdout


def entries(bday, text):
    """(date, minutes after midnight, text) for every timed line in the left column."""
    out, days, joined = [], [], True
    for raw in text.split('\n'):
        if not raw.strip():
            continue
        lead = len(raw) - len(raw.lstrip())
        if lead > 12:  # right-hand columns
            continue
        seg = re.split(r'\s{3,}', raw.strip())[0].strip()
        m = DAY.match(seg)
        if m:
            m1 = month(m.group(1))
            if not m1:
                continue
            m2 = month(m.group(3)) or m1
            y = bday.year + (1 if m1 < bday.month - 6 else 0) - (1 if m1 > bday.month + 6 else 0)
            try:
                d1 = datetime.date(y, m1, int(m.group(2)))
                d2 = datetime.date(y + (1 if m2 < m1 else 0), m2, int(m.group(4) or m.group(2)))
            except ValueError:
                days = []
                continue
            days = [d1 + datetime.timedelta(i) for i in range(max(0, (d2 - d1).days) + 1)][:7]
            continue
        m = TIME.match(seg)
        if m and days:
            h, mi = int(m.group(1)), int(m.group(2) or 0)
            if (m.group(3) or m.group(4)).upper() == 'PM' and h < 12:
                h += 12
            for d in days:
                out.append([d, h * 60 + mi, m.group(5).strip()])
            joined = False
            continue
        # one continued line ("Cantata") belongs to the entry above it, unless that entry already ends with
        # its place ("... - Sanctuary"), when the indented line is a separate note
        if out and lead > 0 and not joined and not re.match(r'^\(', seg) and not re.search(r'\s[-–]\s+\S', out[-1][2]):
            last = out[-1][2]
            for e in out:
                if e[2] is last:
                    e[2] = last + ' ' + seg
            joined = True
    return out


def tidy(text):
    text = re.sub(r'[“”"]', '', text).strip(' -–')
    text = PLACE.sub('', text).strip(' -–,')
    words = text.split()
    return ' '.join(w if (i and w.lower() in TITLE_SMALL) or not w[:1].islower() else w[:1].upper() + w[1:] for i, w in enumerate(words))


def main():
    videos = json.load(open(os.path.join(ROOT, 'data', 'services.json')))['videos']
    site = json.load(open(os.path.join(ROOT, 'data', 'site.json')))
    morning = {b['d'][:10]: b for b in site.get('bulletins', []) if b.get('d')}
    cache, result = {}, {}
    for v in videos:
        if not re.match(r'^\d+$', v.get('id', '')) or not v.get('time') or int(v['time'][:2]) < 15:
            continue
        d = datetime.date.fromisoformat(v['date'])
        sunday = d - datetime.timedelta((d.weekday() + 1) % 7)
        hh, mm = map(int, v['time'].split(':'))
        start = hh * 60 + mm - int(v.get('dur') or 0) // 60  # recordings are saved when the stream ends
        found = None
        for bday in (sunday, sunday - datetime.timedelta(7)):
            if bday not in cache:
                t = page1(bday)
                cache[bday] = entries(bday, t) if t else None
            if cache[bday] is None:  # no bulletin that week: try the week before's "Next Week" list
                continue
            near = [e for e in cache[bday] if e[0] == d and not SKIP.search(e[2])]
            best = min(near, key=lambda e: abs(e[1] - start), default=None)
            if best and abs(best[1] - start) <= 75:
                found = (bday, best)
            break
        if not found:
            continue
        bday, (_, _, text) = found
        by = ''
        m = re.search(r'\s+with\s+((?:Rev|Dr|Pastor|Bro|Mr|Mrs|Ms)\.?\s+[A-Z][\w.\'’ -]+)$', text)
        if m:
            by, text = m.group(1).strip(), text[:m.start()]
        # the spellings staff use in Edit Details, so the Speaker and Special Service choices match:
        # straight apostrophes, "Handbell Choir", and "Children's Choir Christmas Musical"
        name = tidy(text).replace('’', "'")
        name = re.sub(r'\bHand ?bell\b', 'Handbell', name, flags=re.I)
        # "Children's Christmas Musical – Christmas in the Chaos": the part after the dash is the program's title
        title = ''
        m = re.match(r'^(.+?)\s+–\s+(.+)$', name)  # an en dash only; a hyphen is part of the name
        if m:
            name, title = m.group(1).strip(), m.group(2).strip()
        name = re.sub(r"^Children's (?:Choir )?Christmas (?:Program|Musical)$", "Children's Choir Christmas Musical", name)
        if not name:
            continue
        # a choir program: the program is the Special Day, the group is the Speaker ("Children's Choir")
        g = GROUP.search(name)
        if not by and g:
            by = g.group(1)
        # the Sanctuary Choir's Christmas program is always "Christmas Cantata" (Sam's choice, December 8, 2026;
        # bulletins say "Christmas Program" or "Christmas Cantata")
        if re.match(r'^Sanctuary Choir Christmas (?:Program|Cantata|Musical)$', name):
            name = 'Christmas Cantata'
        # the Handbell Choir's December program is always "Handbell Choir Christmas Program" (Sam's choice,
        # December 13, 2026; the December 13, 2026 bulletin says only "Handbell Choir Program")
        if d.month == 12 and re.match(r'^Handbell Choir (?:Christmas )?(?:Program|Concert)$', name):
            name = 'Handbell Choir Christmas Program'
        # revival nights without a name: the evangelist who preached that Sunday morning
        if not by and 'revival' in name.lower():
            b = morning.get(sunday.isoformat()) or {}
            sun_lines = [e for e in (cache.get(sunday) or []) if e[0] == sunday and e[1] < 13 * 60]
            if 'revival' in (b.get('t') or '').lower() or any('revival' in e[2].lower() for e in sun_lines):
                by = ((b.get('s') or {}).get('by') or '').strip()
        result[v['id']] = {k: x for k, x in (('t', name), ('title', title), ('by', by), ('src', f'{bday:%Y%m%d}')) if x}
    path = os.path.join(ROOT, 'data', 'evenings.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write('\n')
    print(f'{len(result)} evening and weekday recordings with details -> {path}')


if __name__ == '__main__':
    main()
