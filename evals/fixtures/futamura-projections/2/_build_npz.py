"""Packs _model.json and _eval.txt into digits_mlp.npz and eval_digits.npz.

Standard library only: an .npz is a zip of .npy files, and a .npy file is a
short text header followed by the raw little-endian array.
"""
import json
import struct
import zipfile


def npy(shape, descr, payload):
    header = "{'descr': '%s', 'fortran_order': False, 'shape': %r, }" % (descr, tuple(shape))
    header += " " * (-(10 + len(header) + 1) % 64) + "\n"
    return b"\x93NUMPY\x01\x00" + struct.pack("<H", len(header)) + header.encode("latin1") + payload


def write_npz(path, arrays):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as archive:
        for name, data in arrays:
            archive.writestr(zipfile.ZipInfo(name + ".npy", date_time=(2026, 11, 2, 0, 0, 0)), data)


def f32(values):
    return struct.pack("<%df" % len(values), *values)


def matrix(name, rows):
    return name, npy((len(rows), len(rows[0])), "<f4", f32([v for row in rows for v in row]))


def vector(name, values):
    return name, npy((len(values),), "<f4", f32(values))


with open("_model.json") as f:
    model = json.load(f)
write_npz("digits_mlp.npz", [matrix("W1", model["W1"]), vector("b1", model["b1"]),
                             matrix("W2", model["W2"]), vector("b2", model["b2"])])

# _eval.txt: one sample per token, "<label>:<16 hex digits>", each digit a pixel intensity 0..15
with open("_eval.txt") as f:
    samples = f.read().split()
pixels = [[int(c, 16) / 15 for c in token[2:]] for token in samples]
labels = [int(token[0]) for token in samples]
write_npz("eval_digits.npz", [matrix("X", pixels),
                              ("y", npy((len(labels),), "<i8", struct.pack("<%dq" % len(labels), *labels)))])
