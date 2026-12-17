const $ = id => document.getElementById(id);
const nameOf = n => 'A0' + (n+1);
let state, busy = false;
function mode(student) {
  $('teacher').setAttribute('aria-pressed', !student);
  $('student').setAttribute('aria-pressed', student);
  $('desk').hidden = student;
  $('practice').hidden = !student;
  $('title').textContent = student ? 'Your practice' : 'Class practice';
  $('notice').textContent = '';
}
function draw(reset) {
  const {rows, learner, config, task} = state;
  const selected = rows[learner];
  for (const key of ['topic','seed','count']) $(key).value = config[key];
  $('rows').replaceChildren();
  rows.forEach((row,i) => {
    const tr = $('rows').insertRow();
    const btn = document.createElement('button');
    btn.textContent = nameOf(i);
    btn.setAttribute('aria-pressed', i===learner);
    btn.onclick = () => select(i);
    tr.insertCell().append(btn);
    for(const v of [row.solved+' / '+config.count,row.first,row.attempts,row.hints,row.advice])
      tr.insertCell().textContent = v;
  });
  $('history').textContent = nameOf(learner)+' · Recent activity';
  $('events').textContent = selected.log.slice().reverse().join('\n') || 'Select a learner and start a practice session.';
  $('who').selectedIndex = learner;
  $('bar').max = config.count;
  $('bar').value = selected.solved;
  $('position').textContent = selected.solved+' of '+config.count+' completed';
  $('question').textContent = task ? task.prompt : 'Set complete. Review your progress with your teacher.';
  $('answer').hidden = !task;
  $('step').hidden = task?.topic !== 'quadratic';
  $('help').textContent = task?.hint || '';
  if (reset) {
    $('disc').value = '';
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
  }
}
async function request(path, body) {
  if (busy) return;
  busy = true;
  const controls = document.querySelectorAll('button,input,select');
  controls.forEach(c=>c.disabled=true);
  const status = $('notice');
  try {
    const response = await fetch('/api/'+path, body ? {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
    } : {});
    const result = await response.json();
    if(!response.ok) throw new Error(typeof result.detail==='string' ? result.detail : 'Review your inputs.');
    state = result;
    draw(path!=='action' || result.message==='Correct');
    status.className = '';
    status.textContent = result.message==='Correct' ? 'Correct. Your progress is saved for this session.' :
      body?.kind==='hint' ? '' : result.message || (path==='assign' ? 'New practice set assigned.' : '');
  } catch(e) {
    status.className='error';
    status.textContent=e.message;
    if(state) $('who').selectedIndex = state.learner;
  } finally {
    controls.forEach(c=>c.disabled=false);
    busy=false;
  }
}
const select = i => request('lesson?learner='+i);
function send(kind,values=[]) {
  const {learner,revision,rows} = state;
  return request('action',{kind,values,learner,revision,index:rows[learner].solved});
}
$('teacher').onclick = () => mode(false);
$('student').onclick = $('preview').onclick = () => mode(true);
$('who').onchange = e => select(e.target.selectedIndex);
$('plan').onsubmit = e => {
  e.preventDefault();
  if(state.rows.some(r=>r.log.length) && !confirm('Clear current progress for all three learners?')) return;
  request('assign',{topic:$('topic').value,count:+$('count').value,seed:+$('seed').value});
};
$('hint').onclick = () => send('hint');
$('answer').onsubmit = e => {
  e.preventDefault();
  send('check',Array.from($('fields').querySelectorAll('input'),f=>f.value));
};
$('step').onsubmit = e => {e.preventDefault(); send('discriminant',[$('disc').value]);};
mode(false);
select(0);
