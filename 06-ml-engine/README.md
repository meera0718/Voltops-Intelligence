# 06-ml-engine

Predictive machine-learning pipelines and models for VoltOps Intelligence.

## Scope

- Energy consumption estimation
- Travel time prediction
- Demand and charging forecasting
- Planned stack: Scikit-learn, XGBoost, Pandas, NumPy

## Guardrail

Machine learning predictions inform solver inputs only and **must never override** physical, battery, or depot electrical feasibility constraints enforced by `03-optimization-engine/`.

## Status

Directory structure established. No models have been trained or generated.
