---
name: ml-eval-verify
description: Use when building or auditing ML/quant models, trading backtests, or LLM generation pipelines — enforcing strict point-in-time temporal causality (zero look-ahead leakage), multiple-testing overfitting bounds (DSR/Holm-Bonferroni), CUSUM live drift kill switches, and grounded-fact set inclusion.
---

# Causal Statistical & AI-Pipeline Verification

## Overview

Deterministic unit tests pass even when an AI trading model leaks future prices, overfits 200 backtest trials, decays silently in a new market regime, or when an AI website generator hallucinates a client's phone number or price. Bound probabilistic systems with **hard causal, statistical, and grounding gates**.

## Four Mathematical Invariants

1. **Strict Temporal Causality (Zero Look-Ahead Leakage):**
   - Every feature/label record must carry an explicit `available_at` timestamp (when the data actually became observable, including reporting/settlement lag) and `decision_at`.
   - Prove mechanically: $\forall i:\ \text{available\_at}_i \le \text{decision\_at}_i$.
   - For time-series validation, enforce **Purged Walk-Forward CV** with an explicit embargo gap $\Delta_{\text{embargo}} > 0$ so zero overlapping target horizons bleed across train/test splits.
2. **Multiple-Testing & Backtest Overfitting Bounds:**
   - Never promote a strategy or prompt/model variant from a raw single-run score after trying $N$ candidates.
   - Compute the **Deflated Sharpe Ratio (DSR)** (Bailey & López de Prado, adjusting for $N$ trials, sample length $T$, skewness, and kurtosis) or **Holm–Bonferroni** family-wise error correction across eval suites. Fail closed unless adjusted significance clears the pre-registered threshold.
3. **Online Sequential Drift & Auto-Circuit-Breaker (CUSUM / Page–Hinkley):**
   - Monitor live residuals/PnL/eval scores continuously with a two-sided **CUSUM** statistic ($S_t^+ = \max(0, S_{t-1}^+ + z_t - k)$, $S_t^- = \max(0, S_{t-1}^- - z_t - k)$).
   - When $\max(S_t^+, S_t^-) > h$ (calibrated for target in-control ARL / false-alarm rate $\alpha$), trigger automated de-risking, canary rollback, or kill switch — never wait for manual inspection.
4. **Grounded-Fact Set Inclusion (for LLM-Generated Outputs):**
   - Never trust LLM copy for factual invariants (phone numbers, addresses, emails, prices, legal IDs, order limits).
   - Extract canonical entities from generated HTML/JSON and enforce fail-closed set inclusion: $\text{EmittedFacts}(\text{output}) \subseteq \text{VerifiedInputRecord}$. Any ungrounded entity blocks publishing.

## Workflow

1. **Pre-Register & Pin Lineage:** Fix eval datasets, thresholds, trial counts $N$, and verified input schemas *before* tuning (pin via `compose-verify` provenance).
2. **Run Deterministic Statistical & Grounding Gates:** Check point-in-time causality, purged splits, DSR / Holm–Bonferroni significance, calibrated CUSUM thresholds, and grounded-fact set inclusion.
3. **Fail Closed on Violations:** Reject any dataset row with look-ahead leakage, any strategy failing multiple-testing adjustment, and any LLM artifact emitting unverified client facts.

See [causality-and-statistical-gates.md](references/causality-and-statistical-gates.md) for exact DSR / CUSUM formulas, purged CV rules, grounded-fact extraction, and optional executable gate commands.

## Red Flags — STOP

- Computing rolling z-scores, scalers, or imputations across the full dataset before splitting train/test (silent look-ahead leakage).
- Reporting only the winning backtest/prompt out of 50 runs without recording $N=50$ in the multiple-testing penalty.
- Publishing AI-generated client pages without a deterministic check verifying every phone/email/price/address against the client's source record.
