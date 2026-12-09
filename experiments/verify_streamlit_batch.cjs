// Install playwright-core or point NODE_PATH at its containing node_modules.
const { chromium } = require('playwright-core');
const fs = require('node:fs/promises');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    const page = await browser.newPage();
    await page.goto(process.env.EXPENSE_APP_URL || 'http://127.0.0.1:8537');
    const data = '\ufeffid,confidence,note\r\n001,001.70,paid the electricity bill\r\n002,NA,دفعت فاتورة الإنترنت\r\n003,,طلبت pizza للبيت\r\n004,keep,\r\n005,,!!!\r\n006," a,b ","pizza"\r\n';
    await page.locator('input[type=file]').setInputFiles({name:'fixture.csv', mimeType:'text/csv', buffer:Buffer.from(data)});
    await page.getByRole('combobox',{name:'Description column'}).click();
    await page.getByText('3. note',{exact:true}).last().click();
    await page.getByRole('button',{name:'Classify CSV',exact:true}).click();
    await page.getByText('6 rows classified',{exact:false}).waitFor();
    const link=page.getByText('Download classified CSV',{exact:true});
    const [download]=await Promise.all([page.waitForEvent('download'),link.click()]);
    const dest='reports/expense_audit/browser_download.csv';
    await download.saveAs(dest);
    const rows=(await fs.readFile(dest,'utf8')).replace(/^\ufeff/,'').trimEnd().split(/\r?\n/);
    assert.equal(rows.length,7);
    assert.equal(rows[0],'id,confidence,note,predicted_category,confidence_2,review_status,review_reason');
    for(const [i,prefix] of ['001,001.70,paid the electricity bill,Bills,','002,NA,دفعت فاتورة الإنترنت,Bills,','003,,طلبت pizza للبيت,Food,','004,keep,,, ,Needs review,Blank description'.replace(', ,',',,'),'005,,!!!,,,Needs review,No recognized words','006," a,b ",pizza,Food,'].entries()) assert.ok(rows[i+1].startsWith(prefix),rows[i+1]);
    const sample=rows[6].split(',').at(-2);
    await page.getByRole('textbox',{name:'Expense description'}).fill('pizza');
    await page.getByRole('button',{name:'Classify expense',exact:true}).click();
    await page.getByText(sample==='Accepted'?'Accepted':/Needs review · Confidence below/, {exact:true}).first().waitFor();
    await page.getByRole('textbox',{name:'Expense description'}).fill('receipt');
    await page.getByRole('button',{name:'Classify expense',exact:true}).click();
    await page.getByText('Needs review · Confidence below 60%',{exact:true}).waitFor();
    console.log('Passed actual upload, column choice, preview, download and single-result status.');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});

