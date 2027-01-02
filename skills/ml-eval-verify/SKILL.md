---
name: ml-eval-verify
description: Use when building or auditing ML/quant models, trading backtests, or LLM generation pipelines — enforcing point-in-time temporal causality (look-ahead leakage checks), multiple-testing overfitting tests (DSR/Holm-Bonferroni), CUSUM live drift kill switches, and grounded-fact set inclusion.
---

# Causal Statistical & AI-Pipeline Verification

## Overview

Deterministic unit tests pass even when an AI trading model leaks future prices, overfits 200 backtest trials, decays silently in a new market regime, or when an AI website generator hallucinates a client's phone number or price. Bound probabilistic systems with **hard causal, statistical, and grounding gates**.

These gates are of three different kinds — keep them apart when reporting (classes per `formal-verify`'s evidence ladder): **exact checks on declared metadata** (causality, splits, Holm arithmetic), **statistical tests resting on assumptions** (DSR, CUSUM — E5), and **heuristic extraction + exact set inclusion** (grounding). None is a proof that a model is not overfit, not leaking, or not hallucinating.

## Four Gates

1. **Point-in-Time Temporal Causality (Look-Ahead Leakage):**
   - Every feature/label record must carry an explicit `available_at` timestamp (when the data actually became observable, including reporting/settlement lag) and `decision_at`, timezone-aware, compared in integer nanoseconds.
   - Check mechanically: $`\forall i:\ \text{available\_at}_i + \text{lag} \le \text{decision\_at}_i`$. This is exact **on the declared timestamps** — it cannot detect a wrong `available_at` or a leak inside the feature code (full-dataset scalers, joins on restated data).
   - **LLM in the loop:** a model whose training data postdates the backtest window carries parametric look-ahead that no timestamp check or "ignore the future" prompt removes, and a pre/post-cutoff score comparison does not isolate it. Require post-cutoff-only evaluation or a matched clean control.
   - For time-series validation, enforce **Purged Walk-Forward CV** with an embargo gap $\Delta_{\text{embargo}} > 0$ so no overlapping target horizon bleeds across train/test splits.
2. **Multiple-Testing & Backtest Overfitting Tests:**
   - Never promote a strategy or prompt/model variant from a raw single-run score after trying $N$ candidates.
   - Compute the **Deflated Sharpe Ratio (DSR)** (Bailey & López de Prado) — a statistical estimate valid only for an honest $N$ of *effectively independent* trials, a **per-observation** Sharpe, a measured cross-trial Sharpe variance, and roughly iid returns (autocorrelation inflates it); pair it with PBO/CSCV. Use **Holm–Bonferroni** for family-wise error across eval suites (exact procedure; valid only over the p-values you list). Fail closed unless adjusted significance clears the pre-registered threshold.
3. **Online Sequential Drift & Auto-Circuit-Breaker (CUSUM):**
   - Monitor live residuals/PnL/eval scores with a two-sided **CUSUM** ($S_t^+ = \max(0, S_{t-1}^+ + z_t - k)$, $S_t^- = \max(0, S_{t-1}^- - z_t - k)$), persisting state between runs.
   - When $\max(S_t^+, S_t^-) > h$, trigger automated de-risking, canary rollback, or kill switch. Know the blind spots: tuned for mean shifts of $2k\sigma$, **slow-to-blind for sustained shifts $\le k\sigma$** (a steady small bias never accumulates) and blind to variance changes unless a scale chart runs too; $h$ sets a false-alarm rate (in-control ARL), calibrated under Gaussian $z_t$ with known $\mu_0, \sigma_0$. Where those assumptions fail, prefer anytime-valid monitors (e-processes / confidence sequences, e-detectors) with explicit false-alarm bounds.
4. **Grounded-Fact Set Inclusion (for LLM-Generated Outputs):**
   - **Blind the search.** In Stage 1, find the primary sampling frame (dataset, registry or survey) without guessed values or answers. Probe tails and counterexamples, then run `python3 -m crstack_gates ml query-audit <log.json>` (E2 on logged patterns only).
   - `ground-facts` checks only whether extracted facts appear in the cited record. Retrieval can still be biased. Report the exact query log, who the frame excludes and the likely direction of selection bias.
   - Never trust LLM copy for factual invariants (phone numbers, addresses, emails, prices, legal IDs, order limits).
   - **Data quality & expected-loss sizing:** beyond timeliness (`available_at <= decision_at`), check input tables for **accuracy, relevance, and completeness** (null/missing rates, schema drift, orphan joins via `ontology check-join`) and size cleaning/gating rigor against expected error cost ($`\mathbb{E}[\text{Loss}] = N \cdot p_{\text{err}} \cdot p_{\text{adverse}\mid\text{err}} \cdot C_{\text{incident}}`$, E5 budget estimate).
   - Extract entities from generated HTML/JSON and enforce fail-closed inclusion: $\text{ExtractedFacts}(\text{output}) \subseteq \text{VerifiedInputRecord}$. The inclusion is exact; the **extraction is heuristic**, so the guarantee is only as wide as the extractor's coverage — report it, and fail when the record declares a fact class the extractor cannot check. To prevent subject-swap errors (e.g., placing Product A's price on Product B) and enforce typed/unit values, bind relational `(subject, entity, attr, value)` triples against `ontology.json` (`python3 -m crstack_gates ontology bind --facts`, E2 on declared triples). To catch silent row-multiplying fanout, key-type mismatches, or orphan keys in feature/SQL joins before aggregation, run `python3 -m crstack_gates ontology check-join` (E4 empirical sample check — enforce DB `UNIQUE`/`FK` constraints for E2).

## Workflow

1. **Pre-Register & Pin Lineage:** Fix eval datasets, thresholds, trial counts $N$ (log **every** trial), and verified input schemas *before* tuning (pin via `compose-verify` provenance).
2. **Run the Gates:** Point-in-time causality, purged splits, DSR / Holm significance, calibrated CUSUM thresholds, and grounded-fact inclusion. Exit `2` (invalid input, naive timestamps, impossible moments) is no verdict.
3. **Fail Closed on Violations:** Reject any dataset row with look-ahead leakage, any strategy failing multiple-testing adjustment, and any LLM artifact emitting unverified client facts.
4. **Report with assumptions:** e.g. "DSR 0.97 assuming $N=50$ independent trials, per-day Sharpe, `--sr-var` measured (E5)".

See [causality-and-statistical-gates.md](references/causality-and-statistical-gates.md) for exact DSR / CUSUM formulas and assumptions, purged CV rules, extractor coverage, and executable gate commands.

## Red Flags — Stop

- Computing rolling z-scores, scalers, or imputations across the full dataset before splitting train/test (silent look-ahead leakage).
- Reporting only the winning backtest/prompt out of 50 runs without recording $N=50$ in the multiple-testing penalty, or feeding DSR an annualized Sharpe.
- Backtesting with an LLM whose training cutoff falls after the test window and calling the result leak-free.
- Publishing AI-generated client pages without a deterministic check verifying every phone/email/price/address against the client's source record.
