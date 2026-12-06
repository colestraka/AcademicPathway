# Academic Plan Optimization Benchmarks

## Baseline 1 — Exhaustive Recursive Backtracking

### Configuration

- Catalog size: 9 courses
- Previously completed courses: 1
- Planning start: Spring 2027
- Graduation deadline: Spring 2029
- Available semesters: 5
- Minimum semester credits: 4
- Maximum semester credits: 16
- Maximum search states: 100,000
- Optimization preferences: Default
- Advanced search pruning: Not implemented
- Search-state memoization: Not implemented
- Branch-and-bound: Not implemented

### Algorithm Comparison

| Metric | Greedy | Recursive Optimizer |
|---|---:|---:|
| Valid plan | Yes | Yes |
| Semesters | 3 | 4 |
| Courses | 7 | 7 |
| Planned credits | 28 | 28 |
| Maximum semester credits | 12 | 8 |
| Weighted score | 0.606753 | 0.601104 |
| Execution time (seconds) | 0.000388 | 0.023768 |

### Search Statistics

| Metric | Result |
|---|---:|
| States explored | 327 |
| Valid plans found | 86 |
| Search completed | Yes |
| Optimal within defined search space | Yes |
| Weighted score improvement | 0.93% |
| Relative runtime | 61.32x |

### Observations

The recursive optimizer discovered a lower-scoring academic plan by distributing coursework across an additional semester and selecting an alternative elective.

The optimized plan reduced the maximum semester workload from 12 credits to 8 credits while preserving the total number of courses and credits.

Although exhaustive recursive search produced a better solution, it required substantially more computation than the greedy algorithm.

### Benchmark Limitations

- Results represent a single execution.
- The demonstration catalog is small and fictional.
- Algorithm construction time is excluded.
- Runtime may vary across executions and hardware.
- Optimality is limited to the defined search space and scoring function.
- The search state limit does not bound all computational work.

### Future Improvements

- Constraint-based pruning
- Search-state memoization
- Branch-and-bound optimization
- Greedy incumbent initialization
- Larger synthetic catalog benchmarks
- Repeated execution measurements

## Benchmark 2: Constraint Pruning

### Implemented Improvements

- Mandatory coursework credit capacity pruning
- Semester-based course availability analysis
- Prerequisite-aware course reachability
- Elective requirement feasibility checking
- Credit requirement feasibility checking
- Early elimination of infeasible search branches

### Results

| Metric | Baseline | Constraint Pruning |
|---|---:|---:|
| States Explored | 327 | 295 |
| Valid Plans Found | 86 | 86 |
| Execution Time | 0.023768 s | 0.018610 s |
| Weighted Score | 0.601104 | 0.601104 |
| Optimal | True | True |

### Observed Improvements

- Search states reduced by 9.79%.
- Execution time reduced by 21.70%.
- All 86 valid plans were preserved.
- The optimal weighted score remained unchanged.

### Analysis

Constraint pruning reduces the search space by eliminating
branches that cannot satisfy graduation requirements.

The optimizer preserved solution quality while reducing
the number of explored search states.

Execution times represent individual benchmark runs and
may vary between executions. Larger catalogs and repeated
benchmarks are needed to evaluate scalability.

## Benchmark 3: Feasibility Memoization

### Implemented Improvements

- Dictionary-based feasibility caching
- Immutable cache keys
- Independent caches for each optimization run
- Cache hit and miss tracking
- Cache hit rate reporting

### Results

| Metric | Constraint Pruning | Memoization |
|---|---:|---:|
| States Explored | 295 | 295 |
| Valid Plans Found | 86 | 86 |
| Execution Time | 0.018610 s | 0.023396 s |
| Weighted Score | 0.601104 | 0.601104 |
| Cache Hits | N/A | 84 |
| Cache Misses | N/A | 54 |
| Cache Hit Rate | N/A | 60.87% |
| Optimal | True | True |

### Analysis

Memoization avoided 84 repeated feasibility evaluations
while preserving the search space and optimal solution.

Although execution time increased in this individual
benchmark, the cache successfully reduced redundant
computations.

Repeated benchmarks with larger catalogs are necessary
to determine the overall runtime benefit.

## Benchmark 4: Branch-and-Bound Optimization

### Implemented Improvements

- Conservative weighted score lower bounds
- Incumbent-based branch pruning
- Mandatory coursework and credit lower bounds
- Heavy workload lower bounds
- Floating-point comparison tolerance

### Results

| Metric | Original Optimizer | Final Optimizer |
|---|---:|---:|
| States Explored | 327 | 295 |
| Valid Plans Found | 86 | 86 |
| Execution Time | 0.023768 s | 0.019917 s |
| Weighted Score | 0.601104 | 0.601104 |
| Cache Hit Rate | N/A | 60.87% |
| Optimal | True | True |

### Analysis

The final optimizer explored 9.79% fewer states than
the original recursive implementation.

Memoization eliminated 84 repeated feasibility
evaluations while preserving the optimal score.

Branch-and-bound did not produce additional state
reductions in the sample catalog.

Individual execution times fluctuated throughout
development. Larger catalogs and repeated benchmarks
are necessary to establish reliable runtime improvements.

### Limitations

- Search complexity remains exponential in the worst case.
- Memoization introduces additional memory consumption.
- Lower-bound effectiveness depends on the problem instance.
- Search budgets may prevent optimality guarantees.
- Optimality applies to the modeled search space.
- Semester combination generation can become expensive
  for large course catalogs.