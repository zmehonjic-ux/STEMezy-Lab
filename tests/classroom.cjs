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

    await page.goto('http://127.0.0.1:8765/');
    await el('preview').waitFor();
    await el('topic').selectOption('algebra');
    await el('plan').locator('button').click();
    await waitText('notice', 'New practice set assigned.');
    await el('preview').click();
    await el('disc').fill('225');
    await el('checks').locator('button').first().click();
    await waitText('notice', 'Discriminant verified');
    await el('fields').locator('input').fill('-6');
    await el('answer').getByRole('button', {name: 'Check answer'}).click();
    await waitText('notice', 'That root works');

    await page.setViewportSize({ width: 390, height: 844 });
    assert(await fits());
    await el('fields').locator('input').fill('3');
    await page.getByRole('button', {name:'Fraction bar'}).click();
    await page.keyboard.type('2; -6');
    assert.equal(await el('previewMath').locator('mfrac').count(),1);
    await el('answer').getByRole('button', {name: 'Check answer'}).click();
    await waitText('question', 'Solve the system');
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
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
