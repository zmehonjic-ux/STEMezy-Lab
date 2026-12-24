"""Pilot C. Group allocation and feedback are decided on the server."""
import csv
import json
import secrets
import time
from io import StringIO
from error_patterns import SUBSTITUTE
from lesson import NONE, grade
from questions import KINDS, deal

VERSION = 'pilot-c-2'  # saved with every entry. Raise it whenever a message or a rule changes.
NOT_YET = 'The answer is not correct or not complete yet.'  # both groups read this first
RECHECK = 'Check every step of your work.'  # general advice when there is no value to substitute

def allocate(n):
    rng = secrets.SystemRandom()
    arms = list('AB' * (n // 2))
    if n % 2:
        arms.append(rng.choice('AB'))
    rng.shuffle(arms)
    hands = deal(n, 8, rng)
    for index in (3, 6):
        deck = rng.sample(KINDS[index], len(KINDS[index]))
        for i, hand in enumerate(hands):
            pool = [x for x in deck if x not in hand[index]]
            card = next((x for x in pool if x not in [h[-1][0] for h in hands[:i]]), pool[0])
            hand.append([card])
    return zip(arms, hands)

def phase(q):
    return 'baseline' if q < 3 else 'practice' if q < 8 else 'transfer'

def last(p):
    """No other attempt follows on this question."""
    return phase(p.question) != 'practice' or p.retries > 0

def stamp(p, started, cue='none', lead=''):
    """Complete the newest entry. The lead is what the learner read before the message."""
    now = time.time()
    p.log[-1].update(at=round(now,3), elapsed_ms=max(0, round((now-started)*1000)),
                     attempt=p.retries+1, cue=cue, lead=lead, app=VERSION)

def skip(p, started):
    p.record('skip', 'skipped')
    stamp(p, started)
    p.question += 1
    p.retries = 0
    return 'recorded'

def answer(p, item, value, arm, started):
    v = grade(item, [value])
    q = p.question
    correct = v.status == 'correct'
    retry = not correct and not last(p)
    specific = retry and arm == 'B' and (v.targeted or v.status == 'missing')
    general = RECHECK if value == NONE else SUBSTITUTE
    feedback = v.message if specific else general if retry else ''
    p.record('answer', v.status, value, v.causes, v.note, feedback, targeted=specific)
    stamp(p, started, 'targeted' if specific else 'general' if retry else 'none', NOT_YET if retry else '')
    p.attempts += 1
    if retry:
        p.hints.add(q)
        p.retries += 1
    else:
        p.first += int(correct and not p.retries)
        p.question += 1
        p.solved += int(correct)
        p.retries = 0
    return 'wrong' if retry else 'recorded'

def entry(e):
    return 'no real solutions' if e['value'] == NONE else 'x = '+e['value']

def report(db, trial, seats, exercise, blind=False):
    buf = StringIO(newline='')
    w = csv.writer(buf, delimiter=';')
    head = ['session','code','question','equation','attempt','entry']
    w.writerow(head + (['teacher_first_error','confidence'] if blind else
        ['arm','phase','result','possible_causes','feedback','message_en','elapsed_ms','unix_time',
         'survey_1','survey_2','survey_3','survey_4','survey_5','comment','app_version']))
    for row,p in seats:
        code = row['code']
        arm, survey = db.execute('SELECT arm,survey FROM pilot WHERE code=?',(code,)).fetchone()
        ratings, comment = json.loads(survey) if survey else (['']*5,'')
        for q in range(10):
            item = exercise(row,q,0)
            events = [e for e in p.log if e['question']==q]
            for e in events or [None]:
                base = [trial,code,q+1,item.prompt,e['attempt'] if e else '', entry(e) if e else '']
                if blind:
                    w.writerow(base + ['',''])
                    continue
                details = [e['status'],','.join(e['causes']),e['cue'],f"{e.get('lead','')} {e['message']}".strip(),e['elapsed_ms'],e['at']] if e else ['unanswered','','','','','']
                w.writerow(base+[arm,phase(q)]+details+(ratings+['Text: '+comment if comment else ''] if q==0 and (not events or e is events[0]) else ['']*6)
                           +[e.get('app','') if e else ''])
    return '\ufeff'+buf.getvalue()
