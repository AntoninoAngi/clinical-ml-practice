# 12-month risk of heart-failure hospitalization or death

Predict, at an outpatient visit, the risk that a patient with heart failure is hospitalized for heart failure or dies within the next 12 months.

Data are synthetic (`data/generate_data.py`). Analysis in `analysis.ipynb`; the reasoning behind each choice is in [`DECISIONS.md`](DECISIONS.md).

## Data
- 3,000 patients from three hospitals (H1, H2, H3), with visits over time (NT-proBNP, creatinine, systolic blood pressure, ejection fraction) and events (heart-failure hospitalizations, deaths).
- 2,567 patients have at least one visit; the other 433 have no moment at which a prediction could be made.

Issues found during exploration:
- **Units:** H2 records creatinine in µmol/L, the others in mg/dL. Converted H2 values (÷ 88.4). In a real project I would confirm this with the data owner first, and keep a per-site distribution check in the pipeline.
- **Missing values:** NT-proBNP is missing in 37% of visits and ejection fraction in 15%. NT-proBNP is likely not missing at random (measured more when clinicians suspect worsening), so its absence is informative.
- **Censoring:** 27% of patients have less than 12 months of follow-up and no event; the share is similar across hospitals (25–31%).

## Main choices
- **Prediction time:** one random visit per patient. The first visit would only capture early disease, and the last visit is biased towards the end of follow-up; a random visit covers the whole disease course, as the model would be used in practice.
- **Features (as of the prediction time only):** last available value of each lab, an NT-proBNP missing indicator, number of previous visits and previous heart-failure hospitalizations, age, sex, diabetes. Labs from the index visit are included (available to the clinician); a hospitalization on the same day is treated as outcome, not history, since it may follow the visit.
- **Outcome:** 1 if a hospitalization or death occurs from the index date up to 12 months later, otherwise 0.
- **Censored patients:** excluded (1,871 patients analysed). This raises the event rate from 32% to 44%, so predicted risks are biased upwards (see limitations).
- **Missing values:** median imputation inside a scikit-learn pipeline for logistic regression (fitted on the training set only); gradient boosting handles missing values natively.
- **Split:** H3 is held out entirely as an unseen hospital. H1 and H2 are split 80/20, stratified on the outcome; with one row per patient this is a patient-level split.
- **Models:** logistic regression (baseline) and gradient boosting. Metrics: AUROC with bootstrap 95% CIs, AUPRC, Brier score, calibration (mean predicted vs observed, calibration curve). Runs tracked in Weights & Biases.

## Results

| Model | Test set | AUROC (95% CI) | AUPRC | Brier | Mean predicted | Observed |
|---|---|---|---|---|---|---|
| Logistic | Internal (H1+H2) | 0.678 (0.617–0.735) | 0.655 | 0.225 | 0.462 | 0.465 |
| Logistic | H3 (unseen) | 0.635 (0.569–0.704) | 0.449 | 0.213 | 0.413 | 0.310 |
| Boosting | Internal (H1+H2) | 0.655 (0.592–0.714) | 0.637 | 0.230 | 0.457 | 0.465 |
| Boosting | H3 (unseen) | 0.611 (0.540–0.680) | 0.429 | 0.220 | 0.393 | 0.310 |

![Calibration curves](figures/calibration.png)

Interactive Weights & Biases report: [link](https://forge.coreweave.com/wandb/antoangi/hf-risk-12m/reports/Graphs-for-hf-risk-12m---VmlldzoxODQ2MDIxMg?accessToken=sywv7mk0tlo7e2guu68z2fl5ygm53l5lfyfwdgzbpptx4m7t28i5cl1ttv2cxaeo)

- **Model choice: logistic regression.** The two models perform almost identically and their confidence intervals overlap heavily, so there is no evidence that boosting is better; the simpler, more interpretable model is preferred.
- **Unseen hospital:** discrimination drops modestly on H3, and calibration breaks. Internally the model is well calibrated (46% predicted vs 46.5% observed), but on H3 it overestimates risk by about 10 percentage points (41% vs 31%), consistent with a lower event rate there. AUPRC is not comparable across hospitals because it depends on prevalence.

## Limitations and next steps
- **Recalibration for H3:** the model should not be used at H3 as is. With local outcome data, recalibrate the intercept (and check the slope); this does not change AUROC.
- **Censoring:** use a survival model (Cox, random survival forest; C-index and time-dependent calibration) or inverse probability of censoring weights, instead of excluding 27% of patients.
- **Old measurements:** the last value may be years old; add days since last measurement for each lab.
- **One visit per patient:** use all visits as prediction times, keeping the split at patient level.
- **Further validation:** temporal validation (train on earlier, test on later index dates), subgroup performance (sex, age), and check that the NT-proBNP missing indicator behaves similarly across hospitals.
- **Tuning:** no hyperparameter search was done; use nested cross-validation.
- AUROCs are modest (about 0.61–0.68), and the data are synthetic.

## How to run
```bash
python data/generate_data.py   # recreates the same CSV files (fixed seed)
jupyter notebook analysis.ipynb
```
Set `USE_WANDB = True` in the notebook to log the runs to Weights & Biases.
