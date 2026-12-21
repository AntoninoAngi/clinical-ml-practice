# Every visit as a prediction time: grouped split, temporal validation, subgroups

Projects 01 and 02 used one random visit per patient. In practice the model would be used at every visit, so here every visit is a prediction time: 8,986 visits from 2,567 patients, several rows per patient. Survival target and Cox model as in [project 02](../02-hf-survival/).

Data are synthetic (`data/generate_data.py`, same data as projects 01 and 02). Analysis in `analysis.ipynb`; reasoning in [`DECISIONS.md`](DECISIONS.md).

## Main choices
- **Features as of each visit:** last available value of each lab, number of previous visits and hospitalizations, age, sex, diabetes, NT-proBNP missing indicator, plus **days since the last NT-proBNP measurement**, since the last value can be old.
- **Target:** (time, event) from each visit, censored at 12 months.
- **Grouped split:** all visits of a patient go either to training or to test. H3 held out as an unseen hospital.
- **Cluster bootstrap:** confidence intervals resample patients with all their visits, because visits of the same patient are not independent.
- **Temporal validation:** train on visits up to 1 July 2021, whose 12-month windows close before the cutoff; test on visits from 1 July 2022.
- **Subgroups:** sex, age, reduced vs preserved ejection fraction, diabetes, NT-proBNP measured or missing. For each, discrimination and calibration with confidence intervals.

## Results

**Grouped vs naive split, and two kinds of bootstrap**

| Test set | C-index | 95% CI, patients resampled | 95% CI, visits resampled (wrong) | Predicted 12-month risk | Observed (Kaplan–Meier) |
|---|---|---|---|---|---|
| Internal, grouped split | 0.646 | 0.611–0.687 | 0.615–0.670 | 0.333 | 0.330 |
| H3 (unseen) | 0.612 | 0.560–0.660 | 0.580–0.644 | 0.291 | 0.221 |
| Internal, naive row split | 0.648 | 0.617–0.676 | 0.621–0.676 | 0.337 | 0.325 |

- Resampling visits instead of patients gives intervals about 40% narrower: false confidence.
- Here the naive row split barely inflated the C-index, because patients have few visits (about 3.5) and Cox is a linear model that cannot memorize individuals. With flexible models and many visits per patient the effect is usually much larger, and it cannot be known in advance, so the grouped split is always used.
- H3 is still overestimated (29% vs 22%), as in projects 01 and 02.

**Temporal validation**

Trained on 2,893 visits up to July 2021, tested on 3,126 visits from July 2022: C-index 0.613 (0.584–0.641), lower than with the patient-level split, and predicted risk 37.4% vs observed 32.6%. A model trained on the past loses some discrimination and overestimates risk in the future: it needs monitoring and periodic recalibration.

**Subgroups**

![Calibration by subgroup](figures/subgroups.png)

- Calibration holds across subgroups: predicted and observed risk differ by at most about two percentage points, with no systematic error for any group.
- Discrimination is similar by sex and age (C-index about 0.63–0.65) and lower when NT-proBNP is missing (0.593, 95% CI 0.52–0.67): without the main marker, the model separates patients less well. This is worth telling clinicians.
- Subgroup intervals are wide: small differences cannot be claimed.

## Limitations and next steps
- Ethnicity and other characteristics that matter for fairness are not in the data; which subgroups to check should be agreed with clinicians and patients during requirements elicitation.
- Visits are not equally distributed: patients with many visits weigh more in the metrics. Weighting by patient is an alternative.
- H3 recalibration and temporal recalibration not done here.
- Data are synthetic; no hyperparameter tuning.

## How to run
```bash
python data/generate_data.py
jupyter notebook analysis.ipynb
```
