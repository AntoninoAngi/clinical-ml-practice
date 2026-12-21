# 12-month risk with survival analysis

Same question as [project 01](../01-hf-risk-12m/): at an outpatient visit, what is the risk of a heart-failure hospitalization or death within 12 months? Project 01 excluded the 27% of patients with less than 12 months of follow-up and no event, which inflated the event rate from 32% to 44%. Here those censored patients are kept, using a survival target.

Data are synthetic (`data/generate_data.py`, same data as project 01). Analysis in `analysis.ipynb`; reasoning in [`DECISIONS.md`](DECISIONS.md).

## Main choices
- **Data, prediction time and features:** as in project 01 (one random visit per patient, features as of that visit, H2 creatinine converted to mg/dL).
- **Target:** a pair instead of a binary label: the **time** from the index date to the first hospitalization or death, or to the end of follow-up, and an **event** indicator. Censored patients stay in and contribute the time they were observed (2,567 patients instead of 1,871).
- **Administrative censoring at 12 months:** events after 12 months are treated as censored at 12 months, since the question is about 12-month risk. Later follow-up is not used.
- **Split:** H3 held out as an unseen hospital; H1 and H2 split 80/20, stratified on the event.
- **Models:** Cox proportional hazards (baseline), random survival forest, gradient-boosted survival model. Imputation and scaling fitted on the training set only.
- **Metrics:** C-index with bootstrap 95% CIs, time-dependent AUC at 12 months, Brier score at 12 months, and calibration at 12 months: predicted risk vs Kaplan–Meier observed risk, overall and by risk group (a binary calibration error does not handle censored patients).

## Results

| Model | Test set | C-index (95% CI) | AUC at 12 months | Brier at 12 months | Predicted 12-month risk | Observed (Kaplan–Meier) |
|---|---|---|---|---|---|---|
| Cox | Internal | 0.609 (0.557–0.668) | 0.632 | 0.229 | 0.400 | 0.402 |
| Cox | H3 (unseen) | 0.646 (0.587–0.701) | 0.652 | 0.182 | 0.339 | 0.252 |
| RSF | Internal | 0.593 (0.546–0.645) | 0.629 | 0.229 | 0.404 | 0.402 |
| RSF | H3 (unseen) | 0.620 (0.561–0.679) | 0.615 | 0.187 | 0.351 | 0.252 |
| Boosting | Internal | 0.588 (0.536–0.643) | 0.620 | 0.233 | 0.407 | 0.402 |
| Boosting | H3 (unseen) | 0.612 (0.552–0.665) | 0.620 | 0.188 | 0.361 | 0.252 |

![12-month calibration](figures/survival_calibration.png)

- **Model choice: Cox.** The confidence intervals of the three models overlap heavily, so there is no evidence that the more complex models are better.
- **Censoring fixed:** internally, predicted and observed 12-month risk now match (40.0% vs 40.2%), unlike project 01 where excluding censored patients inflated the event rate.
- **H3 is still overestimated** (34% vs 25%). Censoring and the shift between hospitals are two different problems: the survival model fixes the first, H3 still needs local recalibration.
- The C-index is not directly comparable with the AUROC of project 01: different patients (censored ones included) and a different metric.

## Limitations and next steps
- Local recalibration for H3, as in project 01, applied to the 12-month survival predictions.
- Check the proportional hazards assumption of the Cox model.
- One visit per patient: see [project 03](../03-all-visits/).
- No hyperparameter tuning; data are synthetic.

## How to run
```bash
python data/generate_data.py
jupyter notebook analysis.ipynb
```
