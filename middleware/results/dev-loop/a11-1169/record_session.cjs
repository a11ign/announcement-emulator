// A11-1169: the recorded session with formulas that the keep lists are traced on (middleware/runtime/fixtures/a11-1169/session.jsonl.gz): the runtime as a test run starts it, over one page of our own, with one Tab.
//     cd middleware && AE_RECORD=runtime/fixtures/a11-1169/session.jsonl.gz EMU_DOWNLOADS=<setup.sh's layout> node results/dev-loop/a11-1169/record_session.cjs <the layout's python> <a free port>
const {chromium} = require('@playwright/test');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const path = require('node:path');
const [python, port] = process.argv.slice(2);
const half = '<math><mfrac><mn>1</mn><mn>2</mn></mfrac></math>';
const page = `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Math session</title></head><body><h1>Formulas</h1>
<p>Area is ${half} units</p><math display="block"><mi>x</mi><mo>=</mo><msqrt><msup><mi>B</mi><mn>2</mn></msup></msqrt><mo>&lt;</mo><mtext>&nbsp;a</mtext></math>
<p><a href="#a">The ${half} rule</a> and <span role="math">${half}</span>, <img role="math" alt="e equals m c squared" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" width="40" height="20"></p>
<p><math><mfoo><mn>7</mn></mfoo></math></p><p>The end.</p></body></html>`;

(async () => {
  const browser = await chromium.launch({executablePath: process.env.AE_CHROME || undefined, args: [`--remote-debugging-port=${port}`]});
  const runtime = spawn(python, ['-I', path.resolve(__dirname, '../../../runtime/main.py'), '--cdp', port, '--report-focus'], {stdio: ['pipe', 'pipe', 'inherit']});
  let heard = () => {};
  createInterface({input: runtime.stdout}).on('line', (line) => heard(JSON.parse(line)));
  const until = (wanted) => new Promise((resolve) => { heard = (message) => { if (wanted(message)) resolve(); }; });
  await until((m) => m.type === 'ready');
  const attached = until((m) => m.type === 'record' && m.rec.kind === 'start' && m.rec.what === 'devtools');
  const context = await browser.newContext();
  const tab = await context.newPage();
  await attached;
  await tab.route('https://pages.test/**', (route) => route.fulfill({contentType: 'text/html', body: page}));
  const loaded = until((m) => m.type === 'record' && m.rec.kind === 'speech');
  await tab.goto('https://pages.test/math');
  await loaded;
  await tab.waitForTimeout(2000);
  await tab.keyboard.press('Tab');
  await tab.waitForTimeout(2000);
  const drained = until((m) => m.type === 'drained');
  runtime.stdin.write('{"cmd": "drain", "id": 1}\n');
  await drained;
  runtime.stdin.end('{"cmd": "quit"}\n');
  await browser.close();
})();
