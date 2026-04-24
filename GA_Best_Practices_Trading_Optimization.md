# GA Best Practices for Trading Parameter Optimization
## Research Report with Recommendations for GEPA Design
## Date: 2026-04-16

---

## Executive Summary

This report analyzes the current GEPA (Genetic Evolution of Policy Agents) design against
state-of-the-art genetic algorithm practices for financial trading parameter optimization.
The current design (pop=8, gen=3, 26 genes, composite fitness) is significantly undersized
and uses suboptimal operators for the problem complexity. Key recommendations include
increasing population to 50-100, adopting adaptive mutation, considering multi-objective
optimization, and implementing robust noise handling via resampling.

---

## 1. Population and Generation Sizing

### Current GEPA Design
- Population: 8 individuals
- Generations: 3
- Total evaluations: 24
- 26 genes across 5 groups

### Problem Analysis
With 26 continuous parameters, the search space is enormous. Even with bounded parameters,
the effective dimensionality creates a landscape where 24 evaluations is essentially random
search. Standard guidelines suggest population sizes of 10x the number of dimensions for
simple problems, and 40-50x for complex, noisy fitness landscapes.

### Research Findings

**Rule of Thumb from Literature:**
- Standard GA: pop_size = 4 * n to 10 * n (n = number of dimensions)
  [Goldberg, 1989; Harik et al., 1999]
- For noisy optimization: pop_size >= 20 * n recommended
  [Jin & Branke, 2005, IEEE Trans. Evolutionary Computation]
- CMA-ES default: pop_size = 4 + 3*ln(n), with mu = pop_size/2
  [Hansen & Ostermeier, 2001]

**For 26-parameter optimization:**
- Minimum recommended: 100 evaluations (pop=25, gen=4)
- Recommended: 500-1000 evaluations (pop=50-100, gen=10-20)
- For noisy financial data: 2000+ evaluations preferred

**arXiv References:**
- arXiv:2304.03473 - "CMA-ES with Learning Rate Adaptation" demonstrates that
  default population sizes struggle with noisy/multimodal problems; larger
  populations or adaptive sizing is essential.
- arXiv:2601.09594 - "Improving CMA-ES Convergence Speed, Efficiency, and
  Reliability in Noisy Robot Optimization Problems" shows significant improvements
  with increased population sizes and resampling in noisy environments.

### Recommendation
**Increase to pop=50, gen=15-20 (750-1000 total evaluations).**
For 26 parameters with noisy financial fitness, this is the minimum for meaningful
convergence. Budget permitting, pop=100, gen=20 is preferred.

---

## 2. Selection, Mutation, and Crossover Operators

### Current GEPA Design
- Selection: Tournament selection (top 2 survive)
- Mutation: Uniform random within bounds
- Crossover: None specified

### Problem Analysis
Uniform random mutation is the weakest mutation strategy - it provides no gradient
information, no adaptation to landscape topology, and equal perturbation regardless
of gene sensitivity. Tournament selection with top-2 elitism is reasonable but
can cause premature convergence with small populations.

### Research Findings

**Selection:**
- Tournament size 3-7 is standard; larger tournaments increase selection pressure
  [Blickle & Thiele, 1996]
- Rank-based selection is more robust than fitness-proportional for noisy landscapes
  [Jin & Branke, 2005]
- For financial fitness: binary tournament with size 3-5 recommended

**Mutation:**
- Adaptive mutation rates (1/sqrt(n) per gene) outperform fixed rates
  [Back, 1998; Schwefel, 1995]
- Gaussian mutation with adaptive sigma strongly preferred over uniform for
  continuous optimization [Hansen & Ostermeier, 2001]
- Cauchy mutation provides occasional large jumps, useful for multimodal landscapes
  [Yao & Liu, 1999]
- Self-adaptive mutation (evolving step sizes) is state-of-the-art for ES
  [Beyer & Schwefel, 2002]

**Crossover:**
- Simulated Binary Crossover (SBX) is standard for real-coded GA
  [Deb & Agrawal, 1995]
- Differential Evolution (DE) crossover is excellent for continuous optimization
  [Storn & Price, 1997]
- For 26 parameters, crossover can mix good parameter combinations from different
  parents, which uniform mutation alone cannot achieve

**arXiv References:**
- arXiv:1911.00490 - "Variations of Genetic Algorithms" compares GGA, SSGA, SGGA,
  and (mu+mu)-GA, showing steady-state variants outperform generational for
  small-to-medium problems.
- arXiv:2504.05418 - "Evolving Financial Trading Strategies with Vectorial Genetic
  Programming" demonstrates that standard GP operators underperform specialized
  variants for financial applications.

### Recommendation
1. **Mutation:** Replace uniform random with Gaussian mutation, sigma = 0.1 * (upper_bound - lower_bound) per gene, with 1/n mutation rate per gene.
2. **Crossover:** Add Simulated Binary Crossover (SBX) with eta=2, probability=0.9.
3. **Selection:** Keep tournament selection but use tournament_size=3, with (mu+lambda) selection (elitist).
4. **Adaptive:** Consider self-adaptive step sizes (evolve sigma per individual).

---

## 3. Fitness Function Design

### Current GEPA Design
- Composite weighted fitness:
  0.35*sharpe + 0.25*win_rate + 0.20*dd_score + 0.10*trade_score + 0.10*funding_efficiency
- Hard constraints: parameter bounds, fitness thresholds, change magnitude limits

### Problem Analysis
Weighted sum optimization has known limitations:
1. Weights are arbitrary and problem-dependent
2. Cannot find solutions in concave regions of Pareto front
3. Single solution per run (no trade-off exploration)
4. Sensitive to weight choices

However, it is simple and interpretable, which has practical value.

### Research Findings

**Multi-Objective vs Weighted Sum:**
- NSGA-II is the gold standard for multi-objective evolutionary optimization
  [Deb et al., 2002]
- MOEA/D (Multi-Objective EA based on Decomposition) is efficient for many objectives
  [Zhang & Li, 2007]
- For 2-3 objectives, Pareto methods clearly dominate weighted sum
- For 5+ objectives, decomposition methods are preferred

**Financial Fitness Design:**
- Sharpe ratio alone is insufficient - it penalizes upside volatility
- Calmar ratio (return/max_drawdown) better captures risk-adjusted returns
- Omega ratio handles non-normal return distributions
- Composite metrics should normalize components to [0,1] range before weighting

**arXiv References:**
- arXiv:2404.08414 - "Evolutionary Preference Sampling for Pareto Set Learning"
  shows how to efficiently sample from Pareto fronts.
- arXiv:2402.18749 - "Weighted strategies to guide a multi-objective evolutionary
  algorithm" demonstrates that weighted approaches can be enhanced with MOEA.

### Recommendation
**Two approaches (choose based on use case):**

**Option A - Improved Weighted Sum (simpler):**
- Normalize all components to z-scores across population before weighting
- Add penalty terms for constraint violations
- Consider: fitness = sharpe * (1 - max(0, max_drawdown - threshold))
- Add regularization term to prevent extreme parameter values

**Option B - Multi-Objective Pareto (more powerful):**
- Use NSGA-II with 3 objectives: (1) Sharpe ratio, (2) max drawdown, (3) win rate
- Select final solution based on knee-point of Pareto front
- This reveals tradeoffs and prevents arbitrary weight selection

---

## 4. Noise Handling

### Current GEPA Design
- No explicit noise handling
- Single evaluation per individual
- Trading performance is inherently stochastic

### Problem Analysis
Financial fitness evaluations are extremely noisy:
- Different time periods produce different results
- Market regime changes alter optimal parameters
- Single backtest is unreliable estimate of true fitness
- Noise variance can be larger than fitness differences between individuals

### Research Findings

**Resampling:**
- Evaluate each individual on k independent backtest periods
- Use mean fitness, but track variance for robustness
- Adaptive resampling: more samples for promising individuals
  [Fitzpatrick & Grefenstette, 1988; Jin & Branke, 2005]

**Noise-Aware Selection:**
- Use confidence intervals, not point estimates, for comparisons
- UCB1-style allocation: more evaluations for uncertain-but-promising individuals
  [Auer et al., 2002]
- Comparison-based fitness (ordinal) is more robust than absolute fitness

**Statistical Methods:**
- Kalman filter for tracking fitness of individuals across generations
  [Hansen et al., 2009]
- Re-evaluation of best individuals at end of run
- Use multiple time windows, not just one backtest period

**arXiv References:**
- arXiv:2304.03473 - "CMA-ES with Learning Rate Adaptation" shows that adaptive
  learning rates help CMA-ES cope with noise without explicit resampling.
- arXiv:2601.09594 - "Improving CMA-ES Convergence Speed, Efficiency, and
  Reliability in Noisy Robot Optimization Problems" demonstrates that resampling
  + noise-aware adaptation significantly improves reliability.

**Key paper: Jin & Branke (2005), "Evolutionary Optimization in Uncertain
Environments - A Survey", IEEE Trans. Evolutionary Computation 9(3):303-317.**
Categorizes noise handling into: (1) resampling, (2) fitness modification,
(3) modification of selection/reproduction, (4) memory-based approaches.

### Recommendation
1. **Resampling:** Evaluate each individual on 3-5 different time windows (e.g., rolling 3-month periods). Use mean fitness for ranking.
2. **Re-evaluation:** Re-evaluate top-5 individuals on held-out test periods before final selection.
3. **Variance tracking:** Maintain fitness variance per individual; penalize high-variance solutions.
4. **Multi-period fitness:** Split backtest into train/validation/test periods within each evaluation.

---

## 5. Overfitting Prevention

### Current GEPA Design
- No explicit overfitting prevention
- Optimization on single historical period
- No out-of-sample testing during evolution

### Problem Analysis
Overfitting is the #1 killer of trading strategy optimization:
- With 26 parameters and limited data, curve-fitting is almost guaranteed
- In-sample performance vastly overestimates out-of-sample performance
- Survivorship bias in parameter selection
- Multiple testing without correction

### Research Findings

**Walk-Forward Analysis:**
- Gold standard for trading system validation
- Optimize on N periods, test on next M periods, roll forward
- Requires sufficient data for multiple walk-forward windows
  [Pardo, 2008, "The Evaluation and Optimization of Trading Strategies"]

**Cross-Validation for Time Series:**
- Expanding window: train on [0,t], test on [t, t+k]
- Blocked CV: respect temporal ordering (no future leakage)
- Purged CV: gap between train/test to prevent information leakage
  [de Prado, 2018, "Advances in Financial Machine Learning"]

**Regularization:**
- Parameter count penalty: fitness -= lambda * (effective_params / n_params)
- Complexity penalty: penalize solutions with extreme parameter values
- Stability penalty: prefer parameter regions where fitness is stable

**Genetic Diversity as Regularization:**
- Maintain diverse population to avoid convergence on overfitted region
- Niching/crowding prevents premature convergence
  [Mahfoud, 1995; Goldberg & Richardson, 1987]

**arXiv References:**
- arXiv:1504.08168 - "Model Selection and Overfitting in Genetic Programming"
  provides extensive empirical study on overfitting in GP, finding that
  population diversity and parsimony pressure are effective mitigations.
- arXiv:2603.11056 - "GeNeX: Genetic Network eXperts framework for addressing
  Validation Overfitting" shows that genetic evolution of model ensembles
  reduces validation overfitting through structural diversity.

### Recommendation
1. **Walk-Forward:** Use walk-forward validation: optimize on 70% of data, validate on next 15%, test on final 15%. Roll forward 3-5 times.
2. **Holdout Test Set:** Reserve final 20% of data completely unseen during GA optimization.
3. **Parsimony Pressure:** Add penalty: fitness *= (1 - 0.01 * num_active_genes / 26).
4. **Cross-Generation Validation:** Every 5 generations, evaluate best individuals on held-out validation set. Stop if validation fitness diverges from training fitness.
5. **Parameter Stability:** Prefer solutions where small parameter perturbations yield similar fitness (local flatness = robustness).

---

## 6. Diversity Maintenance

### Current GEPA Design
- No explicit diversity mechanism
- Small population (8) prone to rapid convergence
- Tournament selection with elitism accelerates convergence

### Problem Analysis
With only 8 individuals and uniform mutation, the population will converge
within 2-3 generations. This means the GA effectively explores only a tiny
region of the 26-dimensional space and likely misses the global optimum.

### Research Findings

**Elitism:**
- Keep top 1-2 individuals unchanged between generations
- Standard practice, prevents loss of best solutions
  [De Jong, 1975]
- With pop=50, elitism of 2-5 is appropriate

**Niching/Crowding:**
- Fitness sharing: reduce fitness of similar individuals
  [Goldberg & Richardson, 1987]
- Crowding: replace similar individuals rather than worst
  [De Jong, 1975]
- Clearing: divide population into niches, keep best per niche
  [Pétrowski, 1996]
- Useful for multimodal financial landscapes with multiple regime-optimal solutions

**Island Model:**
- Multiple subpopulations with periodic migration
  [Whitley et al., 1999]
- Different islands can explore different market regimes
- Migration rate 5-10% every 5-10 generations

**Diversity Metrics:**
- Genotypic: average Hamming/Euclidean distance between individuals
- Phenotypic: variance in fitness values
- Trigger restart when diversity drops below threshold

**arXiv References:**
- arXiv:2407.00939 - "Modified CMA-ES Algorithm for Multi-Modal Optimization:
  Incorporating Niching Strategies and Dynamic Adaptation Mechanism" demonstrates
  niching can find multiple optima simultaneously.
- arXiv:2009.13347 - "A Review of Evolutionary Multi-modal Multi-objective
  Optimization" surveys diversity preservation techniques for multimodal problems.

### Recommendation
1. **Elitism:** Keep top 3 individuals unchanged per generation.
2. **Fitness Sharing:** Implement sharing with sigma_share = 0.1 * search_space_diameter. Reduce fitness of individuals within sigma_share of each other.
3. **Diversity Restart:** If population fitness variance drops below threshold, inject 20% random individuals.
4. **Island Model (optional):** Use 3 islands of size 20, migrate top 2 every 5 generations. Islands use different mutation strategies.
5. **Archive:** Maintain archive of best solutions across all generations; final selection from archive.

---

## 7. State of the Art for GA in Trading System Optimization

### Current Landscape

**Genetic Programming (GP) for Trading Rules:**
- Most academic work uses GP to evolve trading rules, not to optimize parameters
- Vectorial GP shows promise: arXiv:2504.05418
- Standard GP tends to overfit; strongly-typed variants perform better

**Evolutionary Strategies (ES) for Parameter Tuning:**
- CMA-ES is the gold standard for continuous parameter optimization
- Outperforms GA on most continuous benchmarks
- Handles noisy evaluations through internal adaptation
  [Hansen & Ostermeier, 2001; Hansen, 2016]

**Differential Evolution (DE):**
- Excellent for continuous optimization
- Simple, few hyperparameters
- JADE (adaptive DE) is particularly robust
  [Zhang & Sanderson, 2009]

**Hybrid Approaches:**
- Memetic algorithms: GA + local search
- Surrogate-assisted EA: use ML model to approximate fitness
  [Jin, 2005]
- Bayesian Optimization for expensive evaluations
  [Snoek et al., 2012]

**Key Papers in Financial EA:**
- Potvin et al. (2004): GA for trading rules on Canadian stocks
- Lohpetch et al. (2011): Out-of-sample performance of evolved trading rules
- Lipinski (2004): High-frequency trading with evolutionary strategies

### Recommended Architecture for GEPA v2

```
Population: 50-100 individuals
Generations: 20-30
Selection: Binary tournament (size 3) + elitism (top 3)
Crossover: SBX (eta_c=2, p_c=0.9)
Mutation: Gaussian (sigma=0.1*range, p_m=1/n per gene)
Fitness: Resampled (3-5 time windows) + walk-forward validation
Diversity: Fitness sharing + restart mechanism
Termination: Convergence detection OR max generations
Archive: Keep top-50 ever found (elitist archive)
```

### arXiv References Summary

| Paper ID | Title | Relevance |
|----------|-------|-----------|
| 2504.05418 | Evolving Financial Trading Strategies with Vectorial GP | Financial GP, operator design |
| 2304.03473 | CMA-ES with Learning Rate Adaptation | Noisy optimization, population sizing |
| 2601.09594 | Improving CMA-ES in Noisy Robot Problems | Resampling, noise handling |
| 1504.08168 | Model Selection and Overfitting in GP | Overfitting in evolutionary systems |
| 2603.11056 | GeNeX: Genetic Network eXperts | Validation overfitting mitigation |
| 2407.00939 | Modified CMA-ES with Niching | Niching strategies |
| 2404.08414 | Evolutionary Preference Sampling for Pareto | Multi-objective optimization |
| 1911.00490 | Variations of Genetic Algorithms | GA variant comparison |
| 2402.18749 | Weighted strategies for MOEA | Multi-objective weighting |

---

## Priority-Ordered Improvement List

### P0 (Critical - Implement Immediately)
1. **Increase population to 50+, generations to 15+** - Current 8x3=24 evaluations is meaningless
2. **Add resampling** - Evaluate each individual on 3+ time windows
3. **Walk-forward validation** - Use train/val/test split within optimization

### P1 (High Impact)
4. **Replace uniform mutation with Gaussian** - Adaptive step sizes
5. **Add SBX crossover** - Enable recombination of good parameter groups
6. **Implement elitist archive** - Track best-ever solutions across generations

### P2 (Quality Improvements)
7. **Fitness sharing** - Maintain diversity in small parameter spaces
8. **Consider multi-objective** - NSGA-II with 2-3 core objectives
9. **Parsimony/regularization** - Penalize overly complex solutions

### P3 (Advanced)
10. **Self-adaptive mutation** - Evolve step sizes with individuals
11. **Island model** - Multiple subpopulations for regime exploration
12. **Surrogate models** - ML approximation for expensive evaluations

---

## Conclusion

The current GEPA design with 8 individuals and 3 generations is far below the
threshold for meaningful optimization of 26 parameters in a noisy financial
environment. The most impactful changes are: (1) dramatically increasing
population and generation counts, (2) adding noise handling through resampling,
and (3) implementing walk-forward validation to prevent overfitting. These
changes alone would transform the system from near-random search to a viable
optimization framework. The operator improvements (Gaussian mutation, SBX
crossover) and diversity mechanisms (sharing, elitism) provide additional gains
but are secondary to the fundamental budget and noise issues.
