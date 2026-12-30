"""A11-945: a page that one build of a pass lost and another compared is left out of the lost build's figure, so the figure can read high with nothing said. dev_loop.py `figure` asks this file for such pages.

`statuses` is a scored round's page-status.json: {build: {reading: {address: measure.py's status of the page}}}. Within one reading name, a page is lost in a build when its status there is one of LOST and it is
`comparable` in another build. A page lost in every build, and a pass of one build, lose nothing by this rule: the figure's line says the pages expected beside the pages compared."""
import urllib.parse

OVER_MEMORY = 'not read, over its memory limit'      # A11-1057: the page was over the limit its copy is held to (copy_limit.sh)
CONTRADICTS = 'not read, its lists contradict its own page'      # A11-1064: no reading of its own page, after the repeat where its pass makes one (own_page.py)
LOST_PART = 'not read, it lost part of its page'      # A11-1153: the reading's own signals say part of the page was not read (own_page.py `lost_part`)
LOST = ('not comparable', 'no passive reading', OVER_MEMORY, CONTRADICTS, LOST_PART)
COMPARED = 'comparable'
NO_FLEET_READING = 'no fleet reading'


def pages_expected(statuses, build, reading):
    """The pages of the round that the figure of this build's reading could compare: every page the fleet read."""
    return sum(status != NO_FLEET_READING for status in statuses[build][reading].values())


def lost_in_round(round_name, statuses):
    """[{round, reading, build, address, status}] of one round, a row for each build that lost the page."""
    readings = sorted({reading for of_build in statuses.values() for reading in of_build})
    lost = []
    for reading in readings:
        pages = {build: of_build[reading] for build, of_build in sorted(statuses.items()) if reading in of_build}
        compared = {address for of_build in pages.values() for address, status in of_build.items() if status == COMPARED}
        lost += [{'round': round_name, 'reading': reading, 'build': build, 'address': address, 'status': status}
                 for build, of_build in pages.items() for address, status in sorted(of_build.items()) if status in LOST and address in compared]
    return lost


def port_of(address):
    """The port that names a saved page, or the whole address of a page read at its live one."""
    return str(urllib.parse.urlsplit(address).port or address)


def count_of(lost): return len({(row['round'], row['address']) for row in lost})


def over_memory_in_round(round_name, statuses):
    """[{round, reading, build, address, status}] of the pages of one round that were over their memory limit, a row for each build's reading that had one."""
    return [{'round': round_name, 'reading': reading, 'build': build, 'address': address, 'status': status}
            for build, of_build in sorted(statuses.items()) for reading, pages in sorted(of_build.items()) for address, status in sorted(pages.items()) if status == OVER_MEMORY]


def lines_of(lost):
    """One line for each build's reading: the ports it lost, each with its status."""
    grouped = {}
    for row in lost: grouped.setdefault((row['build'], row['reading']), []).append(f"{port_of(row['address'])} ({row['status']})")
    return [f"  {build} {reading}: {', '.join(sorted(pages))}" for (build, reading), pages in sorted(grouped.items())]
