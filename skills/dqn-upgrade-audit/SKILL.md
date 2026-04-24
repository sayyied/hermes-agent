---
name: dqn-upgrade-audit
description: Audit and upgrade DQN/TDQN trading bot implementations against best practices from Rainbow DQN literature. Covers architecture, replay, exploration, reward, features, and training loop.
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [reinforcement-learning, dqn, trading, audit, upgrade]
    category: devops
related_skills: [trading-bot-replication]
---

# DQN Upgrade Audit

Audit and upgrade DQN/TDQN trading bot implementations against Rainbow DQN best practices.
Based on 7 foundational papers and real implementation experience across Polymarket and
Hyperliquid trading bots.

## When to Use

- User asks about DQN/TDQN best practices for trading
- User wants to improve an existing DQN agent
- User is building a new trading bot and wants the right architecture
- After completing a DQN implementation (audit step)

## Audit Checklist (score each 0-10)

Audit 6 areas in order of impact:

| Area | Key Question | Top Paper |
|------|-------------|-----------|
| 1. Replay Buffer | Is it prioritized or uniform? | Schaul 2015 (arXiv:1511.05952) |
| 2. Network Architecture | Does it have dueling head? | Wang 2016 (arXiv:1511.06581) |
| 3. Multi-step Returns | Does it use N-step (n=3)? | Sutton & Barto Ch. 7 |
| 4. Double DQN | Does policy select, target evaluate? | van Hasselt 2015 (arXiv:1509.06461) |
| 5. Reward Consistency | Does train.py match tdqn_agent.py? | Common bug |
| 6. Training Loop | LR scheduling? Validation split? | — |

## Rainbow Components: Impact Ranking for Trading

```
PER          ████████████████████  Very High — rare large moves carry critical signal
Dueling      ████████████████      High — calm markets mean actions are similar
N-step       ████████████████      High — 1-step trading rewards are noisy
Double DQN   ████████████████      High — prevents Q-value overestimation
Distributional ██████████          Medium — high complexity, uncertain payoff
NoisyNet     ██████                Low — small action space, ε-greedy is fine
```

## Implementation Patterns

### 1. Prioritized Experience Replay

**Drop-in replacement** for uniform ReplayBuffer. Same `push()` interface, `sample()`
returns 2 extra values (indices, is_weights).

```python
# Key interface change in sample():
# OLD: states, actions, rewards, next_states, dones = buffer.sample(batch_size)
# NEW: states, actions, rewards, next_states, dones, indices, is_weights = buffer.sample(batch_size)

# Key change in train_step():
# Loss must use IS weights:
per_sample_loss = F.smooth_l1_loss(current_q, target_q, reduction='none')
loss = (is_weights * per_sample_loss).mean()
# After backward, update priorities:
self.replay_buffer.update_priorities(indices, td_errors.cpu().numpy())
```

**SumTree implementation:** O(log n) proportional sampling. Binary heap where each leaf
stores a priority and internal nodes store child sums. Sampling traverses tree guided
by uniform random in [0, total_sum].

**Parameters:** alpha=0.6 (priority exponent), beta anneals 0.4→1.0 over training.
epsilon=1e-6 prevents zero priorities.

### 2. Dueling DQN

Replace single output layer with two streams:

```python
# In __init__:
self.value_stream = nn.Sequential(
    nn.Linear(prev_dim, stream_hidden), nn.ReLU(), nn.Linear(stream_hidden, 1)
)
self.advantage_stream = nn.Sequential(
    nn.Linear(prev_dim, stream_hidden), nn.ReLU(), nn.Linear(stream_hidden, action_dim)
)

# In forward():
value = self.value_stream(features)        # (batch, 1)
advantage = self.advantage_stream(features)  # (batch, action_dim)
q_values = value + advantage - advantage.mean(dim=1, keepdim=True)
```

**Backward compatibility:** Add `use_dueling: bool = True` param. Old checkpoints
without this key default to True via `checkpoint.get('use_dueling', True)`.

### 3. N-step Returns (n=3)

Buffer N transitions, compute accumulated return, push to replay buffer:

```python
# In store_experience():
self.n_step_buffer.append((state, action, reward, next_state, done))
if len(self.n_step_buffer) < self.n_step and not done:
    return  # Accumulate

# Compute N-step return:
n_step_return = sum(γ^i * r_i for i, (s,a,r,ns,d) in enumerate(self.n_step_buffer))
# Push first state, first action, N-step return, last next_state, last done

# On episode end: flush remaining partial buffers (n-1, n-2, ... 1 step)
```

## Critical Bug: Reward Inconsistency

**Common failure mode:** `train.py` has a different reward function than
`tdqn_agent.py`. The agent trains on one signal and deploys on another.

**How to detect:** Read both files, compare the reward calculation logic line by line.
Common differences:
- Terminal reward is binary (±10) in train.py but position-aware (pnl * size * 10) in agent
- Intermediate reward uses raw price change in train.py but unrealized_pnl_change in agent
- Sharpe component missing from train.py

**How to fix:** Make train.py call the same reward logic as the agent, or extract
reward calculation into a shared function.

## Feature Engineering: Hyperliquid vs Polymarket

The Hyperliquid 20-dim state vector is significantly better designed than Polymarket's 15-dim:

| Feature | HL has | PM has | Why it matters |
|---------|--------|--------|----------------|
| Orderbook imbalance | ✅ | ❌ | Strong short-term predictor |
| ATR / volatility regime | ✅ | ❌ | Position sizing, regime detection |
| ADX trend strength | ✅ | ❌ | Filters choppy markets |
| Funding rate + MA | ✅ | N/A | Perps-specific cost signal |
| Margin ratio | ✅ | N/A | Leverage risk awareness |

## PITFALLS (Verified 2026-04-16)

- **PER sample() returns 7 values, not 5.** If you forget to unpack indices + is_weights,
  you get a confusing ValueError. Always update `train_step()` when switching to PER.
- **N-step delays experience insertion.** With n=3, the first 2 transitions of each episode
  don't enter the buffer until the 3rd step. For very short episodes (<n steps), the flush
  logic handles partial returns.
- **Dueling head changes state_dict keys.** Old checkpoints won't load without
  `use_dueling` handling. Use `checkpoint.get('use_dueling', True)` in load().
- **Beta annealing must track steps, not episodes.** The PER's beta should anneal over
  training steps (each `sample()` call), not episode completions.
- **Don't mix torch.Tensor and np.ndarray in PER.** The Polymarket bot stores states as
  np.ndarray, Hyperliquid as torch.Tensor. The PER implementation must handle the
  correct type — use np.stack vs torch.stack accordingly.
- **Save/load verification requires `model.eval()`.** Dropout is stochastic in train mode.
  Comparing outputs of saved vs loaded model without eval() will produce different results.
  Always call `model.eval()` before asserting output equality.
- **Property vs method for `is_ready`.** When porting from old ReplayBuffer to PER, check
  whether `is_ready` is a property or method. Polymarket used `is_ready(batch_size)` method,
  Hyperliquid used `is_ready` property (hardcoded ≥64). If your batch_size varies, use
  `is_ready_for(batch_size)` method instead of a property. This causes silent training
  failures — `train_step()` returns None without error when buffer has enough samples
  but less than the hardcoded threshold.
- **`strategy/__init__.py` re-exports.** When changing the replay buffer import in
  tdqn_agent.py, also update `strategy/__init__.py` to re-export the new class with a
  backward-compat alias: `ReplayBuffer = PrioritizedReplayBuffer`. Otherwise
  `from strategy import ReplayBuffer` breaks.
- **arXiv keyword search unreliable.** The `search_arxiv.py` helper script does full-text
  matching across all fields — returns irrelevant results for specific topics. Use `--id`
  flag for known papers, or `--author` for specific researchers. Keyword search only works
  well for very unique terms.
- **Hardcoded drift in probability models.** Don't assume bullish drift (e.g. 0.0002/day).
  Compute from actual price history mean, or use 0.0 when no history. Hardcoded drift
  systematically biases edge calculation in bear markets, triggering bad trades.
- **np.random in MarketSimulator is NOT a production issue.** During hardcoded/mock data
  scans, exclude `train.py` and simulator files. MarketSimulator is a training fallback —
  `np.random` calls there are intentional for synthetic trajectory generation.
- **Systemd service may be system-level, not user-level.** Check both `systemctl status`
  and `systemctl --user status`. The Polymarket bot runs as `/etc/systemd/system/` service
  (system-level), not `~/.config/systemd/user/` (user-level).
- **After DQN upgrades, restart the service.** The Polymarket bot is a systemd service —
  code changes only take effect after `sudo systemctl restart polymarket-bot.service`.
  Verify with `systemctl status` that it restarted with new code, then check DB writes
  to confirm it's running properly.
- **Hyperliquid has no service yet.** DB is persistent with backups but no systemd service.
  Wait for the bot to run smooth before creating one.

## Verified Implementation Locations

- Polymarket: `polymarket-bot/models/tdqn_network.py`, `polymarket-bot/strategy/tdqn_agent.py`
- Hyperliquid: `hyperliquid-bot/models/tdqn_network.py`, `hyperliquid-bot/strategy/tdqn_agent.py`
- PER: `*/strategy/prioritized_replay_buffer.py` (sum-tree, alpha=0.6, beta 0.4→1.0)
- Audit doc: `polymarket-bot/docs/dqn-tdqn-best-practices-audit.md`
- Wiki: `~/wiki/concepts/dqn-best-practices-trading.md`

## Verification Protocol

After implementing PER + Dueling + N-step, run these checks in order. Don't report "done"
until all pass.

### Phase 1: Syntax
```python
import py_compile
py_compile.compile("strategy/tdqn_agent.py", doraise=True)
py_compile.compile("models/tdqn_network.py", doraise=True)
py_compile.compile("strategy/prioritized_replay_buffer.py", doraise=True)
```

### Phase 2: Unit tests (each component isolated)
```python
# PER: push → sample (7-tuple) → update_priorities
buf = PrioritizedReplayBuffer(capacity=1000)
for i in range(70):
    buf.push(state, action, reward, next_state, done)
assert buf.is_ready_for(batch_size)
s, a, r, ns, d, indices, is_weights = buf.sample(64)
assert s.shape == (64, state_dim) and is_weights.shape == (64,)
buf.update_priorities(indices, td_errors)

# Dueling: forward pass + Q = V + A - mean(A)
net = DQNNetwork(state_dim, action_dim, use_dueling=True, dropout=0.0)
net.eval()
q = net(x)
assert q.shape == (batch, action_dim)

# Save/load roundtrip (MUST use eval() mode)
net.eval()
q_before = net(x)
net.save(path)
loaded = DQNNetwork.load(path)
loaded.eval()
q_after = loaded(x)
assert torch.allclose(q_before, q_after, atol=1e-6)

# Old checkpoint compat (no use_dueling key)
torch.save({'state_dict': net.state_dict(), 'state_dim': ..., 'action_dim': ..., 'dropout_rate': ...}, path)
old = DQNNetwork.load(path)
assert old.use_dueling == True  # Defaults to True
```

### Phase 3: Integration (full agent lifecycle)
```python
agent = TDQNAgent(config)

# Verify components are correct type
assert isinstance(agent.replay_buffer, PrioritizedReplayBuffer)
assert agent.policy_net.use_dueling == True
assert agent.n_step == 3

# Store experiences → train step → inference
for i in range(50):
    agent.store_experience(state, action, reward, next_state, done)
losses = [agent.train_step() for _ in range(10)]
assert any(l is not None for l in losses)  # At least some training happened
action = agent.select_action(state, training=False)
assert 0 <= action < action_dim
```

### Phase 4: No dangling references
```bash
# No imports of old ReplayBuffer
grep -rn "from strategy.replay_buffer import ReplayBuffer" . | grep -v prioritized
# Should return nothing

# sample() calls unpack 7 values, not 5
grep -n "replay_buffer.sample" strategy/tdqn_agent.py
# Verify the line unpacks: states, actions, rewards, next_states, dones, indices, is_weights

# strategy/__init__.py re-exports new class
grep "PrioritizedReplayBuffer" strategy/__init__.py
```

### Phase 5: Hardcoded data scan
Scan production files (NOT train.py/simulator/evolution) for problematic values:
```python
import re
from pathlib import Path

patterns = {
    'hardcoded_api_key': re.compile(r'(?:api_key|token|secret|bearer|password)\s*=\s*[\'"][a-zA-Z0-9_\-]{10,}[\'"]', re.I),
    'hardcoded_wallet': re.compile(r'(?:wallet|address)\s*=\s*[\'"]0x[a-fA-F0-9]{20,}[\'"]'),
    'localhost_url': re.compile(r'https?://(?:localhost|127\.0\.0\.1)'),
    'mock_return': re.compile(r'''return\s+[\'"](?:mock|fake|dummy|test|placeholder)''', re.I),
    'hardcoded_drift': re.compile(r'(?:drift|bias)\s*=\s*0\.0+1'),
}

# Scan only production paths: main.py, config/, data/, execution/, strategy/, risk/
# EXCLUDE: train.py, simulator, evolution/, test files
# np.random in MarketSimulator is intentional — not a bug
```

Also check:
- `config.yaml` has `execution.mode = paper` (not accidentally live)
- API tokens are empty in config.yaml (loaded from env)
- Bankroll defaults (e.g. 10000.0) are function params overridden by config, not used directly

### Phase 6: Full integration test
```python
# Create agent with actual config
agent = TDQNAgent(config)

# Verify components
assert isinstance(agent.replay_buffer, PrioritizedReplayBuffer)
assert agent.policy_net.use_dueling == True
assert agent.n_step == 3

# Simulate 50+ experiences → train → inference
for i in range(50):
    agent.store_experience(state, action, reward, next_state, done)
losses = [agent.train_step() for _ in range(10)]
assert any(l is not None for l in losses)  # Training actually happened
action = agent.select_action(state, training=False)
assert 0 <= action < action_dim
```
