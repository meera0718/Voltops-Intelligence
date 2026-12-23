"""Configuration defaults and objective weights for the OR-Tools CP-SAT engine."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ObjectiveWeights:
    energy_cost_weight: int = 100
    demand_charge_weight: int = 40
    delay_penalty_weight: int = 250
    unserved_order_penalty: int = 50000
    distance_weight: int = 25
    degradation_high_power_weight: int = 15

    @classmethod
    def for_mode(cls, mode: str) -> "ObjectiveWeights":
        if mode == "minimize_cost":
            return cls(energy_cost_weight=160, demand_charge_weight=25, distance_weight=20)
        if mode == "minimize_demand":
            return cls(energy_cost_weight=60, demand_charge_weight=220, degradation_high_power_weight=25)
        if mode == "minimize_delay":
            return cls(delay_penalty_weight=600, unserved_order_penalty=100000)
        if mode == "minimize_distance":
            return cls(distance_weight=140, energy_cost_weight=80)
        if mode == "reduce_degradation":
            return cls(demand_charge_weight=120, degradation_high_power_weight=90)
        return cls()
