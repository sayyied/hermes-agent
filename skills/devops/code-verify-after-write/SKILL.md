---
name: code-verify-after-write
description: "Mandatory post-coding verification workflow. After writing any code module, immediately run imports + functional tests + edge cases + placeholder scan before reporting done."
version: 1.0.0
author: Sayeeda
tags: [testing, code-quality, verification, guardrails]
---

# Verify After Writing Code

**Trigger:** Immediately after writing or modifying any code file. No exceptions.

## Mandatory Steps (in order)

### 1. Import Test
```python
import sys
sys.path.insert(0, "<project_root>")
from module.name import ClassName, function_name
```
Confirm no ImportError, no circular dependency, no missing names.

### 2. Functional Test with Real Data
Generate synthetic data that exercises the main code path:
```python
# For indicators: generate 200+ bars of price data
# For strategies: feed real-length OHLCV arrays
# For engines: run full end-to-end with seed for reproducibility
random.seed(42)  # Always seed for reproducibility
result = function_under_test(test_data)
assert result is not None
assert len(result) == expected_length
```

### 3. Edge Case Tests
- Empty/minimal input (e.g., 10 bars when 200+ needed)
- NaN/Inf handling
- Boundary values (zero, negative, very large)
- Type mismatches (string where float expected)

### 4. Placeholder/TODO Scan
```python
import os
for root, dirs, files in os.walk(project_root):
    for f in files:
        if f.endswith('.py') and f != '__init__.py':
            with open(os.path.join(root, f)) as fh:
                for i, line in enumerate(fh, 1):
                    low = line.lower()
                    if 'todo' in low and 'todo(' not in low and 'todict' not in low:
                        raise AssertionError(f"{f}:{i}: TODO found")
                    if 'placeholder' in low and '#' in line:
                        raise AssertionError(f"{f}:{i}: PLACEHOLDER found")
```

### 5. Output Length Verification
For functions returning lists/arrays, verify output length matches input:
```python
assert len(output) == len(input), f"Length mismatch: {len(output)} vs {len(input)}"
```
Common bug: off-by-one in indicator functions (see ADX bug: `period*2` → `period*2-1`).

## Step 6: Full Project Audit (after 5+ modules)

After completing a phase or building 5+ modules, run a comprehensive sweep of the ENTIRE project:

```python
import sys, os, math, random
sys.path.insert(0, project_root)
random.seed(42)

errors = []

# 1. Check ALL files for TODOs/placeholders
for root, dirs, files in os.walk(project_root):
    for f in files:
        if f.endswith('.py') and f != '__init__.py':
            with open(os.path.join(root, f)) as fh:
                for i, line in enumerate(fh, 1):
                    low = line.lower()
                    if 'todo' in low and 'todo(' not in low and 'todict' not in low:
                        errors.append(f"{f}:{i}: TODO found")
                    if 'placeholder' in low and '#' in line:
                        errors.append(f"{f}:{i}: PLACEHOLDER found")

# 2. Verify ALL expected files exist
expected = ["main.py", "train.py", "config/settings.py", ...]
missing = [f for f in expected if not os.path.exists(os.path.join(project_root, f))]

# 3. Import EVERY module
import config.settings
import data.feature_engine
# ... all modules ...

# 4. Run functional tests on EVERY module
# (not just the one you just wrote — retest everything)

# 5. Verify cross-module integration
# (e.g., feature engine output matches DQN input dimensions)

assert len(errors) == 0, f"Found {len(errors)} issues"
assert len(missing) == 0, f"Missing files: {missing}"
print("🎉 CLEAN — all tests pass")
```

**Why this matters:** Individual module tests catch bugs in isolation. Full-project audits catch integration issues, dimension mismatches, and leftover placeholders from earlier phases. Travis expects this after every phase completion.

## Bugs This Process Catches

| Bug Pattern | How Verification Catches It |
|-------------|---------------------------|
| Off-by-one in array length | Output length assertion |
| Placeholder left in code | TODO/placeholder scan |
| Dropout stochasticity in tests | Eval mode + torch.no_grad() |
| Double-slicing in nested calls | End-to-end test with known data |
| Wrong test assertions | Functional test with seed |
| Missing error handling | Edge case test (empty input) |
| Kelly edge below threshold | Test with known-favorable parameters |
| Trailing stop not triggering | Test with price below trail threshold |
| Funding MA not computing | Test with funding_history populated |

## Workflow

1. Write code
2. Run Steps 1-5 above
3. Fix any issues found
4. Rerun verification
5. Only THEN report done

**Never report "done" without passing all 5 steps.**

## Key Lesson

The user expects code to be verified immediately after writing. Reporting completion
without testing wastes their time and erodes trust. The 30 seconds of verification
save 10 minutes of debugging and a frustrated user.
