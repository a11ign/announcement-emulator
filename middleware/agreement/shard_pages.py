"""Split a round's held-out pages into shards, so that the readings of one run can be made side by side (A11-624, results/agreement-round-4/rule.md, "What changes" 4).

    python3 shard_pages.py <held-out-pages.json> <k> <out dir>      writes <out dir>/shard-1.json ... shard-<k>.json

`shard-<i>.json` is `held-out-pages.json` with its `sample` cut down to the pages in place `i, i+k, i+2k, ...` of the file's own order (the first shard is places 1, 1+k, ...), every page in exactly one shard,
and every other key as it is. A shard is a pages file, so `run_round2_readings.sh` and the corpus test take it as they take the whole (`CORPUS_PAGES`); neither is changed. `k` is at least 1 and at most
the number of pages, so no shard is empty. `merge_shards.py` puts the shards' runs together again."""
import json, os, sys


def shards(pages, k):
    """`pages` (the document of a pages file) cut into `k` documents, the sample dealt out in turn."""
    count = len(pages['sample'])
    if k < 1: raise ValueError(f'{k} shards: at least 1')
    if k > count: raise ValueError(f'{k} shards of {count} pages: a shard would be empty')
    return [{**pages, 'sample': pages['sample'][i::k]} for i in range(k)]


def main(argv):
    if len(argv) != 3: sys.exit(__doc__)
    pages_file, k, out = argv
    try:
        with open(pages_file, encoding='utf-8') as f: pages = json.load(f)
        parts = shards(pages, int(k))
    except (OSError, ValueError) as e: sys.exit(f'shard_pages.py: {e}')
    os.makedirs(out, exist_ok=True)
    for i, part in enumerate(parts, 1):
        with open(os.path.join(out, f'shard-{i}.json'), 'w', encoding='utf-8') as f: json.dump(part, f, indent=1, ensure_ascii=False); f.write('\n')
    print(f'{len(parts)} shards of {", ".join(str(len(p["sample"])) for p in parts)} pages')


if __name__ == '__main__': main(sys.argv[1:])
