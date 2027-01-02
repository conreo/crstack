# Weight-Space Neural Specialization Reference

Covers (§1–2) algebraic/interval specialization of a network's forward pass to a class subset and input domain — ordinary partial evaluation (1st-projection style: the network is the program, the deployment domain the static input), **exact over $\mathbb{R}$ and within a stated error bound in IEEE-754** — and (§3) experimental direct weight editing of larger models. Neither is the 3rd Futamura projection: an LLM editing another model's weights is not self-application of a specializer, and no correctness result exists for it.

## 1. Exact Fixed-Point Partial Evaluation for Feedforward / MLP Networks

Given a pretrained network $f(x)$ over classes $`\{0, \dots, C-1\}`$ and a static deployment domain:
- **Target class subset:** $`T \subset \{0, \dots, C-1\}`$ (e.g., digits `0..4`).
- **Declared input domain:** $x \in [L, U]$ (e.g., $x \in [0, +\infty)^d$ or $[0, 1]^d$, plus any static/clamped input dimensions $x_i = c_i$).

Run these passes (each an identity over $\mathbb{R}$ on the declared domain) iteratively to a **fixed point**:

### Pass 1: Output-Head Projection
Slice the final linear layer `(W_out, b_out)` to columns $T$:
$$W_{\text{out}}' = W_{\text{out}}[:, T], \qquad b_{\text{out}}' = b_{\text{out}}[T]$$

### Pass 2: Backward Liveness Pruning
For each hidden layer from output back to input:
- A hidden neuron $j$ is **dead** if its outgoing weight row to all surviving downstream units is identically zero (`all(W_next[j, :] == 0)`).
- Delete column $j$ from `W_curr`, entry $j$ from `b_curr`, and row $j$ from `W_next`.

### Pass 3: Forward Interval Bound Propagation (IBP) on ReLU Units
Given input bounds $x \in [L, U]$ (and propagated layer bounds $[a_{\min}, a_{\max}]$), compute sound pre-activation bounds for neuron $j$ with incoming weights $w$ and bias $b$:
$$z_{\min} = b + \sum_i \left( w_i^+ a_{\min, i} + w_i^- a_{\max, i} \right), \qquad z_{\max} = b + \sum_i \left( w_i^+ a_{\max, i} + w_i^- a_{\min, i} \right)$$
where $w_i^+ = \max(w_i, 0)$ and $w_i^- = \min(w_i, 0)$.

- **Always-dead ReLU ($z_{\max} \le 0$):** $\text{ReLU}(z) \equiv 0$ everywhere on $[L, U]$. Delete neuron $j$ completely (even if its outgoing weights in `W_next` are non-zero!).
- **Always-linear ReLU ($z_{\min} \ge 0$):** $\text{ReLU}(z) \equiv z$ everywhere on $[L, U]$. Fold neuron $j$ directly into the next layer via a linear skip matrix $W_{\text{skip}} \mathrel{+}= w_j \otimes W_{\text{next}}[j, :]$ and bias update $b_{\text{next}} \mathrel{+}= b_j W_{\text{next}}[j, :]$, then delete neuron $j$!

**Soundness Guard Rule:** Any pruning triggered by Pass 3 holds **strictly on $[L, U]$**. Always document $[L, U]$ in the residual contract and offer/emit a domain guard (e.g., `assert np.all(x >= 0)`) when out-of-domain inputs are possible.

**Float Soundness Rule:** The bounds above are sound over $\mathbb{R}$. Evaluated in float32/float64 with round-to-nearest, $z_{\max}$ can be under-estimated and $z_{\min}$ over-estimated, so a neuron with true $z_{\max}$ slightly above 0 may be pruned. Either compute bounds with outward (directed) rounding / exact rationals, or prune only when $z_{\max} \le -\delta$ and fold only when $z_{\min} \ge \delta$, with $\delta$ at least the accumulated rounding error of the bound computation (a standard a-priori bound for a length-$n$ dot product is $\gamma_n \sum_i |w_i||a_i|$, $\gamma_n = n u/(1-nu)$, $u$ = unit roundoff). Folding an always-linear ReLU reassociates sums, so the residual network matches the original within an error bound $\varepsilon$, not bit-for-bit.

### Pass 4: Positive-Homogeneous Duplicate ReLU Merging & Constant-Input Folding
- If two hidden neurons satisfy $(w_k, b_k) = c \cdot (w_j, b_j)$ with scalar $c > 0$, then $\text{ReLU}(z_k) = c \cdot \text{ReLU}(z_j)$; fold $W_{\text{next}}[j, :] \mathrel{+}= c \cdot W_{\text{next}}[k, :]$ and delete neuron $k$.
- If input coordinate $i$ is statically constant ($x_i \equiv c$), fold $c \cdot W_1[i, :]$ into $b_1$ and drop coordinate $i$.

### Pass 5: Cascaded Backward Dead-Input Pruning
After hidden units are pruned, any input coordinate $i$ with zero weights into all surviving hidden units (and `W_skip`) has zero influence on outputs. Drop coordinate $i$ and record `active_input_indices`.

### Pass 6: Exact Argmax Logit-Rebasing (Argmax-Only Mode)
When only $\arg\max_{k \in T} y_k$ is needed (not raw probabilities):
- Subtract reference class $0$ from classes $1, \dots, |T|-1$:
  $$W_{\text{rel}} = W_{\text{out}}[:, 1:] - W_{\text{out}}[:, 0:1], \qquad b_{\text{rel}} = b_{\text{out}}[1:] - b_{\text{out}}[0]$$
- At inference time, compute the $|T|-1$ relative scores $r_1, \dots, r_{|T|-1}$: if $\max_m r_m > 0$, predict $1 + \arg\max_m r_m$; else predict class $0$ (handling exact ties consistently with `np.argmax`).
- Saves a full output row/column and MACs. **Exact over $\mathbb{R}$, not in IEEE-754:** $r_k$ computed from pre-subtracted weights rounds differently from $y_k - y_0$, so when two classes are within rounding error the predicted class can differ (a float32 test on networks with two near-tied classes disagreed on ~5% of inputs). Guarantee: predictions agree wherever the original top-2 margin exceeds $2\varepsilon$, with $\varepsilon$ a bound on the per-logit float error. State the tie rule explicitly and report the fraction of eval inputs inside the $2\varepsilon$ band.

### Pass 7: Optional AOT Native Kernel Emission (1st Projection of Forward Pass)
For edge/microsecond latency, emit a standalone C99 kernel with weights compiled directly as static `const float` arrays (compile with `-O3 -march=native` without `-ffast-math` to preserve IEEE-754 parity), wrapped via `ctypes` or direct C integration.

---

## 2. Non-Redundancy, Lossy-Compression Gate & What Is Actually Proved

Before ever applying lossy transforms (`float16`, `int8`, magnitude pruning, distillation):
1. **Single-unit ablation (local non-redundancy):** Zero each surviving neuron one at a time on eval data. If every neuron causes prediction flips when ablated, no *single* unit is removable *on that data*. This is not a minimality proof: jointly redundant units, linearly dependent units, and smaller functionally equivalent networks are not excluded (minimal equivalent networks are intractable to certify in general). Report "locally non-redundant on eval set", never "irreducible" or "provably minimal".
2. **Minimum logit-margin check:** Compute $\Delta_{\min} = \min_n \left( y_{(1)}(x_n) - y_{(2)}(x_n) \right)$ on eval data. If $\Delta_{\min}$ is tiny (e.g., `< 1e-3`), `float16`/`int8` rounding noise will flip predictions — reject lossy quantization unless accuracy targets explicitly permit flips and are re-verified.

3. **Evidence class per claim** (classes per `formal-verify` §0):

| Claim | Evidence | Class |
|---|---|---|
| Each pass preserves $f$ on $[L, U]$ over $\mathbb{R}$ | By construction (algebraic identity per pass); a bug in the pass implementation voids it | Argument, unchecked unless mechanized |
| Residual matches original within $\varepsilon$ on $[L, U]$ in floats | Complete NN verifier (α,β-CROWN, Marabou) on the query $\max_x \lvert f(x) - f'(x) \rvert \le \varepsilon$ | E1/E2 for that model pair |
| Prediction parity on eval + out-of-sample inputs | Sampled comparison; 0 flips in $n$ ⇒ flip rate $\le 3/n$ (95%) under the sampling distribution | E4 |
| No single unit is removable | Ablation on eval data | E4 |
| Quantized model keeps predictions | Margin check on eval data only | E4 |

---

## 3. Experimental: Direct Weight Editing of Larger Open-Weights Models

**Status of the evidence.** *Sparks of Weight-Space Programming: LLMs can natively read & write neural network weights* (Takehi, Teoh, Zhang, Khattab, MIT CSAIL, 2 Nov 2026) is a **blog post, not a peer-reviewed paper**. Its authors state that weight-space programming "is not a method" and describe "sparks of a new model capability". Its headline language-model result (a small Qwen model's MATH-500 score rising after editing 0.016% of weights) came from removing a looping failure, used forward passes and a Python kernel rather than raw weights alone, did not transfer to a second small model, and the authors conclude that editing "could remove an obstacle that hid an ability, but it could not add an ability the model lacked". Independent replications narrow the claim to compiling hand-designed programs into small networks and reading mostly input-layer structure. Treat everything below as an experimental repair protocol validated empirically (E4), never as a specialization with a correctness guarantee.

When patching a larger pretrained model (e.g., small LLM or RL policy) without gradient descent:
1. **Never eyeball raw tensor dumps blind:** Always work inside a Python/NumPy/PyTorch sandbox to inspect tensor shapes, norms, SVD/PCA structure, and per-layer activation statistics.
2. **Localize before editing:** Run comparative forward passes (failing vs. passing prompts, target domain vs. non-target domain) to pinpoint the exact attention heads, MLP neurons, or steering directions responsible for the target behavior (e.g., runaway thinking loops, refusal directions, unused language subnetworks).
3. **Minimal surgical intervention:** Edit the smallest parameter slice possible (e.g., $`<0.1\%`$ of parameters via low-rank projection, head scaling/ablation, or targeted neuron patching) and version-control the exact patch script.
4. **Dual verification gate:** Measure both target benchmark improvement and non-regression on held-out capability suites so surgical weight edits do not silently degrade unrelated tasks. Sequential edits are known to compound into gradual then abrupt degradation — re-run the full non-regression suite after every edit, not only the last.
5. **Scope the promise:** "removed localized failure mode X, measured on suites A/B" — not "added capability", "specialized the model", or "equivalent on the target domain".
