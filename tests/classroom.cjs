const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
const b=await chromium.launch({headless:true});
try{
const page=await b.newPage({viewport:{width:1280,height:900}});
page.setDefaultTimeout(12000);
const errors=[];page.on('pageerror',e=>errors.push(e.message));
await page.goto('http://127.0.0.1:8765/');
const el=s=>page.locator('#'+s);
await el('preview').waitFor();await el('topic').selectOption('algebra');
page.on('dialog',d=>d.accept());
await el('plan').locator('button').click();await page.getByText('New practice set assigned.').waitFor();

await el('preview').click();
await el('disc').fill('225');await el('step').locator('button').click();
await page.getByText(/Discriminant verified/).waitFor();
await el('fields').locator('input').fill('-6');await el('answer').locator('button').first().click();await page.getByText(/That root works/).waitFor();
await page.setViewportSize({width:390,height:844});
assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
await el('fields').locator('input').fill('1.5; -6');await el('answer').locator('button').first().click();await page.getByText(/Solve the system/).waitFor();
await el('who').selectOption({label:'A02'});await page.getByText(/Solve the equation/).waitFor();
await el('hint').click();await el('help').getByText(/Identify/).waitFor();
await el('teacher').click();assert.equal(await page.locator('tbody tr').count(),3);
assert.equal(await page.locator('tbody tr').first().locator('td').nth(1).innerText(),'1 / 3');
assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));assert.deepEqual(errors,[]);console.log('PASS');
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
