// A class trial from both sides. Start the app first: python trial.py --no-browser --port 8766
const { chromium } = require('playwright');
const assert = require('node:assert/strict');

const DESK = 'http://127.0.0.1:8766';
const PHONES = [[360, 660], [375, 553], [390, 664], [412, 780]];

// Read the printed equation and solve it. Every root in the trial is rational.
function solve(text) {
  const match = text.replaceAll('−', '-').replaceAll(' ', '').match(/^(\d*)x²(?:([+-]\d*)x)?([+-]\d+)?=0$/);
  assert(match, 'Unexpected equation: ' + text);
  const value = part => part === undefined ? 0 : /\d/.test(part) ? Number(part) : part === '-' ? -1 : 1;
  const [a, b, c] = match.slice(1).map(value);
  const root = Math.sqrt(b*b - 4*a*c);
  return [...new Set([(-b - root) / (2*a), (-b + root) / (2*a)])].map(x => x + 0);
}

async function run() {
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  const open = async (options, url) => {
    const context = await browser.newContext(options);
    const page = await context.newPage();
    page.setDefaultTimeout(12000);
    page.on('pageerror', error => errors.push(error.message));
    page.on('dialog', dialog => dialog.accept());
    await page.goto(url);
    return page;
  };
  const text = (page, id) => page.locator('#' + id).innerText();
  const says = (page, id, hasText) => page.locator('#' + id).filter({ hasText }).waitFor();
  const fits = page => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
  // Visible means inside the screen and not behind the number pad.
  const visible = (page, id) => page.locator('#' + id).evaluate(node => {
    const {top, bottom} = node.getBoundingClientRect();
    const dock = document.getElementById('dock').getBoundingClientRect();
    return top >= 0 && bottom <= Math.min(innerHeight, dock.height ? dock.top : innerHeight);
  });
  // Use nothing but the number pad on the page.
  async function answer(page, ...values) {
    const boxes = page.locator('#pair input');
    for (let i = 0; i < 2; i++) {
      await boxes.nth(i).tap();
      while (await boxes.nth(i).inputValue()) await page.tap('[data-key=back]');
      for (const key of String(values[i] ?? '').replace('-', '−')) await page.tap(`[data-key="${key}"]`);
    }
    const done = page.waitForResponse(response => response.url().endsWith('/api/act'));
    await page.tap('#submit');
    await done;
  }
  const equation = page => text(page, 'equation');

  try {
    const desk = await open({viewport: {width: 1366, height: 768}, locale: 'bs-BA', acceptDownloads: true}, DESK + '/teacher');
    await says(desk, 'plan', 'Broj šifara');
    await desk.fill('#questions', '3');
    await desk.locator('#plan button').click();
    const codes = desk.locator('#rows button');
    await codes.first().waitFor();
    assert.equal(await codes.count(), 10);
    const lan = await text(desk, 'address');
    assert.notEqual(lan, DESK);

    // From a phone the desk asks for the PIN.
    const stranger = await open({viewport: {width: 390, height: 664}}, lan + '/teacher');
    await stranger.locator('#lock').waitFor();
    assert(await stranger.locator('#desk').isHidden());

    // On every size the learner sees the question about the mistake next to the equation.
    const phones = [];
    for (const [i, [width, height]] of PHONES.entries()) {
      const page = await open({viewport: {width, height}, isMobile: true, hasTouch: true},
        `${lan}/#${await codes.nth(i).innerText()}`);
      phones.push(page);
      await says(page, 'place', 'Zadatak 1 od 3');
      assert.equal(new URL(page.url()).hash, '');
      const [, positive] = solve(await equation(page));
      await answer(page, positive);
      await says(page, 'feedback', 'Postoji li još jedno?');
      for (const id of ['equation', 'feedback'])
        assert(await visible(page, id), `${id} is hidden at ${width}×${height}`);
      assert(await fits(page));
      await answer(page, -positive, positive);
      await says(page, 'praise', 'Tačno!');
      const roots = solve(await equation(page));
      await answer(page, ...roots.map(root => -root));
      await says(page, 'feedback', 'Izjednači svaki činilac sa 0.');
      assert(await visible(page, 'feedback'));
      await answer(page, ...roots);
      await says(page, 'place', 'Zadatak 3 od 3');
    }

    // Three mistakes, a checked step, the worked solution and a similar equation.
    const [phone] = phones;
    const original = await equation(phone);
    await answer(phone, ...solve(original).map(root => -root));
    await says(phone, 'feedback', 'A koliko je −b?');
    await phone.locator('#steps summary').tap();
    const step = phone.locator('#checks form').first();
    await step.locator('input').tap();
    await phone.tap('[data-key="0"]');
    await step.locator('button').tap();
    await step.locator('small').filter({hasText: 'Izračunaj ponovo'}).waitFor();
    assert(await phone.locator('#askSolution').isHidden());
    // Without a connection the entry stays, and trying again does not count twice.
    await phone.context().setOffline(true);
    await phone.tap('#submit');
    await says(phone, 'feedback', 'Nema veze.');
    await phone.context().setOffline(false);
    await answer(phone, 77);
    await phone.reload();
    await says(phone, 'feedback', 'Da li dobijaš 0?');
    await answer(phone, 78);
    await phone.tap('#askSolution');
    await says(phone, 'workedSteps', 'D = b² − 4ac'.replaceAll(' ', '\u00a0').replace('\u00a0=', ' ='));
    await phone.tap('#next');
    await says(phone, 'place', 'Zadatak 3 od 3');
    assert.notEqual(await equation(phone), original);
    await answer(phone, ...solve(await equation(phone)));
    await says(phone, 'score', '3 od 3');

    // A learner on a laptop types on the keyboard.
    const laptop = await open({viewport: {width: 1366, height: 650}}, lan);
    await laptop.fill('#code', await codes.nth(5).innerText());
    await laptop.keyboard.press('Enter');
    await says(laptop, 'place', 'Zadatak 1 od 3');
    assert(await laptop.locator('#keys').isHidden());
    await laptop.keyboard.type('1');
    await laptop.keyboard.press('Enter');
    await says(laptop, 'feedback', 'Uvrsti');
    assert(await visible(laptop, 'feedback'));

    // The desk follows without a reload.
    await desk.locator('#rows tr').first().filter({hasText: '✓ 3 / 3'}).waitFor();
    await codes.first().click();
    await says(desk, 'whose', await codes.first().innerText());
    const entries = desk.locator('#entries tr');
    await entries.first().waitFor();
    assert.equal(await entries.count(), 10);
    assert.match(await entries.nth(5).innerText(), /A koliko je −b\?\s+znak broja −b/);
    // Four missing roots and four reversed factors were corrected at once. The last sign was not.
    await says(desk, 'asked', '8 od 9');
    await says(desk, 'causes', 'znak broja −b: 4');
    assert(await fits(desk));
    const download = desk.waitForEvent('download');
    await desk.locator('#export').click();
    assert.match((await download).suggestedFilename(), /^trial-\d+-\d{4}-\d\d-\d\d\.csv$/);

    // Ten slips, each with its own picture.
    const slips = await open({viewport: {width: 900, height: 1200}}, DESK + new URL(await desk.locator('#slips').evaluate(a => a.href)).pathname
      + new URL(await desk.locator('#slips').evaluate(a => a.href)).search);
    await slips.locator('section').last().waitFor();
    assert.equal(await slips.locator('section').count(), 10);
    await slips.waitForFunction(() => [...document.images].every(image => image.complete && image.naturalWidth > 0));
    await slips.fill('#wifi', 'Učionica 5');
    assert.match(await slips.locator('section').first().innerText(), /Učionica 5/);

    // After the end phones cannot answer.
    await desk.locator('#close').click();
    await desk.locator('#running').waitFor({state: 'hidden'});
    await answer(phones[1], 1, 2);
    await says(phones[1], 'endTitle', 'Proba je završena.');

    // The next class works in Serbian.
    await desk.selectOption('#learners', 'sr');
    await desk.locator('#plan button').click();
    await desk.locator('#running').waitFor();
    await desk.waitForFunction(old => document.querySelector('#rows button')?.textContent !== old, await phones[0].locator('#leave').innerText());
    const serbian = await open({viewport: {width: 360, height: 660}, isMobile: true, hasTouch: true}, `${lan}/#${await codes.first().innerText()}`);
    await says(serbian, 'work', 'Реши једначину');
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
