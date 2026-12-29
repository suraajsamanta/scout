// Optional integration test. Requires playwright-core and CHROME_BIN.
const {chromium} = require('playwright-core');
const {execFileSync,spawn} = require('node:child_process');
const fs = require('node:fs'), os = require('node:os'), path = require('node:path');
const assert = require('node:assert/strict');
const cwd = fs.mkdtempSync(path.join(os.tmpdir(),'workbrief-'));
const cli = path.resolve(__dirname,'../workbrief/scripts/brief.py');
const run = (...args) => execFileSync('python3',[cli,...args],{cwd,encoding:'utf8'}).trim();
(async () => {
  let live, browser;
  try {
    run('new','Refund tracking');
    live = spawn('python3',[cli,'serve','--no-open'],{cwd,stdio:['ignore','pipe','inherit']});
    const url = await new Promise((ok,fail)=>{
      live.stdout.once('data',x=>ok(String(x).trim()));
      live.once('exit',()=>fail(Error('Server exited')));
    });
    browser=await chromium.launch({executablePath:process.env.CHROME_BIN});
    const page=await browser.newPage();
    page.setDefaultTimeout(6000);
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.addInitScript(()=>{
      window.chimes=0;
      const make=AudioContext.prototype.createOscillator;
      AudioContext.prototype.createOscillator=function(){window.chimes++;return make.call(this)};
    });
    await page.goto(url);
    await page.locator('#sound').click();
    await page.locator('.choice').filter({hasText:'Debugging'}).click();
    await page.locator('textarea').fill('infinite');
    await page.locator('textarea').press('Enter');
    await page.waitForSelector('textarea',{state:'hidden'});
    assert.equal(JSON.parse(run('show')).limit,null);
    run('update','--summary','Refunds are delayed.','--plan','Trace requests and compare timestamps.','--flow','Request|Queue|Bank','--notes','</script><script>window.unsafe=true</script>');
    const ask=['What evidence do you have?', 'Logs - Start with a failed request.', 'Screenshot - Compare the status message.', 'None - Reproduce a delay together.'];
    run('ask',...ask);
    await page.getByText(ask[0]).waitFor();
    assert.equal(await page.locator('#flow li').count(),3);
    assert.equal(await page.evaluate(()=>window.unsafe),undefined);
    const file=run('export');
    for(const width of [390,1200]){
      await page.setViewportSize({width,height:850});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    if(process.env.PREVIEW) await page.screenshot({path:process.env.PREVIEW});
    await page.locator('.choice').first().click();
    await page.waitForSelector('textarea',{state:'hidden'});
    assert.equal(JSON.parse(run('show')).history.at(-1).answer,'Logs');
    const before=await page.evaluate(()=>window.chimes);
    run('ask','Check the finding?',...ask.slice(1),'--kind','milestone');
    await page.getByText('Check the finding?').waitFor();
    assert(await page.evaluate(()=>window.chimes)>before);
    run('answer','Continue');
    await page.waitForSelector('textarea',{state:'hidden'});
    await page.goto('file://'+file);
    assert.equal(await page.locator('#choices button').count(),0);
    assert.equal(await page.locator('.choice').count(),3);
    assert.deepEqual(errors,[]);
    console.log('Live browser, custom input, sync, sound trigger, widths and snapshot passed');
  } finally {
    if(browser) await browser.close();
    if(live) live.kill();
    fs.rmSync(cwd,{recursive:true,force:true});
  }
})().catch(e=>{console.error(e);process.exitCode=1});
