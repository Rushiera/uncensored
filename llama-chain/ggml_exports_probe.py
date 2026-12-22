#!/usr/bin/env python
"""Find which DLL exports ggml_quantize_chunk (try ctypes on each), else parse PE export table."""
import ctypes
import os
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

B = r"D:\Mau\WorkSpace\uncensored\llama-chain\b13594"


def pe_exports(path):
    """Minimal PE export-name parser (x64)."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] != b"MZ":
        return []
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        return []
    nsec = struct.unpack_from("<H", data, pe + 6)[0]
    optoff = pe + 24
    magic = struct.unpack_from("<H", data, optoff)[0]
    if magic != 0x20B:  # PE32+
        return []
    dd_off = optoff + 112
    exp_rva, exp_size = struct.unpack_from("<II", data, dd_off)
    if exp_rva == 0:
        return []
    sec_off = optoff + struct.unpack_from("<H", data, pe + 20)[0]
    sections = []
    for i in range(nsec):
        off = sec_off + 40 * i
        vsize, vaddr, rawsize, rawptr = struct.unpack_from("<IIII", data, off + 8)
        sections.append((vaddr, vsize, rawptr, rawsize))

    def rva_to_off(r):
        for vaddr, vsize, rawptr, rawsize in sections:
            if vaddr <= r < vaddr + max(vsize, rawsize):
                return rawptr + (r - vaddr)
        return None

    o = rva_to_off(exp_rva)
    if o is None:
        return []
    (characteristics, timestamp, major, minor, name_rva, base, numfuncs, numnames,
     addr_funcs, addr_names, addr_ords) = struct.unpack_from("<IIHHIIIIIII", data, o)
    names = []
    for i in range(numnames):
        nrva = struct.unpack_from("<I", data, rva_to_off(addr_names) + 4 * i)[0]
        no = rva_to_off(nrva)
        end = data.index(b"\0", no)
        names.append(data[no:end].decode("ascii", errors="replace"))
    return names


def main():
    for fn in ("ggml.dll", "ggml-base.dll", "llama.dll", "llama-common.dll"):
        p = os.path.join(B, fn)
        try:
            names = pe_exports(p)
        except Exception as e:  # noqa: BLE001
            print(fn, "parse fail:", e)
            continue
        hits = [n for n in names if "quantize" in n.lower()]
        print(fn, "exports", len(names), "quantize hits:", hits)


if __name__ == "__main__":
    main()
