const { chromium } = require('playwright');
const assert = require('node:assert/strict');

async function run() {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    page.setDefaultTimeout(12000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('dialog', dialog => dialog.accept());
    const el = id => page.locator('#' + id);
    const waitText = (id, hasText) => el(id).filter({ hasText }).waitFor();
    const fits = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
    const onScreen = id => el(id).evaluate(node => {
      const {top, bottom} = node.getBoundingClientRect();
      return top >= 0 && bottom <= innerHeight;
    });

    await page.goto('http://127.0.0.1:8765/');
    await el('preview').waitFor();
    await el('topic').selectOption('algebra');
    await el('plan').locator('button').click();
    await waitText('notice', 'New practice set assigned.');
    await el('preview').click();
    await el('disc').fill('225');
    await el('checks').locator('button').first().click();
    await waitText('feedback', 'Discriminant verified');
    await el('fields').locator('input').fill('-6');
    await el('answer').getByRole('button', {name: 'Check answer'}).click();
    await waitText('feedback', 'That root works');

    await page.setViewportSize({ width: 390, height: 844 });
    assert(await fits());
    await el('fields').locator('input').fill('3');
    await page.getByRole('button', {name:'Fraction bar'}).click();
    await page.keyboard.type('2; -6');
    assert.equal(await el('previewMath').locator('mfrac').count(),1);
    await el('answer').getByRole('button', {name: 'Check answer'}).click();
    await waitText('question', 'Solve the system');
    assert(await el('fields').locator('input').first().evaluate(i => i.matches(':focus')));
    await el('who').selectOption({ label: 'A02' });
    await waitText('question', 'Solve the equation');
    await el('hint').click();
    await waitText('help', 'Identify');
    await el('teacher').click();
    const rows = el('rows').locator('tr');
    assert.equal(await rows.count(), 3);
    const download = page.waitForEvent('download');
    await page.getByRole('link', { name: 'Export CSV' }).click();
    const csv = await download;
    assert.match(csv.suggestedFilename(), /^progress-[a-f0-9]{32}\.csv$/);
    assert.equal(await csv.failure(), null);
    assert.equal(await rows.first().locator('td').nth(1).innerText(), '1 / 3');
    assert.equal(await rows.nth(1).locator('td').nth(4).innerText(), '1');
    assert(await fits());
    await el('plan').locator('button').click();
    await waitText('notice', 'New practice set assigned.');
    assert.equal(await rows.first().locator('td').nth(1).innerText(), '0 / 3');
    const latest = el('archive').locator('tr').first().locator('td');
    assert.equal(await latest.nth(4).innerText(), '1 / 9');
    assert.equal(await latest.nth(5).innerText(), '2');
    assert(await fits());
    // From the teacher view onwards, navigate and submit using keys alone.
    const press = key => page.keyboard.press(key);
    const focused = target => target.evaluate(node => node.matches(':focus'));
    async function tabTo(target) {
      for (let i = 0; i < 40; i++) {
        if (await focused(target)) return;
        await press('Tab');
      }
      throw new Error('Cannot reach ' + target + ' by keyboard');
    }
    await tabTo(el('count'));
    await press('Control+a');
    await page.keyboard.type('1');
    await press('Enter');
    await page.waitForFunction(() => document.activeElement.id === 'preview');
    await press('Enter');
    assert(await focused(el('who')));
    const changed = page.waitForResponse(r => r.url().endsWith('/api/lesson?learner=1'));
    await press('ArrowDown');
    await changed;
    await page.waitForFunction(() => document.activeElement.id === 'who'
      && document.activeElement.selectedIndex === 1 && !document.activeElement.disabled);
    await tabTo(el('disc'));
    await page.keyboard.type('225');
    await press('Enter');
    await waitText('feedback', 'Discriminant verified');
    assert(await focused(el('disc')));
    await tabTo(el('hint'));
    await press('Enter');
    await waitText('help', 'Identify');
    assert.equal(await el('help').getAttribute('role'), 'status');
    const answer = el('fields').locator('input').first();
    assert(await focused(answer));
    await page.keyboard.type('-6');
    await press('Enter');
    await waitText('feedback', 'That root works');
    assert.equal(await el('feedback').getAttribute('role'), 'status');
    assert(await focused(answer));
    await press('End');
    await page.keyboard.type(';3/2');
    await press('Enter');
    await waitText('question', 'Set complete');
    assert(await focused(el('question')));
    assert(await el('answer').isHidden());
    await waitText('position', '1 of 1 completed');
    // Three mistakes, three answers for the teacher, then a worked solution and a similar question.
    await el('teacher').click();
    await el('topic').selectOption('quadratic');
    await el('count').fill('1');
    await el('plan').locator('button').click();
    await waitText('notice', 'New practice set assigned.');
    await el('preview').click();
    await tabTo(answer);
    const mistakes = [['6; -3/2', 'What is −b?'], ['-12; 3', 'What is 2a here?'], ['-6; 1', 'open a worked solution']];
    for (const [entry, question] of mistakes) {
      assert(await el('solution').isHidden());
      await answer.fill(entry);
      await press('Enter');
      await waitText('feedback', question);
      assert.equal(await el('feedback').getAttribute('class'), 'retry');
      assert(await focused(answer));
    }
    // The question about the mistake must be visible on a phone, with or without its keyboard, and on a small laptop.
    for (const [width, height] of [[360, 660], [360, 370], [390, 664], [1366, 650]]) {
      await page.setViewportSize({width, height});
      await answer.fill('6; -3/2');
      await el('answer').getByRole('button', {name: 'Check answer'}).click();
      await waitText('feedback', 'What is −b?');
      await page.waitForFunction(() => !document.activeElement.disabled && document.activeElement !== document.body);
      assert(await onScreen('feedback'), `Feedback is off screen at ${width}×${height}`);
    }
    await page.setViewportSize({width: 390, height: 844});
    const equation = await el('expression').innerText();
    await tabTo(el('solution'));
    await press('Enter');
    await waitText('workedSteps', '225');
    assert(await focused(el('workedTitle')));
    assert(await el('answer').isHidden());
    await tabTo(el('next'));
    await press('Enter');
    await el('worked').waitFor({state: 'hidden'});
    assert(await focused(answer));
    assert.notEqual(await el('expression').innerText(), equation);
    await el('teacher').click();
    const entries = el('entries').locator('tr');
    assert.equal(await entries.count(), 8);
    assert.match(await entries.last().innerText(), /6; -3\/2[^]*Reversed signs/);
    assert.equal(await rows.first().locator('td').last().innerText(), 'Targeted support');
    await page.setViewportSize({width: 390, height: 820});
    assert(await fits());
    await el('student').click();
    await el('studentCheck').click();
    const url = page.url();
    const answers = ['-11', '-11', '12', '25', '-25', '6', '1', '49', '7', '-1', '5;0', '3x-5', '0.5', '-11', '3'];
    for (const [i, value] of answers.entries()) {
      const step = i < 13 ? 'Initial check · ' + (i + 1) + ' of 13' : 'Follow-up · ' + (i - 12) + ' of 2';
      await waitText('position', step);
      assert(await fits());
      await el('response').fill(value);
      await el('response').press('Enter');
    }
    await waitText('results', 'move right');
    assert(!(await el('results').innerText()).includes('-11'));
    await page.goto(url + '&report=1');
    await waitText('results', 'Signed addition · Targeted review');
    assert(await fits());
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
