const $ = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const learner = Number(params.get('learner'));
const report = params.get('report') === '1';
const endpoint = '/api/readiness/' + learner + (report ? '?report=true' : '');
let state, busy = false;
$('identity').textContent = 'QUADRATIC EQUATIONS / A0' + (learner + 1);
if (report) {
  $('title').textContent = 'Readiness report';
  $('intro').textContent = 'Ungraded, without hints. Ask the learner to explain their steps before drawing conclusions.';
  $('resume').href = '/readiness?learner=' + learner;
}

function panel(title, lines) {
  const article = document.createElement('article');
  for (const [i, line] of [title, ...lines].entries()) {
    const node = document.createElement(i ? 'p' : 'h2');
    node.textContent = line;
    article.append(node);
  }
  $('results').append(article);
}

function draw(s) {
  $('results').replaceChildren();
  $('reset').hidden = !report || !s.index;
  $('resume').hidden = !report || !s.prompt;
  $('card').hidden = report || !s.prompt;
  if (s.prompt) {
    const position = s.phase + ' · ' + s.position + ' of ' + s.total;
    if (report) {
      $('message').textContent = 'Next question · ' + position + '. Evidence appears after completion.';
      return;
    }
    $('position').textContent = position;
    $('prompt').textContent = s.prompt;
    $('format').textContent = s.format || (s.roots ? 'Enter all solutions, separated by ;' : 'Enter a number or fraction');
    $('response').value = '';
    $('response').focus();
  } else if (report) {
    for (const row of s.rows) {
      panel(row.skill + ' · ' + row.action, [...row.evidence, row.hypothesis].filter(Boolean));
    }
  } else {
    $('intro').hidden = true;
    $('message').textContent = 'Check complete. Return to the classroom for practice.';
    if (s.reminders.length) panel('Before you practise', s.reminders);
    if (s.uncertain) panel('Next step', ['Work through a fresh example with your teacher.']);
    if (!s.reminders.length && !s.uncertain) panel('Ready to practise', ['You can skip the review.']);
  }
}

async function send(action) {
  if (busy) return;
  busy = true;
  $('message').textContent = '';
  const controls = document.querySelectorAll('button, input');
  controls.forEach(el => el.disabled = true);
  try {
    const res = await fetch(endpoint, action ? {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({revision: state.revision, index: state.index, ...action})
    } : {cache: 'no-store'});
    const data = await res.json();
    if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Check your entry.');
    state = data;
    draw(state);
  } catch (error) {
    $('message').textContent = error.message;
  } finally {
    busy = false;
    controls.forEach(el => el.disabled = false);
    if (!$('card').hidden) $('response').focus();
  }
}

$('entry').onsubmit = e => {
  e.preventDefault();
  send({answer: $('response').value});
};
$('skip').onclick = () => send({answer: null});
$('reset').onclick = () => {
  if (confirm('Erase this learner’s readiness responses and restart?')) send({answer: null, reset: true});
};
send();
