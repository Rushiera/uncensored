#!/usr/bin/env python
"""Inspect a GGUF: metadata KV + tensor list (name / shape / type / nbytes).
usage: gguf_inspect.py <path> [filter-substring] [--kv-only]
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent / 'src' / 'llama.cpp-b13594' / 'gguf-py'))
from gguf.gguf_reader import GGUFReader


def main():
    path = sys.argv[1]
    flt = sys.argv[2] if len(sys.argv) > 2 else None
    kv_only = '--kv-only' in sys.argv
    r = GGUFReader(path, mode='r')
    print('FILE:', path)
    print('FIELDS:', len(r.fields), 'TENSORS:', len(r.tensors))
    print('--- KV ---')
    for key, f in r.fields.items():
        if key.startswith('GGUF.'):
            print(' ', key, '=', f.parts[-1])
            continue
        if key.startswith('tokenizer.ggml.tokens') or key.startswith('tokenizer.ggml.token_type') or key.startswith('tokenizer.ggml.merges'):
            print(' ', key, '= <len', len(f.data), '>')
            continue
        v = f.contents()
        s = repr(v)
        if len(s) > 200:
            s = s[:200] + f'...({len(s)} chars)'
        print(' ', key, '=', s)
    if kv_only:
        return
    print('--- TENSORS ---')
    n = 0
    for t in r.tensors:
        if flt and flt not in t.name:
            continue
        print(' ', t.name, 'ne=', [int(x) for x in t.shape], 'type=', t.tensor_type.name, 'nbytes=', t.n_bytes, 'off=', t.data_offset)
        n += 1
    print('matched', n)


if __name__ == '__main__':
    main()
