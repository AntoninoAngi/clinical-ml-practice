# Decision log

My reasoning for each step, including what I got wrong at first and corrected.

## 1. Exploring the data
- **Creatinine in H2 is about 88 times higher than in H1 and H3.** I read it as a unit problem: µmol/L instead of mg/dL. I converted it (÷ 88.4). In a real project I would confirm with the data owner before correcting, since a strange value could also be an error, and I would keep a per-hospital distribution check as a fixed step of the pipeline.
- **NT-proBNP is missing in 37% of visits.** My first reading was that it was not a problem, because clinicians may simply not order it for patients they consider stable. I corrected this: precisely because it is probably not missing at random, it is informative and it is a risk. Dropping incomplete rows would keep mostly sicker patients; mean imputation would throw the information away; and in a new hospital with different ordering habits, "missing" may mean something else. So I impute and add a missing indicator.

## 2. Prediction time
- **One random visit per patient.** The first visit would only capture early disease. The last visit is biased, because it tends to be close to death or to the end of follow-up. A random visit covers the whole disease course, which matches how the model would be used: at any visit.

## 3. Features
- **Only data available at the prediction time.** Labs from the index visit are included, because the clinician has them. Hospitalizations are counted only strictly before the index date: one on the same day may have happened after the visit, and may be the very outcome I want to predict.
- **Last available value of each lab.** This value may be years old. A next step is to add the days since the last measurement.

## 4. Outcome and censoring
- **Binary outcome:** 1 if a hospitalization or death occurs from the index date up to 12 months later, 0 if the patient is followed for 12 months without events.
- **Censored patients** (no event, follow-up shorter than 12 months) are excluded: I cannot call them 0. A patient with an event before the end of follow-up stays a 1.
- **What I found:** 27% of patients are censored, and excluding them raises the event rate from 32% to 44%, because only non-events are removed. Predicted risks will therefore be biased upwards. The proper fix is a survival model (Cox, random survival forest) that uses censored patients, or inverse probability of censoring weights.

## 5. Split
- **H3 is held out entirely** as a hospital never seen in training: the most realistic test of whether the model transfers.
- **H1 and H2 are split 80/20, stratified on the outcome.** With one row per patient, a random split is already a patient-level split.
- I initially described this as a split "by patient and by time up to the index date". These are three different things: the patient-level split; building features only from data before the index date (which prevents leakage in the features); and a temporal split (train on earlier, test on later index dates), which is a separate validation I have not done yet.

## 6. Preprocessing
- I first thought standardization could be done before the split. That is leakage: means and standard deviations must be learned on the training set only, like the imputation medians. Both are inside a scikit-learn pipeline, which is fitted on the training set only and then applied to the test sets.

## 7. Models and metrics
- I first proposed Cox and random survival forest. With a binary outcome, the right comparison is **logistic regression versus gradient boosting**; Cox and RSF belong to the survival version of the task.
- Metrics: discrimination (AUROC with bootstrap 95% CIs, AUPRC), Brier score, and calibration (mean predicted vs observed rate, calibration curves), reported separately for the internal test set and for H3.

## 8. Reading the results
- **Model choice: logistic regression.** The two models are not meaningfully different and their confidence intervals overlap heavily. With no evidence that boosting is better, I prefer the simpler, more interpretable model.
- **H3:** internally the model is well calibrated (46% predicted vs 46.5% observed), but on H3 it predicts 41% against 31% observed: about 10 percentage points too high. The ranking still works reasonably well, so the main problem is the intercept. The model should not be used at H3 before recalibration on local outcome data.
- AUPRC is lower on H3 partly because the event rate is lower there; AUPRC depends on prevalence, so it is not comparable across hospitals, while AUROC is.

## 9. Follow-up: recalibration for H3
- The model is not retrained: I correct its H3 predictions. I need H3 patients with observed 12-month outcomes, so I split H3 in half: one half to estimate the correction, the other to check it. Checking on another hospital would be wrong, since the correction is specific to H3.
- Intercept recalibration brought the mean prediction from 41% to 31% (observed 31%) with AUROC unchanged. Re-estimating the slope as well made it worse on the check set: with about 140 patients, the extra parameter overfits. With little local data, intercept only.

## What I would do next
- Survival analysis with all patients, including the censored ones.
- Use all visits as prediction times, with a patient-level split; add a temporal validation and subgroup results (sex, age).
- Check whether the NT-proBNP missing indicator behaves the same way in each hospital.
