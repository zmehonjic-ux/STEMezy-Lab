const $ = id => document.getElementById(id);
const nameOf = n => 'A0' + (n+1);
const RESULTS = {
  correct: 'Correct', wrong: 'Not yet', missing: 'One root found', duplicate: 'Same value twice',
  unreduced: 'Right value, not reduced', right: 'Step correct', retry: 'Step not yet',
  hint: 'Hint opened', solution: 'Worked solution opened'
};
const RETRY = ['wrong', 'missing', 'duplicate', 'unreduced', 'retry'];
const NEW_TASK = ['correct', 'solution', 'next'];
let state, busy = false;
function mode(student) {
  $('teacher').setAttribute('aria-pressed', !student);
  $('student').setAttribute('aria-pressed', student);
  $('desk').hidden = student;
  $('practice').hidden = !student;
  $('title').textContent = student ? 'Your practice' : 'Class practice';
  $('notice').textContent = $('feedback').textContent = '';
}
function draw(reset) {
  const {rows, learner, config, task, worked, entries} = state;
  const selected = rows[learner];
  $('diagnostic').href = $('studentCheck').href = '/readiness?learner=' + learner;
  $('report').href = $('diagnostic').href + '&report=1';
  $('archive').replaceChildren();
  $('empty').hidden = state.history.length > 0;
  for (const entry of state.history) {
    const tr = $('archive').insertRow();
    const c = entry.config;
    for (const v of [entry.id, entry.created, c.topic, c.seed, entry.solved+' / '+(3*c.count), entry.attempts])
      tr.insertCell().textContent = v;
  }
  for (const key of ['topic','seed','count']) $(key).value = config[key];
  $('rows').replaceChildren();
  rows.forEach((row,i) => {
    const tr = $('rows').insertRow();
    const btn = document.createElement('button');
    btn.textContent = nameOf(i);
    btn.setAttribute('aria-pressed', i===learner);
    btn.onclick = () => select(i);
    tr.insertCell().append(btn);
    for(const v of [row.solved+' / '+config.count,row.first,row.attempts,row.hints,row.worked,row.advice])
      tr.insertCell().textContent = v;
  });
  $('history').textContent = nameOf(learner)+' · Answers in this set';
  $('noEntries').hidden = entries.length > 0;
  $('answers').hidden = !entries.length;
  $('entries').replaceChildren();
  for (const entry of entries.slice().reverse()) {
    const tr = $('entries').insertRow();
    const place = entry.question + 1 + (entry.version ? ', similar' : '');
    const result = RESULTS[entry.status || entry.kind];
    const note = entry.note.replaceAll('-', '−');
    // Lessons saved by an older version kept only the message.
    for (const v of [place+' · '+shortPrompt(entry.prompt), entry.value, result || note, result ? note : ''])
      tr.insertCell().textContent = v;
  }
  $('who').selectedIndex = learner;
  $('bar').max = config.count;
  $('bar').value = selected.question;
  $('position').textContent = selected.question+' of '+config.count+' completed';
  showProblem(task || worked);
  drawWorked(worked, selected.question + 1 < config.count);
  drawChecks(task,reset);
  $('answer').hidden = !task;
  $('stepsArea').hidden = !task;
  $('help').textContent = task?.hint || '';
  $('solution').hidden = !task?.solution;
  if (reset) {
    $('fields').replaceChildren();
    for(const text of task?.labels || []) {
      const label = document.createElement('label');
      const field = document.createElement('input');
      label.textContent = text;
      field.required = true;
      field.maxLength = 48;
      field.autocomplete = 'off';
      label.append(field);
      $('fields').append(label);
    }
    setupEditor(task);
  }
}
async function request(path, body) {
  if (busy) return;
  busy = true;
  const previous = document.activeElement;
  const fromRows = previous.closest("#rows");
  let focus = previous;
  const controls = document.querySelectorAll('button,input,select');
  controls.forEach(c=>c.disabled=true);
  // Next to the answer, so that a learner on a small screen sees it.
  const status = $('practice').hidden ? $('notice') : $('feedback');
  try {
    const response = await fetch('/api/'+path, body ? {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
    } : {});
    const result = await response.json();
    if(!response.ok) throw new Error(typeof result.detail==='string' ? result.detail : 'Review your inputs.');
    state = result;
    draw(path!=='action' || NEW_TASK.includes(result.status));
    if (path === 'assign') focus = $('preview');
    if (path === 'action' && body.kind === 'step') {
      focus = $('checks').children[body.slot].querySelector('input');
    } else if (result.status === 'solution') {
      focus = $('workedTitle');
    } else if (path === 'action') {
      focus = $('fields').querySelector('input') || $('question');
    } else if (fromRows) {
      focus = $('rows').querySelector('[aria-pressed="true"]');
    }
    status.className = RETRY.includes(result.status) ? 'retry' : '';
    status.textContent = result.status==='correct' ? 'Correct. Your progress is saved locally.' :
      result.status==='hint' ? '' : result.message || (path==='assign' ? 'New practice set assigned.' : '');
  } catch(e) {
    status.className='error';
    status.textContent=e.message;
    if(state) $('who').selectedIndex = state.learner;
    if(body?.kind === 'check') focus = activeField;
  } finally {
    controls.forEach(c=>c.disabled=false);
    busy=false;
    if (document.activeElement === document.body || document.activeElement === previous)
      focus?.focus();
    if (status.textContent) status.scrollIntoView({block: 'nearest'});
  }
}
const select = i => request('lesson?learner='+i);
function send(kind,values=[],slot=null) {
  const {learner,revision,rows} = state;
  const {question,version} = rows[learner];
  return request('action',{kind,values,slot,learner,revision,index:question,version});
}
$('teacher').onclick = () => mode(false);
$('student').onclick = $('preview').onclick = () => {
  mode(true);
  $('who').focus();
};
$('who').onchange = e => select(e.target.selectedIndex);
$('plan').onsubmit = e => {
  e.preventDefault();
  if(state.rows.some(r=>r.started) && !confirm('Start over for all three learners? Only class totals will remain for this set.')) return;
  request('assign',{topic:$('topic').value,count:+$('count').value,seed:+$('seed').value});
};
$('hint').onclick = () => send('hint');
$('solution').onclick = () => send('solution');
$('next').onclick = () => send('next');
$('answer').onsubmit = e => {
  e.preventDefault();
  send('check',Array.from($('fields').querySelectorAll('input'),f=>f.value));
};
mode(false);
select(0);
