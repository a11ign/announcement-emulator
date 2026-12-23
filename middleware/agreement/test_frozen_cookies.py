"""A11-865: a saved page's cookies live as long as the page meant. The clock script moves the page's `Date`, and the browser expires cookies by the real clock. Run with node, as test_frozen_pages.py runs the clock's."""
import json, os, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frozen_pages as fp             # noqa: E402
from test_frozen_pages import NODE    # noqa: E402

CLOCK = '2026-12-17T08:00:00.000Z'
TWO_DAYS_ON = '2026-12-19T08:00:00.000Z'      # the browser's clock where the page is read
TWO_DAYS_BEFORE = '2026-12-15T08:00:00.000Z'
DAY_MS = 24 * 60 * 60 * 1000


@unittest.skipUnless(NODE, 'node is not on this host')
class CookieClock(unittest.TestCase):
    def written(self, page_code, real_now=TWO_DAYS_ON):
        """What reaches the browser's cookie setter from `page_code`, run under the clock script where the browser's own clock reads `real_now`."""
        script = fp.clock_script(CLOCK).removeprefix('<script>').removesuffix('</script>')
        program = '''const vm = require("vm"); const context = { JSON }; context.globalThis = context; vm.createContext(context);
        vm.runInContext(`var real = Date.parse(${JSON.stringify(process.argv[3])}); Date.now = () => real;
          var written = []; function Document() {}
          Object.defineProperty(Document.prototype, "cookie", { configurable: true, enumerable: true, get() { return "kept=1; other=2" }, set(v) { written.push(v) } });
          var document = new Document();`, context);
        vm.runInContext(process.argv[1], context);
        vm.runInContext(process.argv[2], context);
        console.log(JSON.stringify({ written: vm.runInContext("written", context), read: vm.runInContext("document.cookie", context) }));'''
        return json.loads(subprocess.run([NODE, '-e', program, script, page_code, real_now], capture_output=True, text=True, check=True).stdout)

    def left_ms(self, cookie, real_now=TWO_DAYS_ON):
        """How long the browser, reading `real_now`, would keep `cookie`: its `expires` against that clock."""
        expires = cookie.split('expires=')[1].split(';')[0]
        program = 'console.log(Date.parse(process.argv[1]) - Date.parse(process.argv[2]))'
        return int(subprocess.run([NODE, '-e', program, expires, real_now], capture_output=True, text=True, check=True).stdout)

    def test_a_cookie_of_one_day_is_kept_a_day_on_a_clock_behind_or_ahead_of_the_browsers(self):
        page = 'var d = new Date(); d.setTime(d.getTime() + 24*60*60*1000); document.cookie = "t=1; expires=" + d.toUTCString() + "; path=/"'
        for real_now in (TWO_DAYS_ON, TWO_DAYS_BEFORE):
            [cookie] = self.written(page, real_now)['written']
            self.assertAlmostEqual(self.left_ms(cookie, real_now), DAY_MS, delta=1000, msg=real_now)
            self.assertTrue(cookie.startswith('t=1; expires=') and cookie.endswith('; path=/'), cookie)

    def test_a_deletion_still_deletes(self):
        page = '''document.cookie = "a=; expires=Thu, 01 Jan 1970 00:00:00 GMT";
        document.cookie = "b=; Expires=Thu, 01-Jan-1970 00:00:01 GMT; path=/";
        var d = new Date(); d.setTime(d.getTime() - 1000); document.cookie = "c=; expires=" + d.toUTCString();'''
        for real_now in (TWO_DAYS_ON, TWO_DAYS_BEFORE):
            for cookie in self.written(page, real_now)['written']:
                self.assertLess(self.left_ms(cookie.replace('Expires=', 'expires='), real_now), 0, f'{real_now} {cookie}')

    def test_a_date_written_with_a_zone_is_read_as_utc_as_the_browser_reads_it(self):
        [cookie] = self.written('document.cookie = "a=1; expires=Fri Dec 18 2026 08:00:00 GMT+0100 (Central European Standard Time)"')['written']
        self.assertEqual(self.left_ms(cookie), DAY_MS)

    def test_a_year_after_a_hyphen_is_not_taken_for_a_zone_and_a_year_50_to_69_is_this_century(self):
        for date in ('08:00:00 17-Jan-2027', 'Sun, 17 Jan 50 08:00:00 GMT', 'Sunday, 17-Jan-69 08:00:00 GMT'):
            [cookie] = self.written(f'document.cookie = "k=1; expires={date}"')['written']
            self.assertGreater(self.left_ms(cookie), 20 * DAY_MS, f'{date} -> {cookie}')

    def test_a_cookie_with_no_date_the_browser_takes_is_written_as_the_page_wrote_it(self):
        cookies = ['a=1', 'b=2; path=/; max-age=60', 'expires=Fri, 18 Dec 2026 08:00:00 GMT', 'c=3; expires=0', 'd=4; expires=', 'e=5; expires=Invalid Date']
        self.assertEqual(self.written(''.join(f'document.cookie = {json.dumps(c)};' for c in cookies))['written'], cookies)

    def test_reading_cookies_is_unchanged(self):
        self.assertEqual(self.written('')['read'], 'kept=1; other=2')


if __name__ == '__main__': unittest.main()
