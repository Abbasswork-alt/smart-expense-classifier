const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const source = fs.readFileSync("app/violet_v3_web/workspace.js", "utf8");
const make = tag => ({tag, children: [], setAttribute(){}, append(...nodes){this.children.push(...nodes)}});
const storage = new Map();
const calls = [];
const scope = {
  document: {createElement: make, getElementById: make},
  Option: function(label, value){this.value = value},
  window: {confirm: () => false},
  localStorage: {getItem: k => storage.get(k), setItem: (k,v) => storage.set(k,v)},
  crypto: require("node:crypto").webcrypto,
  fetch: async (url, opts) => {
    calls.push({url, ...opts});
    return {ok:true, json:async () => ({items:{}})};
  }
};
// Exercise the actual control functions independently of the full page.
vm.runInNewContext(source.slice(0,source.indexOf("  function effectiveMode()")) +
  source.slice(source.indexOf("  function profileHeaders"),source.indexOf("  function purchaseTable")) +
  "globalThis.controls = correctionControls; globalThis.headers = profileHeaders;})();", scope);

async function test(){
  const row = {choices:["Food","Shopping"], model_text:"coffee grinder", category:"Food"};
  let cell;
  function render(){
    cell = make("td");
    scope.controls(cell, row, render);
  }
  render();
  const select = cell.children[0];
  select.value = "Shopping";
  select.onchange();
  assert.equal(row.confirmedCategory, "Shopping");
  assert.equal(calls.length, 0);
  await cell.children[1].onclick();
  assert.equal(calls.length, 0);
  scope.window.confirm = () => true;
  await cell.children[1].onclick();
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, "/api/feedback");
  assert.deepEqual(JSON.parse(calls[0].body), {
    item:"coffee grinder", original:"Food", category:"Shopping", consent:true
  });
  const token = calls[0].headers["X-Violet-Profile"];
  assert.match(token,/^[a-f0-9]{64}$/);
  assert.equal(scope.headers()["X-Violet-Profile"], token);
  assert.match(row.feedbackMessage,/Saved/);
  console.log("Feedback controls passed");
}
test().catch(error => {console.error(error); process.exitCode = 1;});
