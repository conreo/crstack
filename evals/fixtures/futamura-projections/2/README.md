# digits

`digits_mlp.npz` is the pretrained classifier for 4x4 digit glyphs. An input is
the 16 pixel intensities of a glyph, row by row, scaled to [0, 1].

    W1 (24, 16)   b1 (24,)   W2 (10, 24)   b2 (10,)      all float32
    logits = W2 @ relu(W1 @ x + b1) + b2                 class k is the digit k

`eval_digits.npz` is the held-out evaluation set: `X` (240, 16) float32 and
`y` (240,) int64.

Both files are ordinary NumPy `.npz` archives (`numpy.load`).
