# Federated learning across three hospitals

Until now all data were treated as if they were in one place. In practice, as in multi-hospital projects, each hospital keeps its own data. Here H1, H2 and H3 are three federated clients, and four approaches are compared:

| Scenario | How it works | Role |
|---|---|---|
| **Local** | each hospital trains only on its own data | what a hospital gets alone |
| **Centralized** | all training data pooled | upper bound, usually not allowed |
| **FedAvg** | each hospital runs a few training steps from the global model; the server averages the weights; repeated for 60 rounds | the approach under study |
| **FedAvg + local intercept** | shared FedAvg weights, intercept re-estimated on local data | simple personalization |

Same data, features and binary 12-month label as [project 01](../01-hf-risk-12m/). Data are synthetic (`data/generate_data.py`). Analysis in `analysis.ipynb`; reasoning in [`DECISIONS.md`](DECISIONS.md).

## Main choices
- **Harmonization before training:** H2 creatinine converted to mg/dL at the hospital, before anything is shared. In a real federation this is where a common data model (such as OMOP) and shared feature code come in.
- **Federated preprocessing statistics:** each hospital sends only counts, sums and sums of squares; the server computes the global mean and standard deviation and sends them back, and every hospital applies the same transformation. Standardizing each hospital separately would give the same feature a different meaning at each site.
- **Model:** logistic regression written by hand with gradient descent, so it is explicit that only the weight vector travels.
- **FedAvg:** 60 rounds, 5 local gradient steps per round, server average weighted by number of patients; also tested with equal weights.
- **Evaluation:** the final model is evaluated by each hospital on its own held-out test set (20% of its patients); only aggregates are reported: AUROC with bootstrap CI, mean predicted risk and observed rate.

## Results

| Scenario | H1 AUROC | H2 AUROC | H3 AUROC (95% CI) | H1 pred. / obs. | H2 pred. / obs. | H3 pred. / obs. |
|---|---|---|---|---|---|---|
| Local | 0.618 | 0.627 | 0.635 (0.46–0.78) | 42% / 43% | 53% / 52% | 34% / 32% |
| Centralized | 0.609 | 0.614 | 0.638 (0.48–0.78) | 43% / 43% | 49% / 52% | 42% / 32% |
| FedAvg (by patients) | 0.610 | 0.612 | 0.635 (0.47–0.78) | 43% / 43% | 49% / 52% | 42% / 32% |
| FedAvg (equal weights) | 0.606 | 0.611 | 0.635 (0.47–0.78) | 42% / 43% | 47% / 52% | 40% / 32% |
| FedAvg + local intercept (H3) | 0.610 | 0.612 | 0.635 (0.47–0.78) | 43% / 43% | 49% / 52% | 34% / 32% |

![Convergence and calibration error](figures/federated.png)

- **FedAvg reaches the centralized solution** (weights almost identical, same test loss). For a convex model like logistic regression this is expected: privacy costs no accuracy here. With neural networks and more heterogeneous hospitals the gap is usually larger. The test loss dips slightly below the centralized one in the early rounds and then converges to it, an early-stopping-like effect.
- **Discrimination cannot separate the models at H3:** its test set has only 57 patients and the AUROC interval spans 0.46–0.78. I expected the local H3 model to discriminate worse; with this sample size that cannot be shown either way.
- **Calibration is where the models differ.** Local models are calibrated to their own hospital. The shared model, centralized or federated, overestimates risk at H3 by about 10 points and underestimates it at H2 by about 3.
- **Equal weights shift the compromise** (H3 slightly better, H2 worse) without removing it.
- **A local intercept** brings H3 to 34% vs 32% observed with unchanged AUROC: the shared model's ranking plus local calibration. In practice it would be applied at every hospital, H2 included.

## Limitations and next steps
- Binary label with censored patients excluded (inflated event rate, see project 01); a federated survival model would fix it.
- Not simulated: protection of the updates (secure aggregation, differential privacy), client dropouts, communication costs. On a real platform such as Flower these are part of the infrastructure.
- Medians are hard to compute federatedly; mean imputation plus a missing indicator was used.
- Try FedProx against client drift, and personalization at every hospital.
- Hospital test sets are small; with real data, pooled evaluation across sites or repeated splits would give tighter estimates.

## How to run
```bash
python data/generate_data.py
jupyter notebook analysis.ipynb
```
