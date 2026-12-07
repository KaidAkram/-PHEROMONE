# PHEROMONE — Mathematical & Algorithmic Theory

**Scope:** Single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem (CVRP) solved via Ant Colony Optimization (AS, ACS, and Hybrid ACO + Local Search).  
**Last Verified:** 2026-12-02 (all MILP/DP bounds, distances, probabilities, and pheromone updates independently verified in Python against `data/fixtures/tiny-6.json` and `data/fixtures/stress-packing-trap.json`).

---

## 1. Swarm Intelligence & Emergent Optimization Concepts

Each foundational concept below is presented in two registers: an **intuitive explanation** for newcomers and a **formal mathematical/computational statement**.

### 1.1 Swarm Intelligence
- **Intuitive:** Imagine a group of simple, short-sighted workers solving a city-wide logistics puzzle without a central dispatcher. No single worker sees the whole map or holds a master plan, yet by following local rules and reacting to shared signals, the group collectively discovers clean, coordinated routes.
- **Formal:** Swarm intelligence refers to distributed problem-solving systems composed of homogeneous or heterogeneous autonomous agents $\{a_1, \dots, a_m\}$ that execute local state-transition policies without centralized control, yielding global structure (convergence toward low-cost feasible solutions $x^* \in \mathcal{X}$) through iterative indirect interaction.

### 1.2 Stigmergy
- **Intuitive:** Instead of shouting instructions to one another, ants leave chemical markers on the ground. Later ants read those markers when choosing which branch to take. The environment itself acts as the shared external whiteboard.
- **Formal:** Stigmergy is indirect agent coordination mediated by a shared state variable—here a symmetric pheromone matrix $\tau = [\tau_{ij}] \in \mathbb{R}_{>0}^{(n+1)\times(n+1)}$ indexed over graph edges $\{i,j\} \in E$. Agents read $\tau_{ij}$ during stochastic construction and modify $\tau_{ij}$ after (or during) construction, coupling consecutive search episodes via a non-stationary Markov transition kernel $P^{(t)}(\cdot \mid \tau^{(t)})$.

### 1.3 Positive Feedback (Reinforcement)
- **Intuitive:** When an ant discovers a shorter delivery tour, it returns faster and deposits a stronger concentration of scent on those roads. Future ants become more likely to follow those promising segments, amplifying good structural patterns across iterations.
- **Formal:** In Ant Colony Optimization, reinforcement allocates pheromone increments $\Delta \tau_{ij}^a$ inversely proportional to solution objective cost $L_a$: $\Delta \tau_{ij}^a = C / L_a$ for edges $\{i,j\}$ belonging to high-quality feasible solution $a$. Because $L_a < L_b \implies \Delta \tau^a > \Delta \tau^b$, edge selection probabilities shift monotonically toward edges participating in low-cost tours.

### 1.4 Evaporation (Negative Feedback / Forgetting)
- **Intuitive:** If scent never faded, an early mediocre route would trap the colony forever. Evaporation gently fades older trails every iteration so unreinforced detours disappear and better newly discovered links can take over.
- **Formal:** Evaporation applies a multiplicative contraction $(1 - \rho)\tau_{ij}$ with evaporation rate $\rho \in (0, 1]$. Mathematically, evaporation bounds trail accumulation from above (for bounded deposits $\Delta_{\max}$, $\tau_{ij} \le \Delta_{\max}/\rho$), prevents unbounded early-bias lock-in, and ensures exponential decay $(1-\rho)^k$ of unreinforced suboptimal edges over $k$ iterations.

### 1.5 Exploration vs. Exploitation
- **Intuitive:** *Exploitation* means following the strongest known pheromone trail and closest customer; *exploration* means occasionally trying less-traveled turns to verify whether a better combination exists. Pure exploitation freezes prematurely; pure exploration wanders randomly forever.
- **Formal:** Exploration-exploitation balance is governed by: (i) the pheromone/heuristic exponents $(\alpha, \beta)$ shaping the stochastic distribution $p_{ij}$, (ii) the ACS pseudo-random proportional threshold $q_0 \in [0,1]$ (deterministic greedy choice with probability $q_0$, probabilistic sampling with probability $1-q_0$), and (iii) online local pheromone decay $\xi$ in ACS, which dynamically lowers $\tau_{ij}$ on just-traversed edges so consecutive ants diversify.

### 1.6 Combinatorial Explosion
- **Intuitive:** With 6 customers, a fast computer can check every valid route combination in milliseconds. With 31 customers, the number of possible visit orders already exceeds the number of atoms in a small planet—brute force becomes physically impossible.
- **Formal:** For the symmetric TSP on $n$ customers, there are $\frac{(n-1)!}{2}$ distinct tours (Wait: with a fixed depot $0$ and $n$ customers visited in one tour, there are $n!/2$ undirected Hamiltonian cycles). In the CVRP, routes partition $V=\{1,\dots,n\}$ into $m$ nonempty ordered clusters respecting $\sum_{i \in S_r} q_i \le Q$. Even ignoring capacity constraints, the number of ways to partition $n$ labeled customers into $m$ unlabeled nonempty sets is the Stirling number of the second kind $S(n,m)$, and ordering each route gives $m! \cdot \sum_{m=1}^n \frac{1}{m!} \sum_{\text{ordered partitions}} \prod_{r=1}^m |S_r|! \ge n!$ distinct route sequences (ignoring route symmetry). Thus brute-force enumeration grows super-exponentially as $\Omega(n!)$.

### 1.7 NP-Hardness via Reduction from TSP
- **Intuitive:** Solving any CVRP cleanly in guaranteed polynomial time would automatically solve the famous Traveling Salesman Problem (TSP) in polynomial time. Because TSP is NP-hard, CVRP cannot be easier—it is at least as hard as TSP (plus the bin-packing difficulty of fitting demands into vehicle capacities!).
- **Formal (Reduction $\text{TSP} \le_P \text{CVRP}$):** Given any instance of the symmetric Traveling Salesman Problem on vertex set $V_0 = \{0, 1, \dots, n\}$ with symmetric nonnegative edge costs $c_{ij}$, construct a CVRP instance on the identical graph $(V_0, E, c)$ with unit customer demands $q_i = 1$ for all $i \in \{1,\dots,n\}$, depot demand $q_0 = 0$, vehicle capacity $Q = n$, and fleet limit $K = 1$ (or unrestricted fleet when triangle inequality holds with strictly positive depot legs, though fixing $K=1$ makes the equivalence exact for arbitrary symmetric $c_{ij}$). A feasible CVRP solution with $m=1$ route visits every customer once, respects $\sum_{i=1}^n q_i = n \le Q$, and forms a Hamiltonian cycle on $V_0$ of identical total cost. Hence an exact polynomial-time CVRP solver would decide optimal TSP in polynomial time, proving CVRP is **NP-hard** (and its decision version "does a feasible route set of cost $\le B$ exist?" is **NP-complete**). Furthermore, setting $c_{ij} = 0$ shows even deciding feasibility under fixed $K$ is NP-complete by reduction from Bin Packing.

### 1.8 Exact Algorithms vs. Heuristics vs. Metaheuristics
- **Intuitive:** An *exact algorithm* is a mathematical proof machine: slow on large maps, yet guaranteed to return the true optimum (or prove impossibility). A *heuristic* is a fast rule of thumb (like "always drive to the nearest customer") that finishes instantly but can paint itself into a corner. A *metaheuristic* (like ACO) is an adaptive search strategy that uses repeated construction, memory, and neighborhood moves to escape greedy traps while remaining fast enough for large maps.
- **Formal:**
  - **Exact algorithms** (e.g., subset-partitioning dynamic programming, Branch-and-Cut-and-Price, MILP) return a solution $x^*$ together with a dual certificate $LB = UB$ proving global optimality (or infeasibility), at worst-case exponential runtime.
  - **Constructive heuristics** (Nearest Feasible Neighbor, Clarke-Wright Savings) run in deterministic polynomial time ($O(n^2)$ or $O(n^2 \log n)$) with no global optimality guarantee.
  - **Metaheuristics** (AS, ACS, Hybrid ACO) execute problem-independent iterative search frameworks combining stochastic construction, adaptive memory ($\tau$), and local search; they provide empirical anytime quality improvements without optimality certificates or convergence guarantees.

---

## 2. Formal CVRP Mathematical Definition

### 2.1 Graph, Parameters, and Units
Let $G = (V_0, E)$ be a complete undirected graph with node set $V_0 = \{0\} \cup V$, where:
- Node $0$ is the **central depot** (normalized internally to index `0`, with reversible mapping to original TSPLIB/user IDs).
- $V = \{1, \dots, n\}$ is the set of **$n$ customers**.
- Every customer $i \in V$ has nonnegative **demand** $q_i \ge 0$ (in instance demand units), and the depot has $q_0 = 0$.
- Every vehicle in the homogeneous fleet has identical **capacity** $Q > 0$ (in the same demand units).
- Each edge $\{i,j\} \in E$ ($i \neq j$) carries a symmetric, nonnegative **travel cost** $c_{ij} = c_{ji} \ge 0$ (and $c_{ii} = 0$).

In PHEROMONE, edge costs follow standard CVRPLIB/TSPLIB definitions:
1. **`EUC_2D` (integer TSPLIB Euclidean distance):** Given coordinates $(x_i, y_i) \in \mathbb{R}^2$,
   $$c_{ij} = \left\lfloor \sqrt{(x_i - x_j)^2 + (y_i - y_j)^2} + 0.5 \right\rfloor \in \mathbb{Z}_{\ge 0}, \quad \forall i \neq j.$$
   Note: Python's built-in `round()` uses round-half-to-even (banker's rounding), which disagrees with TSPLIB on exact `.5` midpoints. PHEROMONE strictly uses `floor(hypot(dx, dy) + 0.5)`.
2. **`EXPLICIT` (`LOWER_ROW` symmetric integer matrix):** Directly read from the lower-triangular section of TSPLIB `.vrp` files (e.g., `E-n13-k4`, `ORTEC-n242-k12`) and symmetrized: $c_{ij} = c_{ji}$.

### 2.2 Routes, Objective, and Constraints
A candidate solution consists of $m \ge 0$ nonempty routes $\mathcal{S} = \{R_1, \dots, R_m\}$, where each route $r \in \{1, \dots, m\}$ is an ordered sequence
$$R_r = (v_{r,0}, v_{r,1}, \dots, v_{r,s_r}, v_{r,s_r+1}), \quad v_{r,0} = v_{r,s_r+1} = 0, \quad s_r \ge 1, \quad v_{r,t} \in V.$$
Let $S_r = \{v_{r,1}, \dots, v_{r,s_r}\} \subseteq V$ denote the customer subset served by route $r$.

**Objective:** Minimize total fleet travel distance across all consecutive arcs (including every depot departure $0 \to v_{r,1}$ and depot return $v_{r,s_r} \to 0$):
$$\min \; L(\mathcal{S}) = \sum_{r=1}^{m} \sum_{t=0}^{s_r} c_{v_{r,t},\, v_{r,t+1}}.$$

**Feasibility Constraints:**
1. **Exact customer partition (no omissions, no split deliveries):**
   $$\bigcup_{r=1}^{m} S_r = V, \qquad S_r \cap S_{r'} = \emptyset \quad \forall 1 \le r < r' \le m.$$
2. **Depot endpoints & no internal depot visits:**
   $$v_{r,0} = v_{r,s_r+1} = 0, \qquad v_{r,t} \in V \quad \forall r \in \{1,\dots,m\},\; \forall t \in \{1,\dots,s_r\}.$$
3. **Vehicle capacity:**
   $$\sum_{i \in S_r} q_i \le Q \quad \forall r \in \{1,\dots,m\}.$$
4. **Fleet size (policy-dependent):** Under `fixed_max` with limit $K \in \mathbb{Z}_{\ge 1}$, $m \le K$. Under `unrestricted`, any $m \ge 1$ is permitted (for $n=0$, $m=0$ and $L=0$).
5. **No disconnected subtours:** Every served customer lies on a closed walk anchored at depot $0$.

### 2.3 Fleet Convention & Formulation Caveats (Critical for Fair Benchmarking)
**Vehicle count $m$ is NOT a second objective** unless explicitly declared. Four distinct problem variants exist in the literature and must never be conflated:
1. **Unrestricted Fleet (`unrestricted`):** Minimize $L(\mathcal{S})$ with any $m \ge 1$. Used by CVRPLIB Set X (Uchoa et al., 2017): crucially, the `k` suffix in `X-n101-k25` denotes only a capacity lower bound (`25`), whereas the verified optimal `.sol` file (`Cost = 27591`) uses **`26` routes**! Enforcing $K=25$ would forbid the canonical optimum.
2. **Fixed Maximum Fleet (`fixed_max`):** Minimize $L(\mathcal{S})$ subject to $m \le K$. Used in packing-stress instances (`stress-packing-trap`, `stress-greedy-trap`).
3. **Minimum-Fleet Check / Exact-$k$ (`min_fleet_check`):** Require $m = k_{\min}$ or $m \le k$ matching historical Set A/B/E/F/M/P conventions.
4. **Lexicographic Objective:** Minimize $(m, L(\mathcal{S}))$ hierarchically—a strictly different optimization problem.

Similarly, instances with extra side constraints (e.g., `DISTANCE` or `SERVICE_TIME` in `CMT6` or `Golden_1`) or unrounded floating-point Euclidean costs (classic `CMT1` literature value `524.61`) are **not directly comparable** to pure integer-rounded CVRP unless evaluated under identical equations and units.

---

## 3. Exact Mathematical Programming Formulations

### 3.1 Arc-Based 3-Index MILP Formulation (Vehicle-Indexed Flow + Lifted MTZ Load & Step Order)
Let $K \ge 1$ be an upper bound on available vehicles (for unrestricted CVRP with $q_i > 0$, $K = n$ is always sufficient). Define decision variables (matching `solver.exact.solve_cvrp_milp_exact`):
- $x_{ijk} \in \{0, 1\}$ for $i, j \in V_0$, $i \neq j$, $k \in \{1, \dots, K\}$: $1$ iff vehicle $k$ traverses directed arc $(i, j)$.
- $u_i \in [q_i, Q]$ for $i \in V$: continuous cumulative load carried upon arriving at and serving customer $i$ (Desrochers–Laporte lifted MTZ load variables, valid across all vehicles because customer $i$ is visited once).
- $w_i \in [1, n]$ for $i \in V$: continuous visit step-order variable along the route (prevents zero-demand cycles even if some $q_i = 0$).

$$\begin{aligned}
\min \quad & \sum_{k=1}^{K} \sum_{i \in V_0} \sum_{\substack{j \in V_0 \\ j \neq i}} c_{ij}\, x_{ijk} \\
\text{s.t.} \quad & \sum_{k=1}^{K} \sum_{\substack{i \in V_0 \\ i \neq j}} x_{ijk} = 1 && \forall j \in V && \text{(each customer visited once)} \\
& \sum_{\substack{j \in V_0 \\ j \neq i}} x_{jik} - \sum_{\substack{j \in V_0 \\ j \neq i}} x_{ijk} = 0 && \forall i \in V_0,\; \forall k \in \{1,\dots,K\} && \text{(flow conservation)} \\
& \sum_{j \in V} x_{0jk} \le 1 && \forall k \in \{1,\dots,K\} && \text{(at most one route per vehicle)} \\
& u_i - u_j + Q \sum_{k=1}^{K} x_{ijk} + \max(0, Q - q_i - q_j)\sum_{k=1}^{K} x_{jik} \le Q - q_j && \forall i \neq j \in V && \text{(lifted MTZ capacity & subtours)} \\
& w_i - w_j + n \sum_{k=1}^{K} x_{ijk} + \max(0, n - 2)\sum_{k=1}^{K} x_{jik} \le n - 1 && \forall i \neq j \in V && \text{(step-order subtour guard)} \\
& q_i \le u_i \le Q,\quad 1 \le w_i \le n && \forall i \in V && \text{(load and step bounds)} \\
& x_{ijk} \in \{0, 1\} && \forall i \neq j \in V_0,\; \forall k \in \{1,\dots,K\}.
\end{aligned}$$

**Why both MTZ load and step-order inequalities eliminate disconnected subtours:** Suppose a cycle $C \subseteq V$ ($|C| \ge 2$) exists with $\sum_{k=1}^K x_{ijk} = 1$ along forward arcs and $0$ on reverse arcs. Summing the step-order inequality around $C$ cancels all $w_i$ terms and yields $|C|\,n \le |C|\,(n - 1)$, a contradiction even when every $q_j = 0$; whenever $q_j > 0$, summing the load inequality gives the tighter contradiction $|C|\,Q \le |C|\,Q - \sum_{j \in C} q_j$. Conversely, when no arc joins $i$ and $j$, choosing $w_i = 1, w_j = n$ or $u_i = q_i, u_j = Q$ never blocks a valid elementary route.  
*Validation:* Tested verbatim with `scipy.optimize.milp` (HiGHS) on `tiny-6.json` ($K=6$), yielding exact optimum `59.0`, and on `stress-packing-trap.json` ($K=2$), certifying infeasibility (`HiGHS Status 8`).

### 3.2 Set-Partitioning Formulation Over Feasible Routes
Let $\mathcal{R}$ denote the finite set of all capacity-feasible elementary routes $R = (0, v_1, \dots, v_s, 0)$ satisfying $\sum_{t=1}^s q_{v_t} \le Q$ (or, more compactly, the optimal TSP tour for each capacity-feasible subset $S \subseteq V$). For each $R \in \mathcal{R}$, let $c_R$ be its exact route cost and $a_{iR} \in \{0,1\}$ indicate whether route $R$ serves customer $i \in V$. With binary route-selection variables $y_R \in \{0,1\}$:
$$\begin{aligned}
\min \quad & \sum_{R \in \mathcal{R}} c_R\, y_R \\
\text{s.t.} \quad & \sum_{R \in \mathcal{R}} a_{iR}\, y_R = 1 && \forall i \in V \\
& \sum_{R \in \mathcal{R}} y_R \le K && \text{(included only when fixed fleet limit } K \text{ applies)} \\
& y_R \in \{0, 1\} && \forall R \in \mathcal{R}.
\end{aligned}$$
While $|\mathcal{R}|$ grows exponentially with $n$, its LP relaxation is dramatically tighter than the 3-index arc MILP and underpins both exact branch-cut-and-price solvers and PHEROMONE's exact tiny-instance subset-partitioning DP oracle (`n <= 12`). Verified on `tiny-6.json` via `scipy.optimize.milp`, matching exact optimum `59.0` with routes `(0, 1, 2, 6, 0)` and `(0, 3, 4, 5, 0)`.

---

## 4. Lower Bounds and Infeasibility Analysis

### 4.1 Necessary Capacity Lower Bound
Since every route carries at most $Q$ units and all demands must be served without splitting, any feasible solution with $m$ vehicles satisfies $m Q \ge \sum_{i=1}^n q_i$, giving the **capacity lower bound** on fleet size:
$$k_{\min} = \left\lceil \frac{\sum_{i=1}^{n} q_i}{Q} \right\rceil.$$

### 4.2 Why $k_{\min} \le K$ Is Necessary Only—Never Sufficient
The bound $k_{\min} \le K$ does **not** prove that $K$ vehicles can pack the customer demands (a classical 1D Bin Packing hardness obstruction).

**Verified Counterexample (`data/fixtures/stress-packing-trap.json`):**  
Consider $n=4$ customers with demands $q = (6, 6, 6, 2)$, vehicle capacity $Q = 10$, and fixed fleet limit $K = 2$.  
- Total demand: $\sum_{i=1}^4 q_i = 20 \le 2 \times 10 = K Q$, so $k_{\min} = \lceil 20 / 10 \rceil = 2 \le K$.  
- **Yet no 2-vehicle packing exists:** three customers have $q_i = 6 > Q/2 = 5$, so by the Pigeonhole Principle no two of those three customers can share a vehicle. At least $3 > K$ vehicles are strictly required. (HiGHS arc MILP and exact DP both prove infeasibility.)

### 4.3 Deterministic Infeasibility vs. Heuristic Failure
- **Proven infeasible (`status = "proven_infeasible"`):** Guaranteed when $\max_{i \in V} q_i > Q$ (e.g., `stress-impossible-demand.json` where $q_3 = 20 > Q = 15$), when $\sum_{i=1}^n q_i > K Q$ under `fixed_max`, or when an exact solver (DP/MILP) returns an infeasibility certificate (as on `stress-packing-trap.json`).
- **Heuristic failure is NOT proof of infeasibility (`status = "no_feasible_found"`):** In `stress-greedy-trap.json` ($Q=10, K=2, q=(3,4,6,6)$), Nearest Feasible Neighbor greedily combines customers $1$ and $2$ ($3+4=7 \le 10$), leaving $\{6, 6\}$ which cannot share the second truck—failing in $K=2$. Yet the exact solution $[0, 1, 3, 0]$ (load $9$) and $[0, 2, 4, 0]$ (load $10$) is feasible at cost $44$. Therefore, PHEROMONE permits capacity-feasible early depot returns (or bounded colony restarts) when needed and never labels a heuristic timeout or packing failure as `"proven_infeasible"`.

---

## 5. Heuristic Desirability, Capacity Masking, and Transition Probabilities

### 5.1 Heuristic Desirability $\eta_{ij}$ and the $\epsilon$ Guard
For any distinct nodes $i \neq j$, heuristic desirability (visibility) is defined as:
$$\eta_{ij} = \frac{1}{\max(c_{ij},\, \epsilon)}, \qquad \epsilon = 10^{-9}.$$
**Why $\epsilon$ is mandatory:** Two distinct customers can share identical coordinates or zero explicit distance ($c_{ij} = 0$, tested in `stress-coincident.json`). Without $\epsilon$, $1/0$ produces `inf` or `ZeroDivisionError`. Clamping only the denominator of $\eta_{ij}$ keeps the true distance evaluation $c_{ij} = 0$ exact in objective accounting while keeping $\eta_{ij} = 10^9$ finite during probabilistic selection.

### 5.2 Capacity-Masked Transition Rule
Suppose an ant currently stands at node $i \in V_0$ with remaining vehicle capacity $r \in [0, Q]$ and unvisited customer set $U \subseteq V$. The **feasible candidate set** is:
$$F_i = \left\{\, j \in U \;:\; q_j \le r \,\right\}.$$
If $F_i = \emptyset$ and $U \neq \emptyset$, the ant **closes the current route** by returning to depot $0$ ($i \to 0$, resetting $r \leftarrow Q$) and opens a new route if fleet policy allows.

When $F_i \neq \emptyset$, the unnormalized edge desirability score is $w_{ij} = \tau_{ij}^\alpha \, \eta_{ij}^\beta$ for $j \in F_i$, and the transition probability is:
$$p_{ij} = \begin{cases} \dfrac{\tau_{ij}^\alpha \, \eta_{ij}^\beta}{\sum_{k \in F_i} \tau_{ik}^\alpha \, \eta_{ik}^\beta}, & j \in F_i, \\[10pt] 0, & j \notin F_i. \end{cases}$$

### 5.3 Numerical Stability & Hyperparameters
- **Log-space stabilization:** When $\beta$ is large and $c_{ij}$ spans orders of magnitude (or coincident nodes yield $\eta = 10^9$), direct exponentiation can overflow or underflow `float64`. Computing $\ell_j = \alpha \ln \tau_{ij} + \beta \ln \eta_{ij}$ and evaluating $w_{ij} = \exp(\ell_j - \max_{k \in F_i} \ell_k)$ cancels any constant scaling factor while guaranteeing $\max_{j \in F_i} w_{ij} = 1.0$ and $\sum_{j \in F_i} w_{ij} \ge 1.0$.
- **All-zero or nonfinite fallback:** If any $w_{ij}$ is nonfinite or $\sum_{k \in F_i} w_{ik} \le 0$ (e.g., pathologically tiny user $\tau$), fall back explicitly to uniform sampling over $F_i$ rather than dividing by zero.
- **Parameter roles:**
  - $\alpha \ge 0$: pheromone memory weight ($\alpha = 0$ disables learning, reducing AS to stochastic greedy search).
  - $\beta \ge 0$: heuristic distance weight ($\beta = 0$ ignores distances, relying solely on trails).
  - $\rho \in [0, 1]$: global evaporation rate ($\rho = 0$ eliminates forgetting, allowing monotonic accumulation without decay).
  - $m \ge 1$: colony size (ants per iteration); $T$: iterations; $\tau_0 > 0$: initial uniform trail strength, $\tau_0 = \frac{1}{n \, L_{\text{init}}}$ for both AS and ACS unless explicitly overridden. This ACS convention agrees with the [author-hosted ACO overview](https://iridia.ulb.ac.be/~mdorigo/Published_papers/All_Dorigo_papers/DorDicGam1999al.pdf). $L_{\text{init}}$ comes from a feasible baseline where available; a star-distance fallback initializes trails when constructive baselines fail. Initialization does not itself install a feasible incumbent.

### 5.4 Worked Numeric Candidate Example with Capacity Masking
Using the exact junction from `data/fixtures/tiny-6.json` (`Q = 15`) when an ant has visited $0 \to 1 \to 2$ (load $5 + 4 = 9$, **residual capacity $r = 6$**), with uniform initial trails $\tau_{2,j} = \tau_0 = 1/462 \approx 0.00216450$, $\alpha = 1.0$, $\beta = 2.0$:

| Candidate $j$ | Distance $c_{2,j}$ | Demand $q_j$ | Fits $r=6$? | $\eta_{2,j} = 1/c_{2,j}$ | Score $\tau_{2,j}^1 \eta_{2,j}^2$ | Normalized $p_{2,j}$ |
|---|---:|---:|---|---:|---:|---:|
| Customer `3` | **2** *(closest!)* | 8 | **No ($8 > 6 \Rightarrow$ Masked)** | `0.500000` *(excluded)* | `0` | **`0.000000` (0.00%)** |
| Customer `4` | 4 | 4 | Yes ($4 \le 6$) | `0.250000` | `1.352814e-4` | **`0.623269` (62.33%)** |
| Customer `5` | 6 | 3 | Yes ($3 \le 6$) | `0.166667` | `6.012506e-5` | **`0.277008` (27.70%)** |
| Customer `6` | 10 | 5 | Yes ($5 \le 6$) | `0.100000` | `2.164502e-5` | **`0.099723` (9.97%)** |
| **Sum over $F_2$** | — | — | $\|F_2\| = 3$ | — | `2.170515e-4` | **`1.000000` (100.00%)** |

Notice how **Customer `3` is strictly the closest unvisited node** ($c_{2,3} = 2$), yet capacity masking forces $p_{2,3} = 0$, redistributing the entire probability mass across $F_2 = \{4, 5, 6\}$.

---

## 6. ACO Variants, Pseudocode, and Complexity

PHEROMONE strictly separates AS, ACS, MMAS, and Hybrid ACO+LS rather than silently mixing update equations (per ADR-004).

### 6.1 Canonical Ant System (AS) — Dorigo, Maniezzo & Colorni (1996)
- **Construction:** Each ant $a \in \{1, \dots, m\}$ constructs a complete candidate fleet solution independently against the fixed matrix $\tau^{(t)}$ using stochastic roulette selection ($p_{ij}$ over $F_i$).
- **Update order (once per iteration $t$):**
  1. **Evaporate all off-diagonal trails:** $\tau_{ij} \leftarrow (1 - \rho)\,\tau_{ij}$ for all $i \neq j$.
  2. **Reinforce from feasible ants only:** Let $\mathcal{A}_{\text{feas}}^{(t)}$ be the subset of ants whose complete solution passed the independent CVRP validator (failed/infeasible ants deposit **zero** pheromone). For each $a \in \mathcal{A}_{\text{feas}}^{(t)}$ with objective $L_a > 0$:
     $$\Delta \tau_{ij}^a = \begin{cases} C / L_a, & \text{if undirected edge } \{i,j\} \text{ is used in } \mathcal{S}_a, \\ 0, & \text{otherwise}, \end{cases}$$
     and update symmetrically $\tau_{ij} \leftarrow \tau_{ij} + \Delta \tau_{ij}^a$, $\tau_{ji} = \tau_{ij}$ **once per distinct undirected edge $\{i,j\}$ per ant** (avoiding accidental double deposition when a symmetric undirected matrix updates $(i,j)$ and $(j,i)$, and noting explicitly that a single-customer out-and-back route $(0, v, 0)$ contributes one edge deposit $\{0,v\}$ per solution under edge-set policy).
- **Zero-length / empty policy:** If $n=0$ (`stress-empty.json`), return $m=0, L=0$ immediately before trail initialization; if a feasible tour achieves $L_a = 0$ (degenerate all-coincident-at-depot instance), skip division by $L_a$ via $\max(L_a, \epsilon)$.
- **Positive finite invariant:** Whenever $\rho < 1$ and $\tau_0 > 0$, $\tau_{ij} > 0$ remains strictly positive and finite.

### 6.2 Ant Colony System (ACS) — Dorigo & Gambardella (1997)
Adapted explicitly to CVRP with canonical $\alpha = 1$ (per Dorigo & Gambardella 1997 unless an explicit generalized variant flag is set):
- **Pseudo-random proportional rule:** Given $q_0 \in [0, 1]$ and draw $q \sim \mathcal{U}(0, 1)$:
  $$j = \begin{cases} \arg\max_{k \in F_i} \left[\tau_{ik} \cdot \eta_{ik}^\beta\right], & \text{if } q \le q_0 \quad \text{(exploitation)}, \\[6pt] J \sim p_{i\cdot} \text{ (Section 5.2 with } \alpha=1\text{)}, & \text{if } q > q_0 \quad \text{(exploration)}. \end{cases}$$
- **Sequential online local pheromone update:** Ants construct sequentially ($a = 1, \dots, m$). Immediately upon traversing edge $\{i, j\}$ (whether customer-to-customer or depot return/departure), update symmetrically:
  $$\tau_{ij} \leftarrow (1 - \xi)\,\tau_{ij} + \xi\,\tau_0, \qquad \tau_{ji} = \tau_{ij}, \qquad \xi \in [0, 1].$$
  Because ants run sequentially, ant $a+1$ immediately observes reduced pheromone along edges just traversed by ant $a$, discouraging trail cloning within the same iteration. (We preserve sequential semantics rather than parallelizing ants silently.)
- **Offline global pheromone update (best-so-far tour $T_{\text{best}}$ only):** Unlike AS, ACS does **not** globally evaporate edges outside $T_{\text{best}}$; only edges $\{i,j\} \in T_{\text{best}}$ of the best-so-far validated feasible solution (cost $L_{\text{best}}$) are updated:
  $$\tau_{ij} \leftarrow (1 - \rho)\,\tau_{ij} + \rho \cdot \frac{1}{L_{\text{best}}}, \qquad \tau_{ji} = \tau_{ij} \quad \forall \{i,j\} \in T_{\text{best}}.$$

### 6.2b MAX-MIN Ant System (MMAS), explicit CVRP adaptation — Stützle & Hoos (2000)
When enabled standalone (`algorithm="mmas"`) or as the swarm backbone of `hybrid_aco` (`aco_variant="mmas"`), MMAS enforces strict explicit trail clamping across all off-diagonal entries:
- **Dynamic trail bounds $[\tau_{\min}, \tau_{\max}]$:** Given effective evaporation $\rho_{\text{eff}} = \max(\rho, 0.02)$, best cost $L_{\text{best}}$, effective size $n_{\text{eff}} = \max(2, n)$, average branching $\text{avg} = \max(2.0, n_{\text{eff}}/2)$, and target convergence probability $p_{\text{best}} \in (0, 1)$ (default `0.05`):
  $$\tau_{\max} = \frac{1}{\rho_{\text{eff}}\,L_{\text{best}}}, \qquad \tau_{\min} = \min\!\left(\tau_{\max},\; \max\!\left(10^{-12},\; \frac{\tau_{\max}\,(1 - \sqrt[n_{\text{eff}}]{p_{\text{best}}})}{(\text{avg} - 1)\,\sqrt[n_{\text{eff}}]{p_{\text{best}}}}\right)\right).$$
- **Trail initialization and bounded update:** Trails initialize at $\tau_{\max}$ unless `tau0` overrides it; the actual initial value is clamped and recorded. Each iteration evaporates every off-diagonal edge, deposits $1/L_{\text{ref}}$ symmetrically on the distinct undirected edges of one validated reference fleet solution, then clamps every off-diagonal entry. The default schedule uses iteration-best except every third iteration, when it uses best-so-far; `acs_global_best_mode="iteration_best"` selects iteration-best throughout. This field is reused for MMAS and does not imply ACS update equations.
- **Implementation conventions:** The probability target is clipped to `[1e-6, 0.99]` when deriving bounds; cost is floored at `1e-6`, and `rho_eff=max(rho,0.02)` keeps the trail ceiling finite even for the `rho=0` diagnostic. These are declared numerical/CVRP conventions, not an exact reconstruction-probability guarantee for capacity-masked fleet construction. Explicit `tau_min`/`tau_max` override dynamic values; when a dynamic minimum exceeds an explicit maximum, the effective interval collapses at that maximum.
- **Automatic stagnation smoothing/reset:** If no global improvement occurs across `18` consecutive iterations, all off-diagonal trails re-initialize to $\tau_{\max}$ so search escapes deep basins without discarding the saved incumbent.

### 6.3 Hybrid ACO + Local Search (`2-opt`, `relocate`, `swap`, and `2-opt*`)
- **Operators (capacity- and fleet-preserving):**
  1. **Intra-route `2-opt`:** Reverses a contiguous segment $[a..b]$ within route $R_r$, computing exact symmetric cost delta $\Delta = (c_{u,b} + c_{a,v}) - (c_{u,a} + c_{b,v}) < 0$ (route load unchanged).
  2. **Inter-route `relocate`:** Moves a customer $x$ from route $R_r$ to an insertion position in $R_{r'}$ only if $\text{load}(R_{r'}) + q_x \le Q$ and $\Delta < 0$; deletes $R_r$ cleanly if emptied.
  3. **Inter-route `swap`:** Exchanges $x \in R_r$ and $y \in R_{r'}$ only if $\text{load}(R_r) - q_x + q_y \le Q$, $\text{load}(R_{r'}) - q_y + q_x \le Q$, and $\Delta < 0$.
  4. **Inter-route `2-opt*` (`2opt_relocate_swap_star`, Potvin & Rousseau 1995):** Splits two routes $R_1 = [0, A_1, B_1, 0]$ and $R_2 = [0, A_2, B_2, 0]$ at arcs $(u_1, v_1)$ and $(u_2, v_2)$, evaluating both cross-tail recombinations in $O(1)$ using prefix demand arrays: (i) direct tail exchange $A_1 + B_2$ and $A_2 + B_1$ with edge delta $(c_{u_1, v_2} + c_{u_2, v_1}) - (c_{u_1, v_1} + c_{u_2, v_2}) < 0$, and (ii) symmetric reversed recombination $A_1 + \text{rev}(A_2)$ and $\text{rev}(B_1) + B_2$ with edge delta $(c_{u_1, u_2} + c_{v_1, v_2}) - (c_{u_1, v_1} + c_{u_2, v_2}) < 0$, strictly checking both new route loads against $Q$.
- **Elite cross-route throttling (`ls_top_k`) & Lamarckian reinforcement:** Inside `hybrid_aco`, each feasible ant runs fast intra-route `2-opt` immediately, while expensive cross-route polishing (`relocate`, `swap`, `2-opt*`) can run selectively on the top-$K$ best colony tours each iteration (calibrated `ls_top_k = 4`) before writing improved validated solutions back into $\tau$.

### 6.4 Algorithm Pseudocode
```text
Algorithm: PHEROMONE Unified ACO for CVRP (AS / ACS / MMAS / Hybrid ACO+LS)
Input: Instance(n, c, q, Q, fleet_policy), mode in {AS, ACS, MMAS, Hybrid},
       params(m, T, alpha, beta, rho, q0, xi, mmas_p_best, ls_mode, ls_top_k, candidate_list_k, seed)

1. Validate input; if n == 0 return feasible([], cost=0).
   If max(q_i) > Q or (fixed_max and sum(q_i) > K*Q) return proven_infeasible.
2. Compute feasible heuristic baseline L_init (Nearest Feasible Neighbor, fallback Clarke-Wright);
   set tau0 <- 1 / (n * L_init) for AS and ACS, or tau_max(L_init) for MMAS; initialize tau.
3. Initialize best_sol <- None; baselines initialize trails but do not seed the incumbent.
4. For iteration t = 1 .. T (while elapsed_time < budget and not cancelled):
     feasible_pool <- []
     For ant a = 1 .. m:
       U <- {1..n}, routes <- [], cur <- 0, rem <- Q, R <- [0]
       While U != empty:
         F <- {j in U : q[j] <= rem}   # optional candidate-list prefilter with full-F fallback
         If F == empty:
           close route R + [0]; open new route if fleet_policy permits (else abort ant)
           cur <- 0; rem <- Q; R <- [0]; continue
         Choose next j in F:
           - AS / MMAS: roulette wheel over p_{cur,j}
           - ACS: q0 greedy argmax (alpha=1) or roulette
         If variant == ACS:
           local decay tau[cur,j] <- (1 - xi)*tau[cur,j] + xi*tau0 (symmetrized)
         append j to R; U <- U \ {j}; rem <- rem - q[j]; cur <- j
       If ant finished all U:
         close final route; validate(routes)
         If ls_mode != none:
           run intra-route 2-opt (and full inter-route LS if ls_top_k is None)
     If mode == Hybrid and ls_top_k is set:
       apply inter-route relocate/swap/2-opt* to top ls_top_k colony candidates & revalidate
     Update global best_sol from validated colony candidates.
     If variant == AS:
       tau[i,j] <- (1 - rho)*tau[i,j] for all i != j
       For each (routes, L_a) in feasible_pool:
         deposit C / L_a symmetrically on distinct undirected edges {u,v} in routes
     Else if variant == MMAS:
       tau[i,j] <- (1 - rho)*tau[i,j] for all i != j
       Select iteration-best, or best-so-far every third iteration under the default schedule
       If reference exists: deposit 1 / max(reference.cost, epsilon) along reference edges
       Clamp all off-diagonal tau[i,j] to [tau_min, tau_max]; reset to tau_max on stagnation
     Else (ACS):
       If best_sol is not None:
         For each distinct undirected edge {u,v} in best_sol:
           tau[u,v] <- (1 - rho)*tau[u,v] + rho / best_sol.cost (symmetrized)
5. Return validated best_sol (or no_feasible_found if best_sol is None).
```

### 6.5 Time & Space Complexity and Fundamental Limitations
- **Construction cost per iteration:** Each ant performs $\Theta(n)$ customer steps (plus $\le n$ depot returns). Because `run_aco` builds `feasible_all = [j for j in sorted(unvisited) ...]` before candidate-list filtering, every step in the current Python implementation still scans unvisited customers in $\Theta(n)$ (yielding **$O(m \cdot n^2)$** per iteration even with a candidate list $\kappa$, while candidate filtering restricts the probabilistic $\tau^\alpha \eta^\beta$ scoring inner loop to $\le \kappa$ candidates whenever `cl_feasible` is non-empty).
- **Local search cost:** Local search is **not** $O(1)$. One full intra-route `_two_opt_route` call restarts a first-improvement scan after each accepted reversal ($O(|R_r|^2)$ per scan, up to $O(|R_r|^3)$ worst-case work across sequential improving moves on one route), and one full pass of `relocate` or `swap` evaluates $O(n^2)$ customer moves. Bounding multi-neighborhood restarts by $P_{\max}$ (`max_passes = 200`, terminating early when `deadline` or cancellation is hit) caps pass iterations cleanly in practical runs, while worst-case per-iteration local search scales super-quadratically without move limits.
- **Space complexity:** **$O(n^2)$** to store the symmetric distance matrix $c$, heuristic matrix $\eta$, and pheromone matrix $\tau$, plus $O(n)$ per ant state.
- **Limitations:** ACO is stochastic (results vary by seed), can suffer premature trail stagnation if $\rho$ or $\tau_0$ is poorly scaled, provides **no** optimality proof or dual bound, and artificial ants construct *entire multi-truck fleet solutions* sequentially—they are neither physical trucks nor biological ants.

---

## 7. Complete Hand-Worked CVRP Example (`data/fixtures/tiny-6.json`)

All figures below were generated directly from `data/fixtures/tiny-6.json` and independently verified in Python (`scipy.optimize.milp`, exact DP, and `random.Random(seed=4)`).

### 7.1 Instance Data ($n = 6$ customers, Depot `0`, $Q = 15$)
| Node | Role | Coordinates $(x_i, y_i)$ | Demand $q_i$ |
|---|---|---:|---:|
| `0` | Depot | `(0, 0)` | `0` |
| `1` | Customer 1 | `(3, 4)` | `5` |
| `2` | Customer 2 | `(7, 7)` | `4` |
| `3` | Customer 3 | `(9, 7)` | `8` |
| `4` | Customer 4 | `(7, 11)` | `4` |
| `5` | Customer 5 | `(3, 12)` | `3` |
| `6` | Customer 6 | `(-3, 7)` | `5` |

Total demand $\sum_{i=1}^6 q_i = 29$, giving capacity lower bound $k_{\min} = \lceil 29 / 15 \rceil = 2$ vehicles.

### 7.2 Exact TSPLIB `EUC_2D` Distance Matrix
Sample rounding checks using $c_{ij} = \lfloor \sqrt{\Delta x^2 + \Delta y^2} + 0.5 \rfloor$:
- $c_{0,1} = \lfloor \sqrt{3^2 + 4^2} + 0.5 \rfloor = \lfloor 5.0 + 0.5 \rfloor = 5$
- $c_{0,3} = \lfloor \sqrt{9^2 + 7^2} + 0.5 \rfloor = \lfloor \sqrt{130} + 0.5 \rfloor = \lfloor 11.4018 + 0.5 \rfloor = 11$
- $c_{2,5} = \lfloor \sqrt{(-4)^2 + 5^2} + 0.5 \rfloor = \lfloor \sqrt{41} + 0.5 \rfloor = \lfloor 6.4031 + 0.5 \rfloor = 6$
- $c_{0,6} = \lfloor \sqrt{(-3)^2 + 7^2} + 0.5 \rfloor = \lfloor \sqrt{58} + 0.5 \rfloor = \lfloor 7.6158 + 0.5 \rfloor = 8$

$$\mathbf{C} = \begin{pmatrix}
0 & 5 & 10 & 11 & 13 & 12 & 8 \\
5 & 0 & 5 & 7 & 8 & 8 & 7 \\
10 & 5 & 0 & 2 & 4 & 6 & 10 \\
11 & 7 & 2 & 0 & 4 & 8 & 12 \\
13 & 8 & 4 & 4 & 0 & 4 & 11 \\
12 & 8 & 6 & 8 & 4 & 0 & 8 \\
8 & 7 & 10 & 12 & 11 & 8 & 0
\end{pmatrix}$$

### 7.3 Reference Baselines and Proven Exact Optimum on `tiny-6`
- **Nearest Feasible Neighbor (NFN):** Greedy picks `0 -> 1 -> 2` (load `9`, remaining `6`), sees `3` masked (`q_3=8 > 6`), picks `4` (`0 -> 1 -> 2 -> 4 -> 0`, load `13`, cost `27`), leaving `{3, 5, 6}` with total demand `16 > 15`—forcing **3 routes**: `[0, 1, 2, 4, 0]` (`27`), `[0, 6, 5, 0]` (`28`), `[0, 3, 0]` (`22`), total **$L_{\text{NFN}} = 77$** (3 vehicles).
- **Clarke-Wright Savings:** Merges into 2 balanced routes `[0, 1, 2, 6, 0]` (load `14`, cost `5+5+10+8 = 28`) and `[0, 3, 4, 5, 0]` (load `15`, cost `11+4+4+12 = 31`), total **$L_{\text{CW}} = 59$**.
- **Exact Optimum (DP & HiGHS MILP):** **$L^* = 59$** with `2` vehicles (`30.51%` lower than NFN `77`).

### 7.4 Deterministic Canonical AS Trace (Iteration 1, $m=2$, `seed=4`)
Parameters: $\alpha = 1.0$, $\beta = 2.0$, $\rho = 0.1$, $C = 1.0$, $\tau_0 = \frac{1}{n \, L_{\text{NFN}}} = \frac{1}{6 \times 77} = \frac{1}{462} \approx 0.00216450$.

#### Ant 1 Trajectory (Cumulative RNG stream from `random.Random(4)`)
1. **Step 1 (at Depot `0`, $r = 15$, $F_0 = \{1,2,3,4,5,6\}$):**  
   Normalized probabilities: $p_{0,1}=0.461089$, $p_{0,2}=0.115272$, $p_{0,3}=0.095266$, $p_{0,4}=0.068208$, $p_{0,5}=0.080050$, $p_{0,6}=0.180113$.  
   RNG draw $u_1 = 0.236048 \le 0.461089 \implies$ selects **Customer `1`** ($c_{0,1}=5$, load $5$, $r \leftarrow 10$).
2. **Step 2 (at `1`, $r = 10$, $F_1 = \{2,3,4,5,6\}$):**  
   Probabilities: $p_{1,2}=0.356931$, $p_{1,3}=0.182108$, $p_{1,4}=0.139426$, $p_{1,5}=0.139426$, $p_{1,6}=0.182108$.  
   RNG draw $u_2 = 0.103166 \le 0.356931 \implies$ selects **Customer `2`** ($c_{1,2}=5$, load $9$, $r \leftarrow 6$).
3. **Step 3 — Capacity-Masking Junction (at `2`, $r = 6$, $U = \{3,4,5,6\}$):**  
   Customer `3` ($c_{2,3}=2$, closest!) has $q_3 = 8 > 6 \implies$ **MASKED** ($p_{2,3}=0$).  
   Feasible $F_2 = \{4, 5, 6\}$ with probabilities (Section 5.4): $p_{2,4}=0.623269$, $p_{2,5}=0.277008$, $p_{2,6}=0.099723$.  
   RNG draw $u_3 = 0.396058 \le 0.623269 \implies$ selects **Customer `4`** ($c_{2,4}=4$, load $13$, $r \leftarrow 2$).
4. **Step 4 — Depot Return (at `4`, $r = 2$, $U = \{3,5,6\}$):**  
   All remaining demands $\{8, 3, 5\} > 2 \implies F_4 = \emptyset$. Return to depot `0` ($c_{4,0}=13$).  
   **Route 1 closed:** `[0, 1, 2, 4, 0]`, load `13/15`, cost $5 + 5 + 4 + 13 = 27$. Reset $r \leftarrow 15$.
5. **Step 5 (at Depot `0`, $r = 15$, $F_0 = \{3,5,6\}$):**  
   Probabilities: $p_{0,3}=0.268032$, $p_{0,5}=0.225221$, $p_{0,6}=0.506747$.  
   RNG draw $u_4 = 0.154972 \le 0.268032 \implies$ selects **Customer `3`** ($c_{0,3}=11$, load $8$, $r \leftarrow 7$).
6. **Step 6 (at `3`, $r = 7$, $F_3 = \{5,6\}$):**  
   Probabilities: $p_{3,5}=0.692308$, $p_{3,6}=0.307692$.  
   RNG draw $u_5 = 0.066515 \le 0.692308 \implies$ selects **Customer `5`** ($c_{3,5}=8$, load $11$, $r \leftarrow 4$).
7. **Step 7 — Depot Return (at `5`, $r = 4$, $U = \{6\}$):**  
   $q_6 = 5 > 4 \implies F_5 = \emptyset$. Return to depot `0` ($c_{5,0}=12$).  
   **Route 2 closed:** `[0, 3, 5, 0]`, load `11/15`, cost $11 + 8 + 12 = 31$. Reset $r \leftarrow 15$.
8. **Step 8 (at Depot `0`, $r = 15$, $F_0 = \{6\}$):**  
   $p_{0,6}=1.000000$, $u_6 = 0.401591 \implies$ selects `6`, returns `6 -> 0` ($c_{0,6}+c_{6,0}=16$).  
   **Route 3 closed:** `[0, 6, 0]`, load `5/15`, cost `16`.

**Ant 1 Total:** $\mathcal{S}_1 = \{[0,1,2,4,0],\, [0,3,5,0],\, [0,6,0]\}$, total cost $L_1 = 27 + 31 + 16 = \mathbf{74}$.

#### Ant 2 Trajectory (Continuing the `random.Random(4)` stream)
Following the same rules, Ant 2 selects $0 \xrightarrow{u=0.917955} 6 \xrightarrow{u=0.800452} 5 \xrightarrow{u=0.765163} 4 \to 0$ (load `12`, cost `33`), then $0 \xrightarrow{0.221928} 1 \xrightarrow{0.536680} 2 \to 0$ (load `9`, cost `20`), then $0 \xrightarrow{0.276683} 3 \to 0$ (load `8`, cost `22`), yielding $\mathcal{S}_2 = \{[0,6,5,4,0],\, [0,1,2,0],\, [0,3,0]\}$ with total cost $L_2 = 33 + 20 + 22 = \mathbf{75}$.

#### One Complete AS Evaporation & Deposit Step (End of Iteration 1)
1. **Evaporation ($\rho = 0.1$):** Every off-diagonal edge becomes $(1 - 0.1)\,\tau_0 = 0.9 / 462 = 0.00194805$.
2. **Reinforcement:**
   - Ant 1 ($L_1 = 74$) deposits $\Delta^1 = 1/74 \approx 0.01351351$ on distinct undirected edges $\{(0,1), (0,3), (0,4), (0,5), (0,6), (1,2), (2,4), (3,5)\}$.
   - Ant 2 ($L_2 = 75$) deposits $\Delta^2 = 1/75 \approx 0.01333333$ on distinct undirected edges $\{(0,1), (0,2), (0,3), (0,4), (0,6), (1,2), (4,5), (5,6)\}$.
3. **Resulting Reinforced Trails $\tau^{(1)}$:**
   - Edges used by **both** ants—`(0,1), (0,3), (0,4), (0,6), (1,2)`: `0.00194805 + 0.01351351 + 0.01333333 = 0.02879490`.
   - Edges used by **Ant 1 only**—`(0,5), (2,4), (3,5)`: `0.00194805 + 0.01351351 = 0.01546157`.
   - Edges used by **Ant 2 only**—`(0,2), (4,5), (5,6)`: `0.00194805 + 0.01333333 = 0.01528139`.
   - Unused edges (e.g., `(2,5)`, `(2,6)`): decay to `0.00194805`.

#### Impact on Next-Iteration Decision Probabilities (at Node `2`, $r = 6$)
Re-evaluating the exact same capacity-masked junction `(at node 2, r = 6)` under $\tau^{(1)}$:

| Candidate $j \in F_2$ | $\tau_{2,j}^{(0)} \to \tau_{2,j}^{(1)}$ | Score under $\tau^{(1)}$ | $p_{2,j}$ (Iter 1 $\to$ Iter 2) |
|---|---:|---:|---:|
| Customer `4` | `0.00216450` $\to$ `0.01546157` | `9.663478e-4` | `62.33%` $\to$ **`92.92%`** |
| Customer `5` | `0.00216450` $\to$ `0.00194805` | `5.411255e-5` | `27.70%` $\to$ **`5.20%`** |
| Customer `6` | `0.00216450` $\to$ `0.00194805` | `1.948052e-5` | `9.97%` $\to$ **`1.87%`** |

**Scientific insight from this trace:** In just a single AS update, reinforcement drove $p_{2,4}$ from $62.33\%$ to $92.92\%$—even though the global optimum (`59`) actually traverses `(2,6)` rather than `(2,4)`! Because $\Delta = 1/74 \approx 6.24\,\tau_0$, single-iteration AS deposits overwhelm $\tau_0$, illustrating directly why initial trail scaling, evaporation tuning ($\rho$), ACS local decay ($\xi$), and local search (`2-opt` / `relocate` / `swap`) are critical to avoid premature convergence.

---

## 8. Pre-Registered Research Questions & Hypotheses

Stated prior to executing experimental suites (`experiments/`):
1. **RQ1 (Pheromone Feedback):** *Does learned pheromone memory improve solution quality over unguided stochastic feasible sampling ($\alpha=0$) and greedy Nearest Feasible Neighbor?*  
   **Hypothesis H1:** Both AS and ACS ($\alpha > 0, \rho > 0$) achieve lower median tour costs and higher improvement over NFN than pure heuristic sampling ($\alpha = 0$) across multi-seed runs.
2. **RQ2 (Local Search under Equal Time Budget):** *Does Hybrid ACO + Local Search (`2-opt`, `relocate`, `swap`) outperform pure ACO (`AS` and `ACS` without LS) under matched wall-clock budgets?*  
   **Hypothesis H2:** Hybrid ACO achieves strictly lower median gap-to-BKS on medium/large instances (`B-n31-k5` through `X-n101-k25`) under equal time budgets despite higher per-iteration cost, because $O(n^2)$ neighborhood polishing removes geometric crossings and capacity imbalances much faster than probabilistic sampling alone.
3. **RQ3 (Parameter Sensitivity):** *How sensitive are AS/ACS convergence and diversity to $(\alpha, \beta, \rho, q_0, m)$?*  
   **Hypothesis H3:** High $\alpha$ and $q_0 \to 1$ accelerate early drop in cost but increase stagnation (low edge entropy) on multimodal instances; moderate heuristic bias ($\beta \in [2, 3]$) and balanced evaporation ($\rho \in [0.05, 0.2]$) yield the best anytime trade-off.
4. **RQ4 (Scaling & Capacity Tightness):** *How do runtime, gap-to-BKS, and feasibility rates scale across problem size ($n \in [12, 241]$) and capacity-tightness stress fixtures?*  
   **Hypothesis H4:** Gap-to-BKS and wall-clock time grow super-linearly with $n$ without local search; under tight fixed-$K$ bounds (`stress-greedy-trap`), greedy construction fails while randomized restarts/ACO can discover feasible packings, whereas `stress-packing-trap` and `stress-impossible-demand` must cleanly return infeasibility/no-feasible without hangs.

---

## 9. Primary References (Verified 2026-12-02)

1. **Dorigo, M., Maniezzo, V., & Colorni, A. (1996).** "Ant System: Optimization by a Colony of Cooperating Agents." *IEEE Transactions on Systems, Man, and Cybernetics—Part B: Cybernetics*, **26**(1), 29–41. DOI: `https://doi.org/10.1109/3477.484436`. *(Verified 2026-12-02)*
2. **Dorigo, M., & Gambardella, L. M. (1997).** "Ant Colony System: A Cooperative Learning Approach to the Traveling Salesman Problem." *IEEE Transactions on Evolutionary Computation*, **1**(1), 53–66. DOI: `https://doi.org/10.1109/4235.585892`. *(Verified 2026-12-02)*
3. **Bullnheimer, B., Hartl, R. F., & Strauss, C. (1999).** "An Improved Ant System Algorithm for the Vehicle Routing Problem." *Annals of Operations Research*, **89**, 319–328. DOI: `https://doi.org/10.1023/A:1018940026670`. *(Verified 2026-12-02)*
4. **Clarke, G., & Wright, J. W. (1964).** "Scheduling of Vehicles from a Central Depot to a Number of Delivery Points." *Operations Research*, **12**(4), 568–581. DOI: `https://doi.org/10.1287/opre.12.4.568`. *(Verified 2026-12-02)*
5. **Uchoa, E., Pecin, D., Pessoa, A., Poggi, M., Vidal, T., & Subramanian, A. (2017).** "New benchmark instances for the Capacitated Vehicle Routing Problem." *European Journal of Operational Research*, **257**(3), 845–858. DOI: `https://doi.org/10.1016/j.ejor.2016.08.012`. *(Verified 2026-12-02)*
6. **Stützle, T., & Hoos, H. H. (2000).** "MAX-MIN Ant System." *Future Generation Computer Systems*, **16**(8), 889–914. DOI: `https://doi.org/10.1016/S0167-739X(00)00043-1`.
7. **Potvin, J.-Y., & Rousseau, J.-M. (1995).** "An Exchange Heuristic for Routeing Problems with Time Windows." *Journal of the Operational Research Society*, **46**(12), 1433–1446. DOI: `https://doi.org/10.1057/jors.1995.204`.
8. **CVRPLIB (Capacitated Vehicle Routing Problem Library), PUC-Rio:** `https://galgos.inf.puc-rio.br/cvrplib/`. *(Attempted live connection timed out 2026-12-02; verified MIT mirrors listed below used for file retrieval)*
9. **PyVRP / VRPLIB (Leon Lan, MIT License):** `https://github.com/PyVRP/VRPLIB` (`tests/data/cvrplib/`, retrieved and SHA-256 verified 2026-12-02).
10. **HGS-CVRP (Thibaut Vidal, MIT License):** `https://github.com/vidalt/HGS-CVRP` (`Instances/CVRP/`, retrieved and SHA-256 verified 2026-12-02).
