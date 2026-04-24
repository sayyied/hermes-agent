---
name: polymarket-dqn-retrain
description: Retraining the Polymarket DQN trading bot model from accumulated market experiences. Includes backup, training, model deployment, and bot restart workflow.
category: devops
created: 2026-04-19
last_used: 2026-04-19
---

# Polymarket DQN Retrain

## When to Use
- After accumulating 5,000+ new market experiences
- When sentinel flags `dqn.retrain_trigger` (reward declining >15%)
- Scheduled nightly via cron (4 AM PT)

## Prerequisites
- Polymarket bot installed at `/home/tcf/polymarket-bot/`
- Python venv at `/home/tcf/polymarket-bot/.venv/` with `requirements.txt` installed
- Experiences database at `data/experiences.db`

## Steps

### 1. Run the retrain script
```bash
cd /home/tcf/polymarket-bot && bash scripts/retrain.sh
```

This script:
1. Backs up `data/experiences.db` to `data/backups/` with timestamp
2. Runs `scripts/train_dqn.py` — loads all real experiences, runs 500 simulation episodes
3. Copies trained model to `models/checkpoint_extended.pt` (active model path)

### 2. Restart the bot to load new model
```bash
sudo systemctl restart polymarket-bot.service
```

### 3. Verify bot is running
```bash
sudo systemctl status polymarket-bot.service
```

## Expected Training Output
- Loss should drop from ~13-14 to ~6-7 during real-data training
- Real experiences: ~17,700+ accumulated
- Simulation phase: 500 episodes
- Final model saved as `models/checkpoint_extended.pt`

## Pitfalls
- **train_dqn.py has a 180-second timeout** — if training doesn't complete, increase timeout or train in stages
- **Trained experiences DB** is separate from live DB — must exist at `data/trained_experiences.db`
- **Epsilon is reset** to 0.3 post-training for exploration — don't be alarmed by higher exploration rate
- **Don't delete the live experiences DB** — only the backup copy is used for training

## Sentinel Behavior
- The sentinel watches `dqn.retrain_trigger` — if reward declines >15% across periods, it flags retraining as MEDIUM severity
- After retraining, reward should stabilize; monitor for 2-3 days before retraining again
