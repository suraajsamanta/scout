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
    async function checkOrder(selector){
      await page.evaluate(()=>Promise.allSettled(document.getAnimations().map(a=>a.finished)));
      assert(await page.evaluate(sel=>document.querySelector(sel).getBoundingClientRect().bottom <=
        document.querySelector('#question').getBoundingClientRect().top,selector));
    }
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
    await checkOrder('#flow');
    const box=page.getByLabel('Or write your own answer');
    await box.fill('A saved draft');
    run('decision','Keep the queue','Avoid losing retries','Direct calls risk timeouts','Latency increases');
    run('task','Trace','pending','--owner','Reviewer');
    run('task','Confirm','pending','--after','Trace');
    const edges=['Client|Queue|Submit|Create a job','Queue|Bank|Dispatch|Send the request'];
    for(const type of ['sequence','architecture','flow']){
      run('diagram',type,...edges);
      await page.locator(({sequence:'.lanes',architecture:'.links',flow:'#drawing > .steps'})[type]).first().waitFor();
      await checkOrder('#diagram');
      assert.equal(await box.inputValue(),'A saved draft');
      await page.locator('#next').click();
      assert.match(await page.locator('#caption').innerText(),/Send the request/);
      if(type==='architecture'){
        await page.locator('.steps button').filter({hasText:'Client'}).click();
        assert.equal(await page.locator('.links:visible').count(),1);
      }
      await page.setViewportSize({width:390,height:850});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    await page.locator('#decisionCount').click();
    await page.locator('#record summary').click();
    await page.getByText('Why · Avoid losing retries').waitFor();
    await page.locator('#taskCount').click();
    await page.getByText('Depends on · Trace').waitFor();
    await page.locator('textarea').fill('Where are we?');
    await page.locator('textarea').press('Enter');
    await page.locator('#message').filter({hasText:'0/2 tasks'}).waitFor();
    assert.equal(JSON.parse(run('show')).count,0);
    assert.equal(await page.locator('textarea').inputValue(),'');
    const file=run('export');
    for(const width of [390,1200]){
      await page.setViewportSize({width,height:850});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    if(process.env.PREVIEW) await page.screenshot({path:process.env.PREVIEW,fullPage:true});
    await page.locator('.choice').first().click();
    await page.waitForSelector('textarea',{state:'hidden'});
    assert.equal(JSON.parse(run('show')).history.at(-1).answer,'Logs');
    const before=await page.evaluate(()=>window.chimes);
    run('ask','Check the finding?',...ask.slice(1),'--kind','milestone');
    await page.getByText('Check the finding?').waitFor();
    assert(await page.evaluate(()=>window.chimes)>before);
    await box.fill('Compare both');
    await box.press('Shift+Enter');
    await box.pressSequentially('before deciding.');
    await page.locator('#send').click();
    await page.waitForSelector('textarea',{state:'hidden'});
    assert.equal(JSON.parse(run('show')).history.at(-1).answer,'Compare both\nbefore deciding.');
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.goto('file://'+file);
    await page.locator('#next').click();
    assert.equal(await page.evaluate(()=>document.getAnimations().length),0);
    await box.fill('A different idea');
    assert.equal(await page.locator('#send').innerText(),'Copy');
    await checkOrder('#diagram');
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
