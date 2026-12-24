const CAUSES = {
  'sign-b': 'sign of −b', 'denominator': 'division by 2a', 'root-of-d': 'D instead of √D',
  'sign-4ac': 'sign of 4ac', 'order': 'order of operations', 'square-b': 'value of b²',
  'one-wrong': 'one value wrong', 'one-missing': 'one solution missing'
};
const RESULTS = {
  correct: 'Correct', wrong: 'Not yet', missing: 'One solution found', right: 'Step correct',
  retry: 'Step not yet', hint: 'Hint opened', solution: 'Solution opened'
};
const LATE = 180; // seconds without an entry before the row stands out
let state, selected = null, timer;

function cells(tr, values) {
  values.forEach((value, i) => {
    const cell = tr.cells[i] || tr.insertCell();
    if (value instanceof Node) {
      if (cell.firstChild !== value) cell.replaceChildren(value);
    } else if (cell.textContent !== String(value)) cell.textContent = value;
  });
}

function button(text, className, action) {
  const node = document.createElement('button');
  node.type = 'button';
  node.textContent = text;
  node.className = className;
  node.onclick = action;
  return node;
}

function draw() {
  const {trial, trials, addresses, port, pin} = state;
  $('desk').hidden = false;
  $('lock').hidden = true;
  $('questions').max = state.most;
  $('running').hidden = !trial?.open;
  $('results').hidden = !trial;
  $('past').hidden = !trials.length;
  if (trial?.open) connect(addresses, port, pin);
  if (trial) results(trial);
  $('trials').replaceChildren(...trials.map(row => {
    const tr = document.createElement('tr');
    cells(tr, [row.created, row.seats, row.questions, t(row.open ? 'open' : 'closed')]);
    tr.insertCell().append(
      button(t('Show'), 'secondary', () => { choose(null); run(() => api('/api/desk?trial=' + row.id)); }),
      ...(row.open ? [] : [button(t('Open again'), 'secondary', () => run(() => api(`/api/desk/trials/${row.id}/open`, {})))]),
      button(t('Delete'), 'remove', () => remove(row.id)));
    return tr;
  }));
}

function connect(addresses, port, pin) {
  const known = [...$('host').options].map(option => option.value).join();
  if (known !== addresses.join()) $('host').replaceChildren(...addresses.map(address => new Option(address)));
  const host = $('host').value;
  $('offline').hidden = !!host;
  $('connect').hidden = !host;
  if (!host) return;
  $('choice').hidden = addresses.length < 2;
  $('address').textContent = `http://${host}:${port}`;
  $('elsewhere').textContent = t('Open {address} there and enter the PIN {pin}. Keep the PIN away from the projector.',
    {address: `http://${host}:${port}/teacher`, pin});
  const picture = $('large').href = '/teacher/qr.svg?host=' + host;
  if ($('qr').getAttribute('src') !== picture) $('qr').src = picture;
  $('qr').alt = $('address').textContent;
  $('slips').href = `/teacher/slips?trial=${state.trial.id}&host=${host}`;
}

function results(trial) {
  const research = trial.questions === 10;
  $('blindPanel').hidden = $('export').hidden = false;
  $('blindPanel').hidden = !research;
  $('export').hidden = research;
  $('data').href = '/api/desk/trials/' + trial.id + '/pilot.csv';
  $('blind').href = $('data').href + '?blind=true';
  $('surveys').textContent = 'Ankete ' + (state.surveys || 0) + ' / ' + trial.seats;
  $('export').href = `/api/desk/trials/${trial.id}/answers.csv`;
  const rows = $('rows');
  if (rows.dataset.trial !== String(trial.id)) {
    rows.dataset.trial = trial.id;
    rows.replaceChildren();
  }
  state.seats.forEach((seat, i) => {
    const tr = rows.rows[i] || rows.insertRow();
    const code = tr.querySelector('button') || button(seat.code, '', () => choose(seat.code));
    code.setAttribute('aria-pressed', seat.code === selected);
    const done = seat.question >= trial.questions;
    const idle = seat.idle === null ? '' : seat.idle < 60 ? t('now') : t('{n} min ago', {n: Math.floor(seat.idle / 60)});
    code.disabled = research;
    tr.dataset.late = !!trial.open && !done && seat.idle > LATE;
    cells(tr, [code, (done ? '✓ ' : '') + Math.min(seat.question + 1, trial.questions) + ' / ' + trial.questions, seat.solved, seat.first,
      seat.attempts, seat.hints, seat.worked, idle, research ? "—" : t(seat.advice)]);
  });
  const {question, general} = state.mistakes;
  $('mistakes').hidden = research || !(question.all + general.all + state.slips.length);
  $('asked').textContent = t('After a question about the mistake: {fixed} of {all} corrected in the next answer, without other help.', question);
  $('advised').textContent = t('After the general advice to substitute: {fixed} of {all}.', general);
  $('asked').hidden = !question.all;
  $('advised').hidden = !general.all;
  $('slipsSeen').hidden = !state.slips.length;
  $('causes').replaceChildren(...state.slips.map(([cause, learners]) => {
    const line = document.createElement('li');
    line.textContent = `${t(CAUSES[cause])}: ${learners}`;
    return line;
  }));
}

async function choose(code) {
  selected = code;
  $('learner').hidden = !code;
  for (const node of $('rows').querySelectorAll('button')) node.setAttribute('aria-pressed', node.textContent === code);
  if (code) await run(showAnswers, false);
}

async function showAnswers() {
  const code = selected;
  const list = await api(`/api/desk/trials/${state.trial.id}/answers/${code}`);
  if (code !== selected) return;
  $('whose').textContent = t('Answers for code {code}', {code});
  $('none').hidden = list.length > 0;
  $('entries').parentElement.hidden = !list.length;
  $('entries').replaceChildren(...list.reverse().map(entry => {
    const tr = document.createElement('tr');
    const [label, value] = entry.kind === 'step' ? entry.value.split(': ') : ['', entry.value];
    const typed = (value || '').replaceAll('-', '−');
    const equation = document.createElement('div');
    const solution = document.createElement('small');
    equation.textContent = `${entry.question + 1}. ${entry.equation}` + (entry.version ? ` (${t('similar')})` : '');
    solution.textContent = entry.solution;
    equation.append(solution);
    cells(tr, [new Date(entry.at * 1000).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit', second: '2-digit'}),
      equation,
      label ? `${t(label)}: ${typed}` : typed && 'x = ' + typed,
      t(RESULTS[entry.status || entry.kind]),
      entry.status === 'right' || entry.status === 'correct' ? '' : t(entry.message),
      entry.causes.map(cause => t(CAUSES[cause])).join(', ')]);
    return tr;
  }));
}

// Run a request, redraw, and show an error in plain words.
async function run(request, redraw = true) {
  try {
    const result = await request();
    if (redraw) {
      state = result;
      draw();
    }
    $('notice').textContent = '';
    return true;
  } catch (error) {
    if (error.status === 401) {
      $('desk').hidden = true;
      $('lock').hidden = false;
      if (state || $('pin').value) $('notice').textContent = error.message;
    } else $('notice').textContent = error.message;
    $('notice').className = 'error';
    return false;
  }
}

async function refresh() {
  clearTimeout(timer);
  if (!document.hidden && state?.trial?.open) {
    const {id} = state.trial;
    await run(async () => {
      const fresh = await api('/api/desk?trial=' + id);
      return state.trial?.id === id ? fresh : state;
    });
    if (selected && state.trial) await run(showAnswers, false);
  }
  timer = setTimeout(refresh, 4000);
}

function remove(id) {
  if (!confirm(t('Delete this trial and all its answers? This cannot be undone.'))) return;
  choose(null);
  run(() => api('/api/desk/trials/' + id, null, 'DELETE'));
}

$('pilot').onchange = () => {
  const on = $('pilot').checked;
  $('protocol').hidden = !on;
  $('usual').hidden = $('questions').parentElement.hidden = on;
  $('seats').value = on ? 8 : 10;
  if (on) $('learners').value = 'bs';
};
$('plan').onsubmit = async event => {
  event.preventDefault();
  if (state.trials.some(row => row.open) && !confirm(t('A new trial closes the current one. Its answers stay saved. Continue?'))) return;
  choose(null);
  if (await run(() => api('/api/desk/trials', {research: $('pilot').checked, seats: +$('seats').value, questions: +$('questions').value, lang: $('learners').value})))
    scrollTo(0, 0);
};
$('close').onclick = () => {
  if (confirm(t('Close the trial? Learners will no longer be able to answer. You can open it again.')))
    run(() => api(`/api/desk/trials/${state.trial.id}/close`, {}));
};
$('lock').onsubmit = async event => {
  event.preventDefault();
  if (await run(() => api('/api/pin', {pin: $('pin').value}), false)) run(() => api('/api/desk'));
};
$('host').onchange = () => draw();
$('lang').onchange = async () => {
  memory.set('stemezy-desk-language', $('lang').value);
  await speak();
  if (state) draw();
  if (selected) showAnswers();
};

async function speak() {
  translate($('lang').value, await api('/api/words/' + $('lang').value));
}

(async () => {
  const known = {bs: 'bs', hr: 'bs', sr: 'sr'};
  $('lang').value = memory.get('stemezy-desk-language') || known[navigator.language.slice(0, 2)] || 'en';
  $('learners').value = $('lang').value;
  await run(speak, false);
  await run(() => api('/api/desk'));
  refresh();
})();
