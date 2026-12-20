// Run with Chrome and playwright-core, against a running Violet v3 server.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");

async function main() {
  const browser = await chromium.launch({channel: "chrome", headless: true});
  try {
    const page = await browser.newPage({viewport: {width: 1280, height: 900}});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("response", r => { if (r.status() >= 400) errors.push(r.status() + " " + r.url()); });
    await page.goto(process.env.VIOLET_URL || "http://127.0.0.1:8543");
    await page.locator("#send:disabled").waitFor();
    assert.equal(await page.locator('[data-mode="purchases"]').getAttribute("aria-pressed"), "true");
    if (process.env.VIOLET_SCREENSHOT) await page.screenshot({path: process.env.VIOLET_SCREENSHOT});
    await page.getByRole("button", {name:"Model guide"}).click();
    await page.getByText("View the model ranking").click();
    await page.locator(".rank-list li").nth(11).waitFor();
    assert.match(await page.locator(".rank-list li").first().innerText(), /Linear SVM/);
    await page.keyboard.press("Escape");
    // A pasted score disclosure must not become a third purchase.
    await page.locator('[data-mode="multiple"]').click();
    await page.locator("#description").fill("Coffee before work , and payed for netflix\tShopping\nScores");
    await page.locator("#send").click();
    const purchases = page.locator(".purchase-table tbody tr");
    await purchases.nth(1).waitFor();
    assert.equal(await purchases.count(), 2);
    assert.deepEqual(await purchases.locator("td:first-child").allTextContents(), ["Coffee before work", "payed for netflix"]);
    assert.match(await purchases.first().innerText(), /Food/);
    assert.match(await purchases.nth(1).innerText(), /Entertainment/);
    assert.equal(await purchases.first().locator(".purchase-review").innerText(), "Needs review");
    await page.locator("[data-new-chat]").click();
    for (const [mode, n] of [["unified",1],["top3",3],["all",12]]) {
      await page.locator('[data-mode="' + mode + '"]').click();
      await page.locator("[data-prompt]").last().click();
      await page.locator("#send").click();
      const results = page.locator(".turn").last().locator(".model-result");
      await results.nth(n-1).waitFor({timeout:90000});
      assert.equal(await results.count(),n);
      assert.equal(await page.locator(".model-error").count(),0);
      if (mode === "unified") assert.match(await results.first().innerText(),/Food.*88\.2%.*Accepted/s);
      if (mode === "top3") assert.match(await results.last().innerText(),/vote share/);
      await results.first().locator("summary").click();
      assert.equal(await results.first().locator(".score-row").count(),7);
      console.log(mode + ": " + await page.locator(".reply-summary").last().innerText());
    }
    await page.locator("[data-new-chat]").click();
    await page.locator("#welcome").waitFor();
    await page.locator(".history-item").first().click();
    assert.equal(await page.locator(".turn").count(),3);
    await page.setViewportSize({width: 375,height:812});
    await page.locator(".menu-btn").click();
    await page.locator('[data-view="batch"]').click();
    assert.equal(await page.locator(".menu-btn").getAttribute("aria-expanded"),"false");
    await page.locator("#csv-file").setInputFiles({name:"test.csv",mimeType:"text/csv",buffer:Buffer.from('id,note\r\n001,طلبت pizza للبيت\r\n002,!!!\r\n')});
    await page.locator("#csv-run:enabled").waitFor();
    assert.equal(await page.locator("#csv-column").inputValue(),"1");
    await page.locator("#csv-run").click();
    await page.locator("#csv-download").waitFor();
    const [download] = await Promise.all([page.waitForEvent("download"),page.locator("#csv-download").click()]);
    const csv = await fs.readFile(await download.path(),"utf8");
    assert.match(csv,/001,طلبت pizza للبيت,Food,/);
    assert.match(csv,/002,!!!,,,Needs review,No completed purchase detected/);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    await page.locator(".menu-btn").click();
    await page.locator("[data-new-chat]").click();
    await page.locator("#welcome").waitFor();
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    assert.deepEqual(errors,[]);
    console.log("Passed model guide, all model views, history, mobile navigation, and CSV download.");
  } finally {await browser.close();}
}
main().catch(error=>{console.error(error); process.exitCode=1;});
