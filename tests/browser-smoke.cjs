const {spawn}=require("node:child_process");
const assert=require("node:assert/strict");
const {chromium}=require(process.env.PLAYWRIGHT_PATH || "playwright");
const port=18765;
const server=spawn(process.env.PYTHON || "python",["-m","robotriage.training_server","--port",String(port)],{cwd:process.cwd(),stdio:["ignore","pipe","pipe"]});
const ready=new Promise((resolve,reject)=>{const timeout=setTimeout(()=>reject(Error("Server startup timeout")),12000);server.stdout.on("data",d=>{if(d.toString().includes("simulation lab")){clearTimeout(timeout);resolve()}});server.on("exit",c=>{clearTimeout(timeout);reject(Error("Server exited "+c))});server.stderr.on("data",d=>process.stderr.write(d));});
(async()=>{let browser;try{
await ready;browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH});
const page=await browser.newPage({viewport:{width:1280,height:900}});
const errors=[];page.on("pageerror",e=>errors.push(e.message));
await page.goto("http://127.0.0.1:"+port);await page.locator("#status").getByText("Ready",{exact:false}).waitFor({timeout:10000}).catch(()=>{});
await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("Ready"));
async function click(a,n=1){for(let i=0;i<n;i++){await page.locator('[data-action="'+a+'"]').first().click();await page.waitForFunction(()=>!document.querySelector("#new").disabled)}}
await click("wait");await click("east",5);assert.equal(await page.locator("#outcome").textContent(),"Complete");assert.equal(await page.locator("#coverage").textContent(),"100%");
await page.locator("#baseline").click();await page.locator("#new").click();await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("Ready"));await click("east",5);
await page.locator("#compare").click();await page.waitForFunction(()=>document.querySelector("#comparison").textContent.includes("step_delta"));assert.equal(JSON.parse(await page.locator("#comparison").textContent()).step_delta,-1);
await page.locator("#scenario").selectOption({label:"Recording gap"});await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("Ready"));await click("east",5);assert.equal(await page.locator("#outcome").textContent(),"Complete");assert.equal(await page.locator("#coverage").textContent(),"60%");
await page.locator("#replay").evaluate(el=>{el.value="3";el.dispatchEvent(new Event("input",{bubbles:true}));});assert.match(await page.locator("#frame").textContent(),/Missing telemetry/);
await page.screenshot({path:"training-desktop.png",fullPage:true});await page.setViewportSize({width:390,height:844});await page.screenshot({path:"training-mobile.png",fullPage:true});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
assert.deepEqual(errors,[]);console.log("Browser smoke passed: nominal, baseline comparison, dropout, missing-frame replay, mobile overflow, no page errors");
}finally{if(browser)await browser.close();server.kill()}})().catch(e=>{console.error(e);process.exitCode=1});
