// Pilot C from both sides. Start the app first: python trial.py --no-browser --port 8766
const { chromium } = require('playwright');
const assert = require('node:assert/strict');

const DESK = 'http://127.0.0.1:8766';
const PHONES = {A: [375, 553], B: [360, 660]};
const NOT_YET = 'Odgovor još nije tačan ili nije potpun.';

// Read the printed equation and return its roots as the learner types them, such as −4/3.
function solve(text) {
  const match = text.replaceAll('−', '-').replaceAll(' ', '').match(/^(\d*)x²(?:([+-]\d*)x)?([+-]\d+)?=0$/);
  assert(match, 'Unexpected equation: ' + text);
  const value = part => part === undefined ? 0 : /\d/.test(part) ? Number(part) : part === '-' ? -1 : 1;
  const [a, b, c] = match.slice(1).map(value);
  const root = Math.sqrt(b*b - 4*a*c);
  const divisor = (x, y) => y ? divisor(y, x % y) : Math.abs(x);
  return [...new Set([-b - root, -b + root].map(top => {
    const common = divisor(top, 2*a);
    return `${top / common}/${2*a / common}`.replace(/\/1$/, '').replace('-', '−');
  }))];
}

// The calculator shows 0,33 for 1/3.
function round(fraction) {
  const [top, bottom] = fraction.replace('−', '-').split('/').map(Number);
  return bottom ? (top / bottom).toFixed(2).replace('.', ',').replace('-', '−') : fraction;
}

async function run() {
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  const open = async (options, url) => {
    const context = await browser.newContext(options);
    const page = await context.newPage();
    page.setDefaultTimeout(12000);
    page.on('pageerror', error => errors.push(error.message));
    page.on('dialog', dialog => {
      if (options.isMobile) errors.push('A phone may block this dialog: ' + dialog.message());
      return dialog.accept();
    });
    await page.goto(url);
    return page;
  };
  const text = (page, id) => page.locator('#' + id).innerText();
  const says = (page, id, hasText) => page.locator('#' + id).filter({ hasText }).waitFor();
  const visible = (page, id) => page.locator('#' + id).evaluate(node => {
    const {top, bottom} = node.getBoundingClientRect();
    return top >= 0 && bottom <= document.getElementById('dock').getBoundingClientRect().top;
  });
  const box = (page, i) => page.locator('#pair input').nth(i);
  async function fill(page, ...values) {
    for (let i = 0; i < 2; i++) {
      await box(page, i).tap();
      for (const _ of await box(page, i).inputValue()) await page.tap('[data-key=back]');
      assert.equal(await box(page, i).inputValue(), '', 'The delete key must empty the box wherever the tap landed');
      for (const key of values[i] ?? '') await page.tap(`[data-key="${key}"]`);
    }
  }
  // Tap a button that reaches the server, and wait until the page shows the reply.
  async function reach(page, button) {
    const done = page.waitForResponse(response => response.url().endsWith('/api/act'));
    await page.tap(button);
    await done;
    await page.locator('body:not(.busy)').waitFor();
  }
  async function skip(page) {
    await page.tap('#skipTask');
    await says(page, 'sure', 'Preskočiti zadatak bez povratka?');
    await reach(page, '#yes');
  }

  try {
    const desk = await open({viewport: {width: 1366, height: 768}, locale: 'bs-BA'}, DESK + '/teacher');
    await says(desk, 'plan', 'Broj šifara');
    await desk.check('#pilot');
    await desk.fill('#seats', '2');
    const created = desk.waitForResponse(response => response.url().endsWith('/api/desk/trials'));
    await desk.locator('#plan button').click();
    const {trial} = await (await created).json();
    await desk.locator(`#data[href="/api/desk/trials/${trial.id}/pilot.csv"]`).waitFor();
    await says(desk, 'blindPanel', 'Ankete 0 / 2');
    const data = async () => (await desk.request.get(DESK + await desk.locator('#data').getAttribute('href'))).text();
    const codes = {};
    for (const line of (await data()).trim().split('\n').slice(1)) {
      const [, code, , , , , group] = line.split(';');
      codes[group] = code;
    }
    const lan = await text(desk, 'address');

    const phones = {};
    for (const group of ['A', 'B']) {
      const [width, height] = PHONES[group];
      const page = await open({viewport: {width, height}, isMobile: true, hasTouch: true}, `${lan}/#${codes[group]}`);
      phones[group] = page;
      const roots = async () => solve(await text(page, 'equation'));

      // One attempt. The learner confirms it, can still go back, and then sees that it is saved.
      await says(page, 'place', 'Zadatak 1 od 10 · Jedan pokušaj');
      for (const id of ['equation', 'pair', 'without'])
        assert(await visible(page, id), `${id} is hidden at ${width}×${height}`);
      const [first] = await roots();
      await fill(page, first);
      await page.tap('#submit');
      await says(page, 'sure', `x₁ = ${first}.`);
      await page.tap('#no');
      assert(await page.locator('#sure').isHidden());
      assert.equal(await box(page, 0).inputValue(), first);
      await page.tap('#submit');
      await reach(page, '#yes');
      await says(page, 'todo', 'Sačuvano.');
      await says(page, 'place', 'Zadatak 2 od 10');
      await skip(page);
      await skip(page);

      // One root of two. Both groups learn that something is missing.
      await says(page, 'place', 'Zadatak 4 od 10 · Do dva pokušaja');
      const pair = await roots();
      await fill(page, pair[0]);
      await reach(page, '#submit');
      await says(page, 'feedback', NOT_YET);
      assert.match(await text(page, 'feedback'), group === 'A' ? /Uvrsti svaki broj/ : /Postoji li još jedno\?/);
      for (const id of ['equation', 'feedback'])
        assert(await visible(page, id), `${id} is hidden at ${width}×${height}`);
      await says(page, 'place', 'Posljednji pokušaj');
      await fill(page, ...pair);
      await page.tap('#submit');
      await reach(page, '#yes');

      // A wrong discriminant can end in no real solutions. A digit takes the tick back.
      await says(page, 'place', 'Zadatak 5 od 10');
      await page.tap('#none');
      assert(await box(page, 0).isDisabled());
      await page.tap('[data-key="1"]');
      assert.equal(await page.isChecked('#none'), false);
      await page.tap('#none');
      await reach(page, '#submit');
      await says(page, 'feedback', NOT_YET);
      assert.match(await text(page, 'feedback'), group === 'A' ? /Provjeri svaki korak/ : /Pomnoži b samim sobom/);
      await skip(page);
      await skip(page);
      await skip(page);

      // A rounded third is not an attempt.
      await says(page, 'place', 'Zadatak 8 od 10');
      const exact = await roots();
      await fill(page, ...exact.map(round));
      await reach(page, '#submit');
      await says(page, 'feedback', 'Upiši tačnu vrijednost kao razlomak');
      await says(page, 'place', 'Do dva pokušaja');
      await fill(page, ...exact);
      await reach(page, '#submit');
      await says(page, 'place', 'Zadatak 9 od 10 · Jedan pokušaj');
      await skip(page);
      await skip(page);
      await says(page, 'score', '2 od 10');
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }

    // The teacher closes the trial while a learner is writing. The survey still counts.
    await phones.A.tap('#survey input[name=r0][value="4"]');
    await phones.A.fill('#survey textarea', 'Više primjera.');
    await desk.locator('#close').click();
    await desk.locator('#running').waitFor({state: 'hidden'});
    await phones.A.tap('#survey button:not(.soft)');
    await says(phones.A, 'survey', 'Hvala!');
    const table = await data();
    for (const entry of ['Text: Više primjera.', 'no real solutions', 'pilot-c-2'])
      assert(table.includes(entry), entry + ' is missing from the export');

    // A second slip in the same tab opens its own work.
    await phones.B.goto(`${lan}/#${codes.A}`);
    await says(phones.B, 'leave', codes.A);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
