"""A11-942: serves 18170 and 18515 as saved, with a script that reports what the box's browser does with them. Built on a11-937's cut_pages.py. Third parties' content stays under $HOME_DIR (ADR 0047).

    python3 box_report.py <config.json> --bind <address>      # the config is cut_pages.py's; each port's `report` is left false

Each report is $HOME_DIR/reports/<port>-<n>-env.json: the time zone, languages and clock, the page's errors, the scripts that ran, whether header, main and footer hold React's own keys, and every focusin, focusout and keydown with `defaultPrevented`, and each new `scrollLeft` of a box that scrolls sideways."""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'a11-937'))
import cut_pages

cut_pages.HOME_DIR = os.path.join(cut_pages.A11IGN, 'dev-loop-a11-942')
cut_pages.REPORT_KINDS = ('env',)

# Runs before the page's own scripts, so it keeps the browser's own timer and fetch.
ENV_SCRIPT = r"""<script>(function(){"use strict";
var I=window.setInterval.bind(window),T=window.setTimeout.bind(window),F=window.fetch.bind(window),N=window.Date,errors=[],log=[];
function name(e){return e&&e.tagName?e.tagName.toLowerCase()+"["+(e.getAttribute("aria-label")||(e.textContent||"").trim().slice(0,30))+"]":String(e&&e.nodeName)}
addEventListener("error",function(e){errors.push([Math.round(performance.now()),String(e.message||(e.target&&e.target.src)||"").slice(0,200)])},true);
var ce=console.error;console.error=function(){errors.push([Math.round(performance.now()),String(arguments[0]&&arguments[0].message||arguments[0]).slice(0,200)]);return ce.apply(console,arguments)};
["focusin","focusout","keydown"].forEach(function(t){addEventListener(t,function(e){T(function(){if(log.length<600)log.push([Math.round(performance.now()),t,e.key||"",name(e.target),e.defaultPrevented])},0)},true)});
var last=new WeakMap();addEventListener("scroll",function(e){var b=e.target;if(!b||!b.tagName||b.scrollWidth<=b.clientWidth+1)return;var x=Math.round(b.scrollLeft);if(last.get(b)!==x){last.set(b,x);if(log.length<600)log.push([Math.round(performance.now()),"scroll",x,b.tagName+" "+String(b.className).slice(0,40)+" of "+b.scrollWidth,false])}},true);
function react(s){var e=document.querySelector(s);return e?Object.keys(e).some(function(k){return k.indexOf("__react")===0}):null}
function send(){var o=Intl.DateTimeFormat().resolvedOptions();
F("%PATH%?kind=env",{method:"POST",body:JSON.stringify({now:Math.round(performance.now()),timeZone:o.timeZone,locale:o.locale,languages:navigator.languages,date:String(new N()),width:innerWidth,height:innerHeight,
header:react("header"),main:react("main"),footer:react("footer"),links:document.links.length,scripts:performance.getEntriesByType("resource").filter(function(r){return r.initiatorType==="script"}).map(function(r){return [r.name.slice(-120),Math.round(r.responseEnd),r.responseStatus]}),
errors:errors,log:log})}).catch(function(){})}
T(send,5000);I(send,20000)})();</script>"""

_with_scripts = cut_pages.Handler.with_scripts


def with_env(self, body):
    body = _with_scripts(self, body)
    return cut_pages.frozen.insert_first_in_head(body.decode('utf-8', 'surrogateescape'), ENV_SCRIPT.replace('%PATH%', cut_pages.REPORT_PATH)).encode('utf-8', 'surrogateescape')


cut_pages.Handler.with_scripts = with_env

if __name__ == '__main__': cut_pages.main(sys.argv[1:])
