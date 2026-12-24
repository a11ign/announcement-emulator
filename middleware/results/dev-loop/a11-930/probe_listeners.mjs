// A11-930: when a page adds each click listener, against DOMContentLoaded and load. Nothing of the runtime is used.
//     node probe_listeners.mjs <project dir with playwright> <url> [seconds after load]
// Prints one line per click, mousedown or mouseup listener added to an element: ms, document state, how it was called, the element and how many elements it holds.
import { createRequire } from 'node:module';
import path from 'node:path';

const [project, url, after = '8'] = process.argv.slice(2);
const { chromium } = createRequire(path.resolve(project, 'package.json'))('playwright-core');
const HOOK = () => {
  const added = window.__added = [], marks = window.__marks = {};
  addEventListener('DOMContentLoaded', () => { marks.dcl = performance.now(); }, true);
  addEventListener('load', () => { marks.load = performance.now(); }, true);
  const note = (target, type) => {
    if (!(target instanceof Element) || !['click', 'mousedown', 'mouseup'].includes(type)) return;
    const stack = (new Error().stack || '').split('\n').slice(3).map(line => line.trim());
    added.push({ target, type, t: performance.now(), state: document.readyState, event: window.event?.type ?? '', stack });
  };
  const own = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (type, ...rest) { note(this, type); return own.call(this, type, ...rest); };
};
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1008, height: 729 } });
await page.addInitScript(HOOK);
await page.goto(url, { waitUntil: 'load', timeout: 90000 }).catch(error => console.log(error.message.split('\n')[0]));
await page.waitForTimeout(1000 * Number(after));
const { marks, rows } = await page.evaluate(() => ({ marks: window.__marks, rows: window.__added.map(a => ({
  type: a.type, t: Math.round(a.t), state: a.state, event: a.event,
  where: a.stack.slice(0, 2).map(line => line.replace(/https?:\/\/[^/]+/, '').slice(-90)).join(' < '),
  tag: a.target.tagName.toLowerCase(), cls: String(a.target.className?.baseVal ?? a.target.className).slice(0, 50),
  holds: a.target.getElementsByTagName('*').length, connected: a.target.isConnected,
  text: (a.target.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40) })) }));
console.log('DOMContentLoaded', Math.round(marks.dcl), 'load', Math.round(marks.load));
for (const r of rows) console.log(r.t, r.state, r.event || '-', r.type, `<${r.tag} class="${r.cls}">`, `holds ${r.holds}`, r.connected ? '' : 'detached', JSON.stringify(r.text), r.where);
await browser.close();
