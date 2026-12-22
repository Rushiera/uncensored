#!/usr/bin/env python
"""writers_report.py <stock.gguf> — list L8-L33 writer tensors (type / dims / nbytes)."""
import sys, re
from pathlib import Path
from collections import defaultdict

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent / 'src' / 'llama.cpp-b13594' / 'gguf-py'))
from gguf.gguf_reader import GGUFReader

PAT = re.compile(r'^blk\.(\d+)\.(attn_output|ssm_out|ffn_down_shexp|ffn_down_exps)\.weight$')


def main():
    r = GGUFReader(sys.argv[1], mode='r')
    types = defaultdict(list)
    total = 0
    for t in r.tensors:
        m = PAT.match(t.name)
        if not m:
            continue
        layer = int(m.group(1))
        comp = m.group(2)
        types[(layer, comp)].append((t.name, [int(x) for x in t.shape], t.tensor_type.name, t.n_bytes, int(t.data_offset)))
        total += 1
    print('matched writer tensors:', total)
    for (layer, comp) in sorted(types):
        items = types[(layer, comp)]
        it = items[0]
        print(f'L{layer} {comp}: n={len(items)} dims={it[1]} type={it[2]} nbytes={it[3]}')
    # also list all tensor names in blk.8 and blk.11 for architecture view
    names8 = [t.name for t in r.tensors if t.name.startswith('blk.8.')]
    print('\nblk.8 tensors (', len(names8), '):')
    for n in names8:
        print('  ', n)
    names_other = [t.name for t in r.tensors if not t.name.startswith('blk.')]
    print('\nnon-blk tensors (', len(names_other), '):')
    for n in names_other:
        print('  ', n)


if __name__ == '__main__':
    main()
