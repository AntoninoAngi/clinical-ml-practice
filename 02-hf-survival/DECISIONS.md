# Decision log

## 1. Why a survival model
In project 01 I excluded censored patients to get a simple, interpretable baseline first. But excluding them removes only non-events, so the event rate went from 32% to 44% and predicted risks were biased upwards. A survival model can use what we know about censored patients: nothing happened until the end of their follow-up.

## 2. The target
- Two columns instead of a 0/1 label: the **time** from the index date to the event, or to the end of follow-up if there is no event, and an **event** indicator (1 if it happened, 0 if censored).
- The event is the **first** of a heart-failure hospitalization or death.
- My three cases: an event at month 8 → time 8 months, event 1; followed for 3 years with no event → time 3 years, event 0 (then cut at 12 months, see below); follow-up ending at month 5 with no event → time 5 months, event 0, and the patient stays in the data.

## 3. Cutting follow-up at 12 months
- I cut at 12 months because the question is the 12-month risk: events after 12 months become censored at 12 months (administrative censoring).
- This also makes the proportional hazards assumption of Cox easier to hold than over five years. The price is that later follow-up is not used.

## 4. Models
- **Baseline: Cox**, the simplest. I first named gradient boosting as the baseline: that was backwards, the baseline is always the simplest model.
- Compared with a random survival forest and a gradient-boosted survival model.

## 5. Evaluation
- **Discrimination:** C-index (Harrell's; Uno's would be preferable with heavier censoring) and time-dependent AUC at 12 months.
- **Calibration at 12 months:** I first proposed ECE and calibration slope. A binary calibration error does not work here: for a patient censored at month 5 I don't know the 12-month outcome. Instead I group patients by predicted risk and compare the mean predicted 12-month risk with the risk observed by Kaplan–Meier, which accounts for censoring. Plus the Brier score at 12 months.
- Everything on the internal test set and on H3, never seen in training.

## 6. Reading the results
- **Cox chosen:** overlapping confidence intervals, so the simplest model wins.
- **Internally, calibration is now right** (40.0% predicted vs 40.2% observed): keeping censored patients removed the inflated event rate.
- **H3 is still overestimated** (34% vs 25%). Censoring and the difference between hospitals are separate problems. The survival model fixes the first; H3 still needs recalibration on local outcome data.
