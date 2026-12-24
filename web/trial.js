let state, active, busy = false;
const boxes = [...document.querySelectorAll('#pair input')];

function show(id) {
  for (const main of document.querySelectorAll('main')) main.hidden = main.id !== id;
  $('leave').hidden = id === 'door';
}

function door(message = '') {
  show('door');
  $('code').value = '';
  $('doorNote').textContent = message;
  $('doorNote').className = message ? 'feedback error' : 'feedback';
}

function draw(status) {
  const fresh = !['wrong', 'missing', 'hint', 'right', 'retry'].includes(status);
  $('leave').textContent = t('Code') + ' ' + state.code;
  if (!state.open || state.question >= state.total) {
    show('end');
    $('endTitle').textContent = state.question >= state.total ? t('Done. Thank you!') : t('The trial is closed. Thank you!');
    $('score').textContent = t('Equations solved: {n} of {total}', {n: state.solved, total: state.total});
    $('survey').hidden = true;
    if (state.pilot && state.open && !state.surveyed) askSurvey(state);
    $('endTitle').focus();
  } else if (state.worked) {
    show('worked');
    $('workedFeedback').textContent = '';
    $('workedEquation').textContent = state.equation;
    $('workedSteps').replaceChildren(...state.worked.steps.map(step => {
      const line = document.createElement('li');
      // Sentences are translated. Formulas may wrap only in front of an equals sign.
      line.textContent = /[a-z]{3}/i.test(step) ? t(step) : step.replace(/ (?![=⇒])/g, '\u00a0');
      return line;
    }));
    const last = state.question + 1 === state.total;
    $('workedNote').textContent = t(state.worked.similar ? 'Follow each step. Then solve a similar equation on your own.'
      : 'Follow each step. Your teacher can see that this one needs more practice.');
    $('next').textContent = t(state.worked.similar ? 'Solve a similar equation' : last ? 'Finish' : 'Next question');
    scrollTo(0, 0);
    $('workedEquation').focus({preventScroll: true});
  } else {
    show('work');
    drawTask(fresh);
    const saved = status === 'recorded'; // Pilot C does not say whether the last answer was right
    $('todo').textContent = t(saved ? 'Saved. Solve the next equation' : 'Solve the equation');
    $('praise').textContent = status === 'correct' ? t('Correct!') : '';
  }
}

function drawTask(fresh) {
  const {task} = state;
  $('place').textContent = t('Question {n} of {total}', {n: state.question + 1, total: state.total});
  $('equation').textContent = state.equation;
  $('feedback').textContent = [task.lead, task.feedback].filter(Boolean).map(text => t(text)).join(' ');
  $('feedback').className = 'feedback';
  $('hint').textContent = t(task.hint);
  $('askHint').hidden = !!state.pilot || !!task.hint;
  $('skipTask').hidden = $('without').hidden = !state.pilot;
  if (state.pilot) $('place').textContent += ' · ' + phaseLabel(state);
  $('submit').textContent = t(task.last ? 'Send answer' : 'Check answer');
  decide(false);
  without(false);
  $('single').hidden = !!task.feedback;
  $('askSolution').hidden = !task.solution;
  $('steps').hidden = !task.steps.length;
  if (fresh) {
    for (const box of boxes) box.value = '';
    $('steps').open = false;
    $('checks').replaceChildren(...task.steps.map(stepRow));
  }
  task.steps.forEach((step, slot) => {
    const row = $('checks').children[slot];
    if (step.value) {
      if (fresh) row.querySelector('input').value = step.value;
      row.dataset.passed = step.passed;
      row.querySelector('small').textContent = t(step.passed ? 'Correct!' : step.message);
    }
  });
  // Keep whatever scrolls into view above the number pad.
  document.documentElement.style.scrollPaddingBottom = $('dock').offsetHeight + 12 + 'px';
  if (fresh) {
    focusOn(boxes[0]);
    scrollTo(0, 0);
    $('without').scrollIntoView({block: 'nearest'}); // an option behind the number pad is no option
  }
}

function stepRow(step, slot) {
  const row = document.createElement('form');
  const label = document.createElement('label');
  const input = document.createElement('input');
  const button = document.createElement('button');
  label.append(step.formula + ' =', input);
  input.inputMode = 'none';
  input.maxLength = 12;
  input.autocomplete = 'off';
  input.setAttribute('aria-label', t(step.label));
  input.oninput = () => { row.dataset.passed = ''; row.querySelector('small').textContent = ''; };
  button.className = 'soft';
  button.textContent = t('Check');
  const note = document.createElement('small');
  note.setAttribute('role', 'status');
  row.append(label, button, note);
  row.onsubmit = event => {
    event.preventDefault();
    if (input.value.trim()) act('step', [input.value], slot);
  };
  return row;
}

// Ask inside the page. A phone may block repeated dialogs, and then confirm() says no without a word.
function ask(question, label, action) {
  $('sureText').textContent = question;
  $('yes').textContent = label;
  $('yes').onclick = () => { decide(false); action(); };
  decide(true);
  $('sure').focus({preventScroll: true});
}

function decide(open) {
  $('sure').hidden = !open;
  $('keys').hidden = $('send').hidden = open;
}

// "No real solutions" takes the place of both numbers.
function without(on) {
  $('none').checked = on;
  for (const box of boxes) box.disabled = on;
}

function focusOn(box) {
  active = box;
  box.focus({preventScroll: true});
}

async function enter(code, quiet = false) {
  try {
    state = await api('/api/enter', {code});
    if (quiet && !state.open) throw Object.assign(new Error(), {status: 404}); // a code from an earlier trial
    memory.set('stemezy-code', code);
    draw();
  } catch (error) {
    if (error.status === 404) memory.set('stemezy-code', null);
    door(quiet && error.status === 404 ? '' : error.message);
  }
}

async function act(kind, values = [], slot = null) {
  if (busy) return;
  busy = true;
  document.body.classList.add('busy');
  const note = $('worked').hidden ? $('feedback') : $('workedFeedback');
  try {
    state = await api('/api/act', {code: state.code, serial: state.serial, kind, values, slot});
    draw(state.status);
    if (kind === 'check' || kind === 'hint') {
      scrollTo(0, 0);
      for (const id of kind === 'hint' ? ['feedback', 'hint'] : ['hint', 'feedback'])
        if (state.task && $(id).textContent) $(id).scrollIntoView({block: 'nearest'});
    }
    if (kind === 'step') $('checks').children[slot].scrollIntoView({block: 'nearest'});
  } catch (error) {
    if (error.status === 409 || error.status === 403) {
      await enter(state.code);
    } else {
      note.textContent = error.message;
      note.className = 'feedback error';
      note.scrollIntoView({block: 'nearest'});
    }
  } finally {
    busy = false;
    document.body.classList.remove('busy');
  }
}

$('enter').onsubmit = event => {
  event.preventDefault();
  enter($('code').value);
};
$('leave').onclick = () => {
  memory.set('stemezy-code', null);
  door();
  $('code').focus();
};
$('answer').onsubmit = event => {
  event.preventDefault();
  const none = $('none').checked;
  const values = none ? ['∅'] : boxes.map(box => box.value.trim());
  if (!values.some(Boolean)) {
    $('feedback').textContent = t('Enter at least one number.');
    $('feedback').className = 'feedback error';
    return focusOn(boxes[0]);
  }
  if (!state.task.last) return act('check', values);
  const answer = none ? t('There are no real solutions')
    : values.map((value, i) => value && `x${'₁₂'[i]} = ${value}`).filter(Boolean).join(', ');
  ask(t('Your answer: {answer}. You cannot change it later. Send it?', {answer}), t('Yes, send'), () => act('check', values));
};
$('skipTask').onclick = () => ask(t('Skip this question permanently?'), t('Yes, skip'), () => act('skip'));
$('no').onclick = () => { decide(false); focusOn(active); };
$('none').onchange = () => { decide(false); without($('none').checked); };
$('askHint').onclick = () => act('hint');
$('askSolution').onclick = () => act('solution');
$('next').onclick = () => act('next');
$('work').addEventListener('focusin', event => {
  if (!event.target.matches('input')) return;
  decide(false);
  if (event.target !== $('none')) active = event.target;
});
// Keep the focus in the box while the learner uses the number pad.
$('keys').addEventListener('pointerdown', event => event.preventDefault());
$('keys').onclick = event => {
  const key = event.target.closest('button')?.dataset.key;
  if (!key || !active) return;
  if ($('none').checked) without(false);
  if (key === 'next') {
    const inputs = [...$('work').querySelectorAll('#pair input, #steps[open] input')];
    focusOn(inputs[(inputs.indexOf(active) + 1) % inputs.length]);
    active.scrollIntoView({block: 'nearest'});
    return;
  }
  let {selectionStart: start, selectionEnd: end} = active;
  // A tap can put the cursor inside the number. With nothing on its left, delete on its right.
  if (key === 'back' && start === end) start ? start-- : end++;
  const text = key === 'back' ? '' : key;
  if (active.value.length - (end - start) + text.length <= active.maxLength) {
    active.setRangeText(text, start, end, 'end');
    active.dispatchEvent(new Event('input'));
  }
  focusOn(active);
};

// Another slip opened in the same tab changes only the part after #, which does not load the page again.
addEventListener('hashchange', () => location.reload());

(async () => {
  try {
    const {lang, words} = await api('/api/welcome');
    translate(lang, words);
  } catch (error) {
    return door(error.message);
  }
  // A slip carries the code after #, which the browser keeps to itself.
  const scanned = location.hash.slice(1);
  if (scanned) history.replaceState(null, '', '/');
  const code = scanned || memory.get('stemezy-code');
  if (/^\d{4}$/.test(code)) enter(code, !scanned);
  else door();
})();
