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
    $('praise').textContent = status === 'correct' ? t('Correct!') : '';
  }
}

function drawTask(fresh) {
  const {task} = state;
  $('place').textContent = t('Question {n} of {total}', {n: state.question + 1, total: state.total});
  $('equation').textContent = state.equation;
  $('feedback').textContent = t(task.feedback);
  $('feedback').className = 'feedback';
  $('hint').textContent = t(task.hint);
  $('askHint').hidden = !!state.pilot || !!task.hint;
  $('skipTask').hidden = !state.pilot;
  if (state.pilot) {
    const labels = {bs:['Ne znam','Preskočiti zadatak bez povratka?'],sr:['Не знам','Прескочити задатак без повратка?'],en:['Skip','Skip this question permanently?']}[state.lang];
    $('skipTask').textContent = labels[0];
    $('skipTask').onclick = () => {if (confirm(labels[1])) act('skip');};
  }
  if (state.pilot) $('place').textContent += ' · ' + phaseLabel(state);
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
  const values = boxes.map(box => box.value);
  if (values.some(value => value.trim())) return act('check', values);
  $('feedback').textContent = t('Enter at least one number.');
  $('feedback').className = 'feedback error';
  focusOn(boxes[0]);
};
$('askHint').onclick = () => act('hint');
$('askSolution').onclick = () => act('solution');
$('next').onclick = () => act('next');
$('work').addEventListener('focusin', event => {
  if (event.target.matches('input')) active = event.target;
});
// Keep the focus in the box while the learner uses the number pad.
$('keys').addEventListener('pointerdown', event => event.preventDefault());
$('keys').onclick = event => {
  const key = event.target.closest('button')?.dataset.key;
  if (!key || !active) return;
  if (key === 'next') {
    const inputs = [...$('work').querySelectorAll('#pair input, #steps[open] input')];
    focusOn(inputs[(inputs.indexOf(active) + 1) % inputs.length]);
    active.scrollIntoView({block: 'nearest'});
    return;
  }
  let {selectionStart: start, selectionEnd: end} = active;
  if (key === 'back' && start === end) start = Math.max(0, start - 1);
  const text = key === 'back' ? '' : key;
  if (active.value.length - (end - start) + text.length <= active.maxLength) {
    active.setRangeText(text, start, end, 'end');
    active.dispatchEvent(new Event('input'));
  }
  focusOn(active);
};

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
