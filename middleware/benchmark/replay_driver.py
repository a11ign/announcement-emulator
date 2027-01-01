"""One run of one side over the made inputs, with no browser, in a process of its own (compare.py starts it):

    python -s -P -B replay_driver.py count|time|once <side> <inputs> <out.json> <case>...

`count` gives, for each case and stage, the calls made and the nodes and bytes handled; `time` gives the seconds, cold (the first pass of the process) and warm (the passes after it); `once` gives one cold pass of the replay alone, which is what the short comparison runs. `EMU_DOWNLOADS` is the layout with NVDA's
source. The stages are the runtime's own calls: `conversion` (the browser's raw answers to the node list), `transport` (the node list from the page's reader process to the runtime) and `replay` (a recorded session through `main.Feed`)."""
import json, lzma, os, shutil, sys, tempfile, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import probe      # noqa: E402

SAMPLE_SECONDS = 0.1      # a warm stage is run again and again for this long and the mean taken: one pass of a small page's transport is under a millisecond, which no clock tells from noise
WARM_SAMPLES = 5
MEASURES_OF_TIME = ('ms', 'speechMs', 'sweepMs', 'bootMs', 'treeMs', 'waitedMs')      # what a record says of how long something took: not the same twice, and no part of what was predicted


def unpacked(path, into):
    """The file unpacked a piece at a time: held whole, a large case's input was the most the process ever held, and that was read as the side's memory."""
    target = os.path.join(into, os.path.basename(path)[:-3])
    with lzma.open(path) as f, open(target, 'wb') as out: shutil.copyfileobj(f, out)
    return target


class Case:
    """One case's inputs and the stages over them. A stage that needs a name the side does not have raises, and is told as not comparable."""
    def __init__(self, inputs, name, work):
        self.raw_path = os.path.join(inputs, f'{name}.raw.json.xz')      # read by `conversion` alone: a run of the replay holds none of it
        self.session = unpacked(os.path.join(inputs, f'{name}.session.jsonl.xz'), work)
        self.tree = None

    def conversion(self):
        import axtree, page_dom
        with lzma.open(self.raw_path) as f: raw = json.loads(f.read())

        def run():
            raw['_dom'] = page_dom.Dom.of(raw)
            self.tree = axtree.Converter().convert(raw, retain=True)
            return {'nodes': len(self.tree['nodes'])}
        return run

    def transport(self):
        import page_reader
        tree = self.tree
        reader = types.SimpleNamespace(cost={}, mismatches=[], ax_found=[])

        def run():
            lines = [page_reader.line_of(message) for message in page_reader.answer_lines(1, tree, [], reader)]
            messages = [json.loads(line) for line in lines]
            changed = {ix: node for message in messages for ix, node in message.get('nodes', ())}
            page_reader.PageProcess._tree_of(types.SimpleNamespace(nodes=[]), messages[-1]['count'], changed)
            return {'nodes': len(changed), 'bytes': sum(len(line.encode()) for line in lines)}
        return run

    def replay(self, sweeps=False):
        import replay

        def run():
            records, stats = replay.replay(self.session, sweeps=sweeps, report_focus=True)
            return {'records': records, 'stats': stats}
        return run


STAGES = ('conversion', 'transport', 'replay')


def predicted(answer):
    """What a replay predicted, without how long it took."""
    def steady(value):
        if isinstance(value, dict): return {key: steady(each) for key, each in value.items() if key not in MEASURES_OF_TIME}
        return [steady(each) for each in value] if isinstance(value, list) else value
    return steady(answer)


def count(case, side):
    found = {}
    for stage in STAGES:
        try:
            run = getattr(case, stage)()
            answer, calls, parts = probe.counted(run, side)
        except (ImportError, AttributeError, TypeError) as e:
            found[stage] = {'missing': f'{type(e).__name__}: {e}'}
            continue
        if stage == 'replay': found[stage] = {'calls': calls, 'parts': parts, 'answer': predicted(answer)}
        else: found[stage] = {'calls': calls, **answer}
    return found


def seconds_of(work):
    began = time.perf_counter(); work()
    return time.perf_counter() - began


def warm(run):
    samples = []
    for _ in range(WARM_SAMPLES):
        began, times = time.perf_counter(), 0
        while not times or time.perf_counter() - began < SAMPLE_SECONDS: run(); times += 1
        samples.append((time.perf_counter() - began) / times)
    return samples


def cpu_seconds(): return sum(os.times()[:4])      # its own and its ended children's: the sweeper ends with the replay


def timed(case, latency):
    """{stage: figures} of one case. The replay is made with its sweeps, as a run makes them: once cold, and once warm."""
    found = {}
    for stage in ('conversion', 'transport'):
        try:
            run = getattr(case, stage)()
            answer = {}
            cold = seconds_of(lambda: answer.update(run()))
            found[stage] = {'cold': [cold], 'warm': warm(run), **answer}
        except (ImportError, AttributeError, TypeError) as e: found[stage] = {'missing': f'{type(e).__name__}: {e}'}
    try:
        run = case.replay(sweeps=True)
        replay = {}
        for temperature in ('cold', 'warm'):
            latency.samples = []; spent = cpu_seconds(); answer = {}
            wall = seconds_of(lambda: answer.update(run()))
            spoken = sum(record.get('kind') == 'speech' for record in answer['records'])
            replay.setdefault('answer', predicted(answer))
            replay[temperature] = {'wall': [wall], 'latency': latency.samples, 'cpuPerAnnouncement': [(cpu_seconds() - spent) / max(spoken, 1)], 'announcements': spoken}
        found['replay'] = replay
    except (ImportError, AttributeError, TypeError) as e: found['replay'] = {'missing': f'{type(e).__name__}: {e}'}
    return found


def once(case, latency):
    """{stage: figures} of one case from one pass: the cold replay with its sweeps, its processor time, and what it predicted."""
    try:
        run = case.replay(sweeps=True)
        latency.samples = []; answer = {}; spent = cpu_seconds()
        wall = seconds_of(lambda: answer.update(run()))
        processor = cpu_seconds() - spent
    except (ImportError, AttributeError, TypeError) as e: return {'replay': {'missing': f'{type(e).__name__}: {e}'}}
    return {'replay': {'cold': {'wall': [wall], 'cpu': [processor], 'latency': latency.samples}, 'answer': predicted(answer)}}


def main(argv):
    mode, side, inputs, out, *names = argv
    side = os.path.realpath(side)
    sys.path.insert(0, os.path.join(side, 'middleware', 'runtime'))
    out, inputs = os.path.abspath(out), os.path.abspath(inputs)      # NVDA's boot changes the working directory
    with tempfile.TemporaryDirectory(prefix='benchmark-inputs-') as work:
        first = Case(inputs, names[0], work)
        import main as runtime
        from predictor.predictor import Predictor
        if mode == 'count':
            count(first, side)      # uncounted: what is loaded and cached on a first use is no case's own, and would make the smaller page of a growth look larger
            cases = {name: count(Case(inputs, name, work), side) for name in names}
        else:
            latency = probe.Latency()
            latency.attach(runtime.Feed, Predictor)
            run_of = once if mode == 'once' else timed
            cases = {name: run_of(Case(inputs, name, work), latency) for name in names}
        hashes, elsewhere = probe.loaded_code(side, os.path.realpath(os.environ['EMU_DOWNLOADS']))
    with open(out, 'w', encoding='utf-8') as f: json.dump({'cases': cases, 'loaded': hashes, 'elsewhere': elsewhere, 'python': sys.version.split()[0]}, f)


if __name__ == '__main__': main(sys.argv[1:])
