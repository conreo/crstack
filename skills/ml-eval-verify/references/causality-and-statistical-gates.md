# Causality, Multiple-Testing, Drift & Grounding Playbook

Evidence classes (E1–E5) are defined once in `formal-verify`'s `references/tool-selection-and-sync.md`.

| Gate | Statement decided | Class | What it cannot tell you |
|---|---|---|---|
| Causality / purged splits | Timestamp inequalities on declared fields | Exact on the metadata | Whether `available_at` is true; leaks inside feature code; an LLM's parametric look-ahead |
| DSR | A deflated Sharpe probability clears a threshold | E5 statistical test | That the strategy is not overfit — depends on honest $N$, iid-style returns |
| Holm–Bonferroni | Step-down rejections on supplied p-values | Exact procedure; FWER control is a theorem under any dependence | p-values you did not list; invalid p-values |
| CUSUM | Statistic crossed $h$ | Exact recursion; ARL/detection power are estimates (E5) | Small shifts ($\le k\sigma$: slow or never), variance changes (unless charted), non-Gaussian tails |
| Grounded facts | Extracted entities ⊆ verified record; relational `(subject, entity, attr, value)` triples ⊆ verified triples | E5 extraction + exact inclusion (E2 on typed ontology triples) | Facts the extractor does not recognise; free-text extraction for relational triples |
| Join fanout / containment | Null keys, key-type mismatches, left-in-right containment, row-multiplication ratio on sample rows | E4 empirical sample test | Unsampled production rows (enforce DB `UNIQUE`/`FK` constraints for E2) |

## 1. Point-in-Time Temporal Causality

Look-ahead leakage destroys backtests silently. Enforce two deterministic checks on every training and evaluation table:
1. **Row-level causality:** Every feature $x_i$ joined to a decision at $t_i$ must record `available_at` (including publication/settlement lag, never bar open time when using bar close!):
   ```math
   \text{available\_at}_i + \text{lag} \le \text{decision\_at}_i
   ```
   Compare in **integer nanoseconds** (float64 seconds silently merges values 100 ns apart), reject naive timestamps and mixed units, and fail on an empty table. Emit the offending row(s) and delta.
2. **Purged Walk-Forward Splits with Embargo:**
   - Every training label interval must end before the test window minus embargo: $t_{\text{end}}^{\text{train}} + \Delta_{\text{embargo}} \le t_{\text{start}}^{\text{test}}$ with $\Delta_{\text{embargo}} > 0$. (This walk-forward rule is sound but incomplete: a valid purged *k-fold* with a later training block is rejected.)
   - Fit all normalizers, encoders, and feature selectors strictly inside each training fold.

**What the check does not see.** It trusts the self-reported fields: prove pipeline causality structurally (point-in-time joins, as-of tables) rather than by labelling. And when an **LLM** generates signals or features, its weights may already encode the test period: models recall pre-cutoff values, prompt instructions and entity masking do not stop it, and comparing pre- vs post-cutoff performance does not separate leakage from skill. Accept only (a) evaluation strictly after the model's training cutoff, or (b) a matched clean control (a chronologically-trained model or one provably without the data).

## 2. Multiple-Testing Correction (Deflated Sharpe & Holm–Bonferroni)

### Deflated Sharpe Ratio (Bailey & López de Prado, 2014)
Given observed **non-annualized** Sharpe ratio $\widehat{\text{SR}}$ over $T$ observations with sample skewness $\hat{\gamma}_3$, raw kurtosis $\hat{\gamma}_4$ (normal $= 3$; must satisfy $\hat{\gamma}_4 \ge 1 + \hat{\gamma}_3^2$), and $N$ independent trials with cross-trial Sharpe variance $\sigma^2_{\text{SR}} > 0$:
1. Expected maximum noise Sharpe across $N$ trials ($N > 1$):
   $$\text{SR}_0 = \sqrt{\sigma^2_{\text{SR}}} \left[(1 - \gamma)\,\Phi^{-1}\!\left(1 - \frac{1}{N}\right) + \gamma\,\Phi^{-1}\!\left(1 - \frac{1}{N e}\right)\right]$$
   where $\gamma \approx 0.5772156649$ is the Euler–Mascheroni constant. (For $N = 1$, $\text{SR}_0 = 0$.)
2. Probabilistic Sharpe test statistic against $\text{SR}_0$:
   $$\text{DSR} = \Phi\!\left(\frac{(\widehat{\text{SR}} - \text{SR}_0)\sqrt{T - 1}}{\sqrt{1 - \hat{\gamma}_3\,\widehat{\text{SR}} + \frac{\hat{\gamma}_4 - 1}{4}\,\widehat{\text{SR}}^2}}\right)$$
   Require $\text{DSR} \ge 0.95$ (or stricter) before promoting a strategy out of research.

**Assumptions that make or break it (state them in the report):**
- **$N$ is every trial actually run**, reduced to *effectively independent* trials when variants are correlated. Under-declaring disarms the test: with 100 pure-noise strategies, declaring $N=1$ passes the best one ~99.6% of the time.
- **Per-observation Sharpe.** An annualized Sharpe with daily $T$ inflates DSR to ≈1; convert, or pass `--sharpe-frequency annualized --periods-per-year 252`.
- **Measure $\sigma^2_{\text{SR}}$** across your trials (`--sr-var`). The fallback $1/(T-1)$ is the iid null variance and is **not conservative**: with AR(1) returns at $\varphi = 0.4$ the false-pass rate of pure noise rises from ~0.1% to ~28%.
- The expected-max approximation is anti-conservative for very small $N$ (≈ −8% at $N=2$).
- DSR says nothing about look-ahead. Pair it with **PBO** via combinatorially symmetric cross-validation (probability the in-sample best ranks below median out-of-sample) and, for dependent strategy families, White's Reality Check / Hansen's SPA.

### Holm–Bonferroni Step-Down (General ML / LLM Evals)
When evaluating $m$ hypotheses/variants with p-values sorted $p_{(1)} \le \dots \le p_{(m)}$ at family-wise error rate $\alpha$:
- Reject $H_{(k)}$ iff $\forall j \le k:\ p_{(j)} \le \frac{\alpha}{m - j + 1}$. Controls FWER under arbitrary dependence; include **every** comparison made, not just the reported ones. For LLM evals compute the p-values from paired, cluster-robust standard errors (questions sharing a passage are not independent). For many dependent tests where FDR suffices, use Benjamini–Yekutieli or e-BH.

## 3. Online Sequential Drift Detection (Two-Sided CUSUM)

Monitor standardized residuals $z_t = (y_t - \mu_0) / \sigma_0$ (e.g., live slippage, fill error, rolling alpha residual, or LLM eval failure rate):
- Allowance (slack) $k = \delta / 2$ for a target shift of $\delta\sigma$ (typically $k = 0.5$ for a $1\sigma$ shift).
- Decision threshold $h$: for Gaussian $z_t$ and $k=0.5$, in-control $\text{ARL}_0 \approx 168 / 286 / 470$ observations at $h = 4.0 / 4.5 / 5.0$ — i.e. $h=4.5$ false-alarms about once per 286 in-control points. Pick $h$ from the false-alarm rate you can afford.
- Recursion (state must persist across runs — restarting from $S_0 = 0$ each batch erases accumulated evidence):
  $$S_0^+ = S_0^- = 0,\quad S_t^+ = \max(0, S_{t-1}^+ + z_t - k),\quad S_t^- = \max(0, S_{t-1}^- - z_t - k)$$
- **Trigger:** If $\max(S_t^+, S_t^-) > h$, emit change-point alert and activate the automated circuit breaker / rollback / model-freeze gate.

**Blind spots.** The statistic drifts upward only for shifts $> k\sigma$. At or below $k\sigma$ detection relies on noise alone: simulated mean delay at $k=0.5, h=4.5$ is ≈ 9 observations for $+1\sigma$ but ≈ 33 for $+0.5\sigma$ and ≈ 98 for $+0.25\sigma$ (against a false-alarm ARL of 286), and a low-noise constant offset $\le k\sigma$ is **never** flagged (100,000 points at exactly $+0.5\sigma$ leave $S^+ = 0$) — add a whole-sample mean test or lower $k$. Variance blow-ups with zero mean shift are invisible without a scale chart. $\mu_0, \sigma_0$ must come from a frozen in-control reference, not the monitored window.

**Anytime-valid alternative.** When residuals are non-Gaussian, dependent, or the baseline is uncertain, use an e-process / confidence sequence (valid at every stopping time) or an e-detector (CUSUM- and Shiryaev–Roberts-style, with a *nonasymptotic* lower bound on ARL and no parametric assumption) (Ramdas, Grünwald, Vovk & Shafer, arXiv:2210.01948; Shin, Ramdas & Rinaldo, *E-detectors*, arXiv:2203.03532).

## 4. Grounded-Fact Set Inclusion (LLM Website / Document Generation)

LLMs may style prose creatively, but **must never invent factual business invariants**:
1. Maintain a typed `VerifiedClientRecord` (allowed phones, emails, URLs/domains, prices, legal IDs, addresses, hours).
2. Run deterministic extraction on the rendered artifact over **every** carrier: visible text, all URL-bearing attributes (`href`, `src`, `action`, `formaction`, `srcset`, meta refresh, CSS `url()`), text attributes (`alt`, `title`, `content`), JSON-LD, `noscript` — entity-decoded and Unicode-normalised (zero-width and look-alike characters stripped).
3. Normalize both sides (digits for phones, lowercase emails, canonical currency amounts incl. multipliers — `$15` ≠ `$15K` ≠ `A$15`) and assert:
   $$\text{ExtractedFacts}(\text{artifact}) \subseteq \text{VerifiedClientRecord}$$
4. Fail closed on any ungrounded fact, **and** when the record declares a fact class the extractor does not cover.

**Scope of the guarantee.** Inclusion is exact; extraction is pattern-based and incomplete (names, quantities, dates, facts phrased in prose, strings built in inline JavaScript). A pass means "no *recognised* ungrounded fact", so publish the extractor's coverage list with the verdict. The provable design is the inverse: the LLM emits layout and copy with **typed slots**, and facts are substituted from the record at render time — then grounding holds by construction and the scan is only a backstop.

## 5. Optional Executable Gate

If `crstack-gates` is installed locally, run its zero-dependency gates. Exit `0` PASS · `1` FAIL · `2` ERROR (invalid input — no verdict):
```bash
python3 -m crstack_gates ml causality <events.json> [--unit ns] [--min-lag 0.5] [--assume-utc]
python3 -m crstack_gates ml purged-splits <folds.json>            # embargo must be > 0 (--allow-zero-embargo to override)
python3 -m crstack_gates ml dsr --sharpe 0.08 --trials 50 --obs 500 --skew -0.2 --kurtosis 4.0 --sr-var 0.004
python3 -m crstack_gates ml dsr --sharpe 1.3 --sharpe-frequency annualized --periods-per-year 252 --trials 50 --obs 500
python3 -m crstack_gates ml holm <pvalues.json> --alpha 0.05 [--require variant_b]
python3 -m crstack_gates ml cusum <series.json> --mean 0.0 --std 1.0 --k 0.5 --h 4.5 --state <cusum-state.json> --variance
python3 -m crstack_gates ml ground-facts <page.html> --record <client.json>
python3 -m crstack_gates ontology bind <ontology.json> --facts <triples.json>
python3 -m crstack_gates ontology check-join <join-sample.json>
```
Read `caveats`, `sr_variance_source`, `blind_to_sustained_shift_at_or_below_sigma`, `in_control_arl_estimate`, `trigger_reasons`, `extractor_coverage`, and `unsupported_record_classes` in the output; `ml cusum` also runs a whole-sample bias test (`--bias-z`, default 5).
