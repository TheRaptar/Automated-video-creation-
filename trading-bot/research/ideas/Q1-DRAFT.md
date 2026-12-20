# Q1 — Volatility-targeted allocation (draft; NOT registered or tested)

Owner approved preparation on 2026-12-20. Freeze all choices, including the data and cost/tax protocol, before registration and any market-data strategy trial. This card is not itself evidence or permission to trade.

## Exact proposed rule

- Universe: NSE NIFTYBEES (equity), GOLDBEES (gold), LIQUIDBEES (reserve candidate). No BSE substitution, leverage, derivatives, shorting or stock selection. BSE is a future separate data-coverage study. Validate ticker history, listing dates and liquid-fund distributions/adjustments before using them.
- Capital: hypothetical INR 1,000,000. At each calendar month's last NSE session close, compute 60 complete daily close-to-close total-return-proxy observations for equity and gold. Annualise sample covariance by 252. Inverse realised standard deviation produces weights within the two risky assets. Calculate risky-sleeve volatility from those weights and the sample covariance.
- Risk exposure = min(1, 0.10 / estimated risky-sleeve volatility); residual goes to reserve (which is treated as zero-risk only for sizing; realised risk is measured). No action if data is incomplete, zero volatility or the fund history is invalid. Target all asset weights at the next session's opening quote, only when at least one asset or cash weight differs by >=0.5 percentage points from target at decision close. Never use future price data to choose weights.
- Simulated fills have 5 bps adverse slippage each side, sell-before-buy cash accounting, no borrowing. Fractional adjusted-price units are a proxy, NOT actual contract-note holdings. Before a real-data trial use instrument-specific charges, a raw close/volume liquidity audit, and a product-specific tax model (or explicitly label only sensitivities). Existing equity charges and equity-gain/all-short tax sensitivity are provisional; never represent them as current tax treatment of gold/liquid ETFs.
- Benchmark: Nifty broad-market total-return benchmark where verified, plus a buy-and-hold NIFTYBEES implementation using the same fill/cost/data conventions. Document any estimated total-return proxy; do not promote an assumed benchmark to verified status.
- Evidence: India from earliest common reliable history, not automatically 2007 if the reserve or distributions are incomplete; exploratory because India history was already used. Same exact rule independently on a predeclared foreign-market instrument set and dates, selected for availability before looking at performance. No extra variants or tuning on either result.
- Falsification criterion (exploratory, not Charter gate): lower maximum drawdown AND net annualised Sharpe ratio at least that of equity-only buy-and-hold, using the same documented zero-risk-return convention for both. Also report after-cost CAGR/excess return, annualised volatility, turnover, cost-stress and tax sensitivities. Any comparison requiring missing inputs is unevaluated, not passed.
- Trials: one India exploration and one independent replication after registration, plus separately logged robustness checks. No promotion to forward or real orders without review. Existing eight Charter gates remain binding, including the own-universe benchmark and risk caps; applicability to multi-asset ETFs requires explicit owner review rather than silently redefining them.

## Why investigate

Volatility clustering can make realised portfolio risk more predictable than returns. This rule is a risk-allocation hypothesis, not a return-forecast or guaranteed edge. The reserve is not guaranteed risk-free; cap exposure and measure realised volatility. High correlations, reserve distributions, expenses, missing history and asset-specific taxation can defeat the hypothesis.

## Open before registration

Confirm the exact ETF/benchmark data protocol (and whether LIQUIDBEES distributions are faithfully captured), final fee/tax sensitivities, and predeclare independent market instruments and date ranges. Add Q1 with a unique `id` to the registry only after those choices are frozen. Use snapshot hashes and the experiment ledger. Do not run a market-data trial until the day after registration.
