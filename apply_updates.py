import re, sys

P = '/root/leave-planner-site/index.html'
s = open(P, encoding='utf-8').read()
orig = s

EDITS = [
# 1 title
('<title>Eight Days, Just Us — Ben &amp; Kate</title>',
 '<title>Three Days, Just Us — Ben &amp; Kate</title>'),

# 2 hero h1
('<h1>Eight days,<br><em>just us.</em></h1>',
 '<h1>Three days,<br><em>just us.</em></h1>'),

# 3 hero paragraph
('<p>I&rsquo;m on leave from 28 December to 10 January. The kids are in childcare on the weekdays &mdash; which means, for the first time in a long while, we get whole days that belong to us. Help me shape them?</p>',
 '<p>I&rsquo;m on leave from 28 December to 10 January, but your leave stops at New Year&rsquo;s &mdash; so our days are three, not eight. The kids are in childcare on the weekdays, which means these three are completely ours. Help me shape them?</p>'),

# 4 pills + update flag
('''      <span class="pill">Mon 28 Dec &ndash; Sun 10 Jan</span>
      <span class="pill">8 weekdays, just the two of us</span>
      <span class="pill">Nothing booked yet</span>
    </div>''',
 '''      <span class="pill">Tue 29 &ndash; Thu 31 Dec</span>
      <span class="pill">3 weekdays, just the two of us</span>
      <span class="pill">Nothing booked yet</span>
    </div>
    <p class="update"><b>Updated 14 Dec</b> &mdash; your leave stops at New Year&rsquo;s, so this is three days, not eight. From 4 January you&rsquo;re back at work and it&rsquo;s Ben&rsquo;s own time. Nothing below is booked.</p>'''),

# 5 the idea, paragraph 2
('<p>Weekends and public holidays are family days. But the eight weekdays, while the kids are at childcare, are ours. I&rsquo;ve sketched a draft below: a few gentle outings close to home (never more than about an hour away, in case childcare calls), balanced with slow days at home. Everywhere&rsquo;s been picked to dodge the school-holiday crowds, or timed for opening when it can&rsquo;t be.</p>',
 '<p>Weekends and public holidays are family days, and from 4 January you&rsquo;re back at work, so the three weekdays between Christmas and New Year&rsquo;s are what we get. I&rsquo;ve sketched a draft below: outings close to home (never more than about an hour away, in case childcare calls), balanced with a slow day at home. Everywhere&rsquo;s been picked to dodge the school-holiday crowds, or timed for opening when it can&rsquo;t be.</p>'),

# 6 calendar lede
('<p class="lede">Two weeks, fourteen days. The pale green ones are for Mika and Jonah; the warm ones are ours to plan.</p>',
 '<p class="lede">Two weeks of leave, three days that are ours. Pale green is Mika and Jonah; warm is us; the dashed outline is Ben on his own once you&rsquo;re back at work.</p>'),

# 7 legend
('''      <span class="c"><i></i>Just us &mdash; kids in childcare</span>
    </div>''',
 '''      <span class="c"><i></i>Just us &mdash; kids in childcare</span>
      <span class="s"><i></i>Ben&rsquo;s own &mdash; Kate back at work</span>
    </div>'''),

# 8 draft plan lede
('<p class="lede">Outing, slow day, outing, slow day &mdash; so no day feels like an obligation. Tap any day to swap what&rsquo;s on it.</p>',
 '<p class="lede">A big day out, a gentle morning, then the city &mdash; one thing per day, so nothing feels like an obligation. Tap any day to swap what&rsquo;s on it.</p>'),

# 9 contenders lede
('<p class="lede">All within about an hour of Carnegie, all checked open on the days they&rsquo;d land. Tell me honestly &mdash; love it, maybe, or skip it. No wrong answers.</p>',
 '<p class="lede">All within about an hour of Carnegie, and checked against the three days we actually have. One is already out: the bathhouse shuts from 25 December to 4 January. Tell me honestly &mdash; love it, maybe, or skip it.</p>'),

# 10 summary kicker
('<p class="kicker" style="color:#d8c9a8">Our eight days</p>',
 '<p class="kicker" style="color:#d8c9a8">Our three days</p>'),

# 11 footer
('<p>Ben &amp; Kate &middot; Carnegie &middot; 28 December &ndash; 10 January</p>',
 '<p>Ben &amp; Kate &middot; Carnegie &middot; 29 &ndash; 31 December</p>'),

# 12 DAYS
('''var DAYS = [
 {id:'2026-12-29', label:'Tue 29 Dec', note:'First day of leave. Ease in.', pick:'home'},
 {id:'2026-12-30', label:'Wed 30 Dec', note:'Morning only — Ben has a Zoom 1:00–2:00pm.', pick:'cranbourne'},
 {id:'2026-12-31', label:'Thu 31 Dec', note:'Daytime ours; New Year’s Eve with family.', pick:'ngv'},
 {id:'2027-01-04', label:'Mon 4 Jan', note:'Cook-together project day.', pick:'home'},
 {id:'2027-01-05', label:'Tue 5 Jan', note:'The big day out.', pick:'peninsula'},
 {id:'2027-01-06', label:'Wed 6 Jan', note:'Midweek calm — or a buffer day at home.', pick:'heide'},
 {id:'2027-01-07', label:'Thu 7 Jan', note:'Phones in lockers, shoulders down.', pick:'bathhouse'},
 {id:'2027-01-08', label:'Fri 8 Jan', note:'Last weekday. Keep it slow, or one more garden.', pick:'home'}
];''',
 '''var DAYS = [
 {id:'2026-12-29', label:'Tue 29 Dec', note:'First day of leave. The big day out.', pick:'peninsula'},
 {id:'2026-12-30', label:'Wed 30 Dec', note:'Morning only — Ben has a Zoom 1:00–2:00pm.', pick:'cranbourne'},
 {id:'2026-12-31', label:'Thu 31 Dec', note:'Daytime ours; New Year’s Eve with family.', pick:'ngv'}
];'''),

# 13 bathhouse closure warning
("""  if(outingId==='bathhouse' && ['2026-12-29','2026-12-30','2026-12-31','2027-01-04'].indexOf(dayId)>-1) return 'Closed that day — reopens Tue 5 Jan';""",
 """  if(outingId==='bathhouse') return 'Closed 25 Dec – 4 Jan — can’t happen this trip';"""),

# 14 bathhouse card
("badge:'Most restorative', title:'Sense of Self bathhouse',",
 "badge:'Closed this trip', title:'Sense of Self bathhouse',"),
("  desc:'Two hours of bathing, sauna and doing absolutely nothing in Collingwood. Small capped sessions, so it never feels busy. Possibly the most grown-up two hours of our year.',",
 "  desc:'Two hours of bathing, sauna and doing absolutely nothing in Collingwood — but it shuts from 25 December to 4 January, so it can’t happen in our window. Keeping it here for the first free day after.',"),

# 15 calendar cells
("['Mon',4,'couple','Just us'],['Tue',5,'couple','Just us'],['Wed',6,'couple','Just us'],['Thu',7,'couple','Just us'],['Fri',8,'couple','Just us'],",
 "['Mon',4,'solo','Ben’s own'],['Tue',5,'solo','Ben’s own'],['Wed',6,'solo','Ben’s own'],['Thu',7,'solo','Ben’s own'],['Fri',8,'solo','Ben’s own'],"),

# 16 CSS
("</style>",
 """.day-cell.solo{background:transparent;border-style:dashed;border-color:var(--line)}
.day-cell.solo b{color:var(--ink-soft)}
.legend .s i{background:transparent;border:1px dashed var(--ink-soft);opacity:.7}
.update{max-width:600px;margin:20px 0 0;padding:12px 16px;border-left:3px solid #f4cfae;border-radius:0 12px 12px 0;background:rgba(20,35,28,.45);font-size:.92rem;color:#f6f1e6}
.update b{font-weight:500;color:#f4cfae}
</style>"""),
]

for old, new in EDITS:
    n = s.count(old)
    if n != 1:
        print(f"FAIL count={n} for: {old[:90]!r}")
        sys.exit(1)
    s = s.replace(old, new)

open(P, 'w', encoding='utf-8').write(s)
print("applied", len(EDITS), "edits;", len(orig), "->", len(s), "bytes")

# leftover checks
for bad in ['eight days', 'Eight days', 'Eight Days', '8 weekdays', 'fourteen days']:
    if bad.lower() in s.lower():
        print("LEFTOVER:", bad)
print("bathhouse refs:", s.count("bathhouse"))
