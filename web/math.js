// Use only text nodes and native MathML. No formula is evaluated in the browser.
function mathNode(tag, ...children) {
  const node = document.createElementNS('http://www.w3.org/1998/Math/MathML',tag);
  node.append(...children);
  return node;
}

function formula(text) {
  const math = mathNode('math');
  math.setAttribute('display','inline');
  const row = mathNode('mrow');
  const parts = text.match(/\d+\/\d+|\d+(?:[.,]\d+)?|√D|[a-zA-Z][₀-₉ₙₓᵧ]+|[a-zA-Z]²|./gu) || [];
  for (const token of parts) {
    const mn = n => mathNode('mn', n);
    const mi = x => mathNode('mi', x);
    if (/^\d+\/\d+$/.test(token)) {
      row.append(mathNode('mfrac', ...token.split('/').map(mn)));
    } else if (token === '√D') {
      row.append(mathNode('msqrt', mi('D')));
    } else if (token.endsWith('²') && token.length === 2) {
      row.append(mathNode('msup', mi(token[0]), mn('2')));
    } else if (/^[a-zA-Z][₀-₉ₙₓᵧ]+$/u.test(token)) {
      const sub = token.slice(1).normalize('NFKC');
      row.append(mathNode('msub', mi(token[0]), /^\d+$/.test(sub) ? mn(sub) : mi(sub)));
    } else if (token === ' ') {
      const space = mathNode('mspace');
      space.setAttribute('width', '0.16em');
      row.append(space);
    } else if (/^\d/.test(token)) row.append(mn(token));
    else if (/^[a-zA-Z]$/.test(token)) row.append(mi(token));
    else row.append(mathNode('mo', token === '-' ? '−' : token));
  }
  math.append(row);
  return math;
}

function showProblem(task) {
  const question = $('question');
  const display = $('expression');
  display.replaceChildren();
  if (!task) {
    question.textContent = 'Set complete. Review your progress with your teacher.';
    return;
  }
  if (task.topic === 'sequence') {
    question.textContent = task.prompt;
    return;
  }
  const split = task.prompt.indexOf(':');
  question.textContent = task.prompt.slice(0, split+1);
  for (const line of task.prompt.slice(split+1).trim().split('\n')) {
    display.append(formula(line.replace(/^\d\) /, '')));
  }
}

function shortPrompt(prompt) {
  const text = prompt.includes(':') ? prompt.slice(prompt.indexOf(':') + 1) : prompt;
  return text.trim().replace(/\s+/g, ' ').replaceAll('-', '−');
}

function drawWorked(worked, more) {
  $('worked').hidden = !worked;
  $('workedSteps').replaceChildren(...(worked?.steps || []).map(step => {
    const line = document.createElement('li');
    line.textContent = step.replaceAll('-', '−');
    return line;
  }));
  if (!worked) return;
  $('workedNote').textContent = worked.similar ? 'Follow each step. Then solve a similar question on your own.'
    : 'Follow each step. Your teacher can see that this question needs more work.';
  $('next').textContent = worked.similar ? 'Try a similar question' : more ? 'Next question' : 'Finish the set';
}

function drawChecks(task, reset) {
  const area = $('checks');
  if (reset) {
    area.replaceChildren();
    (task?.checks || []).forEach((step, slot) => {
      const form = document.createElement('form');
      form.className = 'checkpoint';
      const label = document.createElement('label');
      label.append(step.label);
      if (step.formula) label.append(formula(step.formula));
      const input = document.createElement('input');
      input.id = slot === 0 ? 'disc' : 'step'+slot;
      input.autocomplete = 'off';
      input.maxLength = 48;
      input.required = true;
      input.value = step.result?.value || '';
      const note = document.createElement('small');
      note.setAttribute('role','status');
      const button = document.createElement('button');
      button.className = 'secondary';
      button.textContent = 'Check step';
      label.append(input);
      form.append(label, button, note);
      form.onsubmit = e => {e.preventDefault(); send('step', [input.value], slot);};
      input.oninput = () => {note.textContent = ''; form.dataset.result = '';};
      area.append(form);
    });
  }
  (task?.checks || []).forEach(({result}, slot) => {
    const form = area.children[slot];
    const show = result && result.value === form.querySelector('input').value;
    form.dataset.result = show ? (result.passed ? 'right' : 'retry') : '';
    form.querySelector('small').textContent = show ? result.message : '';
  });
}

let activeField;
function refreshPreview() {
  const box = $('previewMath');
  box.replaceChildren();
  for (const field of $('fields').querySelectorAll('input')) {
    const value = field.value.trim();
    if (value) box.append(formula(value));
  }
}
function setupEditor(task) {
  const fields = $('fields').querySelectorAll('input');
  activeField = fields[0];
  for (const field of fields) {
    field.onfocus = () => {activeField = field;};
    field.oninput = refreshPreview;
  }
  $('separator').hidden = task?.topic !== 'quadratic';
  $('space').hidden = task?.topic !== 'mixed';
  refreshPreview();
}
document.getElementById('keys').onclick = event => {
  const button = event.target.closest('button');
  if (!button || !activeField) return;
  const field = activeField;
  let start = field.selectionStart, end = field.selectionEnd;
  const key = button.dataset.key;
  if (key === 'back' && start === end) start = Math.max(0, start-1);
  const insert = key === 'back' ? '' : key;
  if (field.value.length - (end-start) + insert.length <= field.maxLength)
    field.setRangeText(insert, start, end, 'end');
  field.focus();
  refreshPreview();
};
