# Polymarket Bot Handoff — Phase 3A+

## Approval
Travis approves Phase 3A and the remaining planned phases under PAPER-only constraints.

Hard boundaries:
- PAPER mode only.
- No live trading.
- $0 real exposure.
- No risk/Kelly/profitability tuning until evidence supports it.
- `tdqn_kelly_directional_taker` stays diagnostic-only unless explicitly re-approved.
- No deletion of forensic data or irreversible operational changes without explicit approval.

## Status
Completed / effectively done:
- Phase 0: Foundation, monitor/accounting discipline, unsafe expansion frozen.
- Phase 1: Attribution + strategy triage. Added/verified `candidate_decisions`, writer path, strategy status labels, monitor funnel/buckets, and diagnostic script expansion.
- Phase 2: Candidate-flow/source triage. Verified PAPER posture and identified source starvation.
- Phase 2B: Read-only Gamma ordering comparison. `volume24hr` produced better candidate flow than lifetime `volume`.
- Phase 2C: Controlled PAPER candidate-feed patch to prioritize `volume24hr`, preserving existing risk gates and diagnostic-only posture.

Current transition:
- If candidates now reach DQN and the dominant rejection is `selected_close_action_without_open_position`, the next bottleneck is DQN action validity, not source discovery or risk tuning.

## Next: Phase 3A
Goal: Audit/fix DQN action distribution and valid-action masking.

Required:
1. Load `trading-bot-performance-audit`.
2. Verify active service path, PAPER mode, live disabled, $0 exposure, diagnostic-only strategy.
3. Query real DB/telemetry, especially `candidate_decisions`.
4. Measure HOLD/CLOSE/BUY_YES/BUY_NO distribution and invalid CLOSE-without-position counts.
5. Trace valid-action construction before inference.
6. If CLOSE is selectable without an open position, implement masking/guard.
7. Run tests and verify PAPER telemetry after any in-scope restart.

## Remaining Phases
- Phase 3B: Economic execution viability — spread, depth, fees/slippage, executable quote quality, order failures.
- Phase 3C: Model/strategy decision quality — forward returns, Q-value/confidence correlation, whether TDQN has edge.
- Phase 3D: Stable PAPER observation window — collect clean evidence without tuning.
- Phase 4: Risk/Kelly/profitability tuning only after statistically meaningful evidence.
- Phase 5: Live-trading consideration only with explicit Travis approval, safety review, exposure cap, rollback plan, and monitoring.

## Quality Rules
- Claims require code refs, query output, or live telemetry.
- Cross-reference config vs code vs DB outcomes.
- Do not infer profitability from candidate flow.
- Do not tune before measuring.
- Stop for explicit approval before live trading, credential/env/provider changes, destructive actions, or irreversible ops.
