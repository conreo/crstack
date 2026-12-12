# Causality, Multiple-Testing, Drift & Grounding Playbook

## 1. Strict Point-in-Time Temporal Causality

Look-ahead leakage destroys backtests silently. Enforce two deterministic checks on every training and evaluation table:
1. **Row-level causality:** Every feature $x_i$ joined to a decision at $t_i$ must record `available_at` (including publication/settlement lag, never bar open time when using bar close!):
   $$\text{available\_at}_i \le \text{decision\_at}_i$$
   Fail closed and emit the exact offending row(s) and delta $(\text{available\_at}_i - \text{decision\_at}_i)$.
2. **Purged Walk-Forward Splits with Embargo:**
   - Every training label interval $[t_{\text{start}}, t_{\text{end}}]$ must end strictly before the test window minus embargo: $t_{\text{end}}^{\text{train}} + \Delta_{\text{embargo}} \le t_{\text{start}}^{\text{test}}$.
   - Fit all normalizers, encoders, and feature selectors strictly inside each training fold.

## 2. Multiple-Testing Correction (Deflated Sharpe & Holm–Bonferroni)

### Deflated Sharpe Ratio (Bailey & López de Prado, 2014)
Given observed non-annualized Sharpe ratio $\widehat{\text{SR}}$ over $T$ observations with sample skewness $\hat{\gamma}_3$, sample kurtosis $\hat{\gamma}_4$ (normal $= 3$), and $N$ independent trials with cross-trial Sharpe variance $\sigma^2_{\text{SR}}$:
1. Expected maximum noise Sharpe across $N$ trials ($N > 1$):
   $$\text{SR}_0 = \sqrt{\sigma^2_{\text{SR}}} \left[(1 - \gamma)\,\Phi^{-1}\!\left(1 - \frac{1}{N}\right) + \gamma\,\Phi^{-1}\!\left(1 - \frac{1}{N e}\right)\right]$$
   where $\gamma \approx 0.5772156649$ is the Euler–Mascheroni constant. (For $N = 1$, $\text{SR}_0 = 0$.)
2. Probabilistic Sharpe test statistic against $\text{SR}_0$:
   $$\text{DSR} = \Phi\!\left(\frac{(\widehat{\text{SR}} - \text{SR}_0)\sqrt{T - 1}}{\sqrt{1 - \hat{\gamma}_3\,\widehat{\text{SR}} + \frac{\hat{\gamma}_4 - 1}{4}\,\widehat{\text{SR}}^2}}\right)$$
   Require $\text{DSR} \ge 0.95$ (or stricter) before promoting a strategy out of research.

### Holm–Bonferroni Step-Down (General ML / LLM Evals)
When evaluating $m$ hypotheses/variants with p-values sorted $p_{(1)} \le \dots \le p_{(m)}$ at family-wise error rate $\alpha$:
- Reject $H_{(k)}$ iff $\forall j \le k:\ p_{(j)} \le \frac{\alpha}{m - j + 1}$.

## 3. Online Sequential Drift Detection (Two-Sided CUSUM)

Monitor standardized residuals $z_t = (y_t - \mu_0) / \sigma_0$ (e.g., live slippage, fill error, rolling alpha residual, or LLM eval failure rate):
- Allowance (slack) $k = \delta / 2$ (typically $k = 0.5$ for a $1\sigma$ shift).
- Decision threshold $h$ (typically $h \in [4.0, 5.0]$ gives in-control $\text{ARL}_0 \approx 168\text{–}465$ steps for Gaussian $z_t$).
- Recursion:
  $$S_0^+ = S_0^- = 0,\quad S_t^+ = \max(0, S_{t-1}^+ + z_t - k),\quad S_t^- = \max(0, S_{t-1}^- - z_t - k)$$
- **Trigger:** If $\max(S_t^+, S_t^-) > h$, emit change-point alert and activate the automated circuit breaker / rollback / model-freeze gate.

## 4. Grounded-Fact Set Inclusion (LLM Website / Document Generation)

LLMs may style prose creatively, but **must never invent factual business invariants**:
1. Maintain a typed `VerifiedClientRecord` (allowed phones, emails, URLs, prices, postal/legal IDs, hours).
2. Run deterministic regex/DOM entity extraction on the rendered HTML/JSON artifact.
3. Normalize both sides (E.164/digits for phones, lowercase emails, canonical currency amounts) and assert:
   $$\text{ExtractedFacts}(\text{artifact}) \subseteq \text{VerifiedClientRecord}$$
4. Fail closed on any ungrounded fact before deployment (zero silent hallucinations).

## 5. Optional Executable Gate

If `crstack-gates` is installed locally, run its zero-dependency mathematical gates:
```bash
python3 -m crstack_gates ml causality <events.json>
python3 -m crstack_gates ml purged-splits <folds.json>
python3 -m crstack_gates ml dsr --sharpe 0.15 --trials 50 --obs 500 --skew -0.2 --kurtosis 4.0
python3 -m crstack_gates ml cusum <series.json> --mean 0.0 --std 1.0 --k 0.5 --h 4.5
python3 -m crstack_gates ml ground-facts <page.html> --record <client.json>
```
