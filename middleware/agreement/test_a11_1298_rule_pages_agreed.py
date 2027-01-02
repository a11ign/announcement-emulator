"""A11-1298: the geometry cases that agree, held. Foresay is run on one DevTools read of each page in the two builds it reads with (`rule_pages/fixtures/`) and says what the fleet's NVDA said of the same page
(`rule_pages/results/geometry/nvda.json`, which names the job and the versions): the lists, the lines of browse mode and the Tab stops. No browser and no Windows.

A Tab stop whose words need the browser's own Tab is `None` on Foresay's side (`rule_pages/said.py`) and is not asked here; how many there are is held, so that none is left out unseen."""
import json, pathlib, sys, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'emu')]
from paths import DOWNLOADS
HAVE = (DOWNLOADS / 'nvda-src' / 'source').is_dir()

if HAVE: from rule_pages import agreed, compare

RESULTS = HERE / 'rule_pages' / 'results' / 'geometry'
BUILDS = ('159', '160')
LISTS = ('links', 'formFields', 'graphics', 'lines')
NOT_ASKED = 40      # of the 402 stops of the nine pages


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class GeometryCasesThatAgree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.said = {build: agreed.said('geometry', build) for build in BUILDS}
        cls.nvda = {page: passes[0] for page, passes in json.loads((RESULTS / 'nvda.json').read_text())['pages'].items()}
        compared = json.loads((RESULTS / 'comparison.json').read_text())
        cls.agreeing = {name for name, status in next(iter(compared.values()))['cases'].items() if all(build['cases'][name] == 'agrees' for build in compared.values())}
        cls.names = compare.names_of(next(iter(compared.values()))['cases'])

    def held(self, phrases):
        """The phrases less those of a case that does not agree: what is said of no case is held too."""
        return [phrase for phrase in phrases if compare.case_of(phrase, self.names) not in set(self.names.values()) - self.agreeing]

    def test_every_geometry_case_is_held(self):
        self.assertEqual(len(self.agreeing), 162)

    def test_the_lists_and_the_lines_are_nvdas(self):
        for build, pages in self.said.items():
            self.assertEqual(sorted(pages), sorted(self.nvda))
            for page, said in pages.items():
                for kind in LISTS:
                    with self.subTest(build=build, page=page, kind=kind):
                        self.assertEqual(self.held(said[kind]), self.held(self.nvda[page][kind]))

    def test_the_tab_stops_are_nvdas(self):
        for build, pages in self.said.items():
            not_asked = 0
            for page, said in pages.items():
                heard = self.nvda[page]['tab']
                with self.subTest(build=build, page=page):
                    self.assertEqual(len(said['tab']), len(heard))
                    for foresay, nvda in zip(said['tab'], heard):
                        if foresay is None: not_asked += 1
                        else: self.assertEqual(self.held([foresay]), self.held([nvda]))
            with self.subTest(build=build): self.assertEqual(not_asked, NOT_ASKED)


if __name__ == '__main__': unittest.main()
