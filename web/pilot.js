const surveyText = {
 bs: ['Jedan pokušaj','Do dva pokušaja','Dobrovoljna anketa · 1 = nimalo, 5 = potpuno. Preskoči pitanja koja se ne odnose na tebe.',
 'Je li aplikacija bila jednostavna za korištenje?', 'Je li ti bilo jasno šta treba uraditi?', 'Jesu li ti sugestije pomogle da pronađeš grešku?', 'Razumiješ li sada bolje kvadratne jednačine?', 'Želiš li ovako vježbati kod kuće?', 'Šta bi promijenio/la? Bez imena i ličnih podataka.', 'Pošalji', 'Hvala!', 'Preskoči', 'Posljednji pokušaj'],
 sr: ['Један покушај','До два покушаја','Добровољна анкета · 1 = нимало, 5 = потпуно. Прескочи питања која се не односе на тебе.',
 'Да ли је апликација била једноставна за коришћење?', 'Да ли ти је било јасно шта треба урадити?', 'Да ли су ти сугестије помогле да пронађеш грешку?', 'Да ли сада боље разумеш квадратне једначине?', 'Да ли желиш овако да вежбаш код куће?', 'Шта би променио/ла? Без имена и личних података.', 'Пошаљи', 'Хвала!', 'Прескочи', 'Последњи покушај'],
 en: ['One attempt','Up to two attempts','Optional survey · 1 = not at all, 5 = completely. Skip any item that does not apply.',
 'Was the app easy to use?', 'Was the task clear?', 'Did the prompts help you find your mistake?', 'Do you understand quadratic equations better now?', 'Would you like to practise this way at home?', 'What would you change? No names or personal details.', 'Submit', 'Thank you!', 'Skip', 'Last attempt']
};
function phaseLabel({lang, task}) {
 return surveyText[lang][!task.last ? 1 : task.feedback ? 12 : 0];
}
function askSurvey(s) {
 const f = $('survey'), words = surveyText[s.lang];
 f.hidden = false;
 f.innerHTML = '<p>'+words[2]+'</p>'+words.slice(3,8).map((q,i) =>
   '<fieldset><legend>'+q+'</legend><div>'+[1,2,3,4,5].map(n =>
   '<label>'+n+'<input type="radio" value="'+n+'" name="r'+i+'"></label>').join('')+'</div></fieldset>').join('')+
   '<label>'+words[8]+'<textarea maxlength="240" rows="3"></textarea></label><div><button>'+words[9]+'</button><button type="button" class="soft">'+words[11]+'</button></div><p role="status"></p>';
 f.querySelector('.soft').onclick = () => {f.hidden = true;};
 f.onsubmit = async event => {
   event.preventDefault();
   const data = new FormData(f);
   const ratings = [0,1,2,3,4].map(i => Number(data.get('r'+i)) || null);
   const button = f.querySelector('button');
   button.disabled = true;
   try {
     await api('/api/survey',{code:s.code,ratings,comment:f.querySelector('textarea').value});
     if (s === state) f.textContent = words[10];
   } catch(error) {
     f.lastElementChild.textContent = error.message;
     button.disabled = false;
   }
 };
}
