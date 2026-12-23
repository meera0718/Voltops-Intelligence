# Optimization Mathematical Formulation (`03-optimization-engine`)

Implemented in `03-optimization-engine/src/voltops_optimizer/engine.py` using Google OR-Tools CP-SAT (`ortools-cp-sat`).

## 1. Decision Variables

- $x_{v,o} \in \{0, 1\}$: Assignment of EV $v$ to delivery order $o$.
- $\text{served}_o \in \{0, 1\}$: Indicator that order $o$ is fulfilled by exactly one compatible vehicle.
- $\text{start}_o \in [e_o, T-1]$: Delivery start slot index; $\text{delay}_o \ge \max(0, \text{start}_o - d_o)$.
- $p_{v,t} \in [0, p^{\max}_v] \cap \mathbb{Z}$: Active charging power (kW) allocated to EV $v$ during interval $t$.
- $z_{v,c,t} \in \{0, 1\}$: Binary occupancy assigning EV $v$ to compatible physical charger $c$ during interval $t$.
- $\text{soc}_{v,t} \in [0, C_v]$ (scaled to integer deci-kWh, $0.1\text{ kWh}$): Battery energy trajectory across intervals.

## 2. Constraints

1. **Order Assignment & Compatibility:** Each order is assigned to at most one region-, payload-, and battery-compatible vehicle (`sum_v x[v, o] == served[o]`).
2. **Non-Overlapping Charger Occupancy:** For every physical charger $c$ and interval $t$: $\sum_v z_{v,c,t} \le 1$, and $p_{v,t} \le \sum_c z_{v,c,t} \min(p^{\max}_v, p^{\max}_c)$.
3. **Depot Active Power & Apparent Power (`kW` vs `kVA`):**
   $$P_{\text{eff}} = \min\left(P_{\text{cap,kW}},\ S_{\text{xfmr,kVA}} \times \text{PF}\right), \quad \sum_v p_{v,t} \le P_{\text{eff}} \ \forall t$$
4. **Battery SoC Balance:** Using charging efficiency $\eta_v$ and interval duration $\Delta h \in \{0.25, 0.5, 1.0\}\text{ hr}$:
   $$\text{soc}_{v,t} = \text{soc}_{v,t-1} + p_{v,t} \Delta h \eta_v, \quad \text{soc}_{v,T-1} - \sum_o E_{v,o} x_{v,o} \ge \text{Reserve}_v$$

## 3. Multi-Objective & Validation

Minimizes weighted sum of ToD electricity cost (using `VERIFIED` tariffs), peak demand kW charge, delivery delay slack, travel distance cost, high-power charging proxy, and unserved order penalties. Post-solve validation independently checks all constraints in `solution_validator.py`; failures force solver status `INFEASIBLE`.
