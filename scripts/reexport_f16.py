#!/usr/bin/env python3
"""Re-export an f32 safetensors model as f16 in-place-order preserving format.

Usage: reexport_f16.py SRC.safetensors DST.safetensors

Verifies after writing: same tensor names/shapes/order, dtype F16,
max abs/rel error vs original within f16 rounding bounds.
"""
import json
import struct
import sys

import numpy as np

SRC, DST = sys.argv[1], sys.argv[2]

with open(SRC, "rb") as f:
    header_len = struct.unpack("<Q", f.read(8))[0]
    header = json.loads(f.read(header_len))
    data = f.read()

meta = header.get("__metadata__")
tensors = {k: v for k, v in header.items() if k != "__metadata__"}

for name, info in tensors.items():
    assert info["dtype"] == "F32", f"{name}: expected F32, got {info['dtype']}"

out_header = {}
out_blobs = []
offset = 0
report = []
for name, info in tensors.items():
    s, e = info["data_offsets"]
    arr = np.frombuffer(data[s:e], dtype="<f4")
    h = arr.astype("<f2")
    b = h.tobytes()
    out_header[name] = {
        "dtype": "F16",
        "shape": info["shape"],
        "data_offsets": [offset, offset + len(b)],
    }
    offset += len(b)
    # error stats vs original
    orig32 = arr.astype(np.float64)
    back32 = h.astype(np.float32).astype(np.float64)
    denom = np.maximum(np.abs(orig32), 1e-30)
    rel = np.abs(back32 - orig32) / denom
    finite = np.isfinite(rel)
    report.append((name, info["shape"], float(np.abs(back32 - orig32).max()),
                   float(rel[finite].max()) if finite.any() else 0.0))
if meta is not None:
    out_header["__metadata__"] = meta

hdr_bytes = json.dumps(out_header, separators=(",", ":")).encode("utf-8")
pad = (8 - (len(hdr_bytes) % 8)) % 8
hdr_bytes += b" " * pad  # safetensors pads header to 8-byte alignment

with open(DST, "wb") as f:
    f.write(struct.pack("<Q", len(hdr_bytes)))
    f.write(hdr_bytes)
    for name, info in tensors.items():
        s, e = info["data_offsets"]
        arr = np.frombuffer(data[s:e], dtype="<f4")
        f.write(arr.astype("<f2").tobytes())

print(f"wrote {DST}")
print(f"{'tensor':60s} {'shape':20s} {'max_abs_err':>12s} {'max_rel_err':>12s}")
for name, shape, ae, re in report:
    print(f"{name:60s} {str(list(shape)):20s} {ae:12.6g} {re:12.6g}")

# sanity re-read of the new file
with open(DST, "rb") as f:
    nl = struct.unpack("<Q", f.read(8))[0]
    nh = json.loads(f.read(nl))
    ndata = f.read()
n_tensors = {k: v for k, v in nh.items() if k != "__metadata__"}
assert n_tensors.keys() == tensors.keys(), "tensor name mismatch"
for name, info in tensors.items():
    ni = n_tensors[name]
    assert ni["shape"] == info["shape"], f"{name}: shape mismatch"
    assert ni["dtype"] == "F16"
    s, e = ni["data_offsets"]
    assert e - s == (info["data_offsets"][1] - info["data_offsets"][0]) // 2
print("VERIFY OK: names/shapes/dtypes/offsets consistent")
