# Decision log

## 0. Three different "times"
I kept merging three ideas into "split by patient and by time". They are different, and each is needed:
- **Features as of the visit:** each row uses only that patient's past up to that visit. Prevents leakage in the features.
- **Patient-level split:** all visits of a patient are on one side only. Prevents the model from recognizing individuals.
- **Temporal split:** train before a calendar date, test after. Does not prevent leakage: it measures whether the model holds up over time.

## 1. Several rows per patient
- If visits are split at random, the same patient appears in training and test. Their age, sex and baseline values are almost identical across visits, and visits a month apart often share the same outcome. The model can recognize the person instead of learning the risk, and the metrics come out too optimistic. So I split by group: each patient entirely in training or in test.

## 2. Confidence intervals
- I bootstrap patients, taking all their visits, not single visits. Visits of the same patient are not independent; resampling them pretends there is more information than there is, and the intervals come out too narrow. In the results they were about 40% narrower.

## 3. Temporal validation
- At first I described the as-of features instead. Temporal validation uses a calendar cutoff: train on earlier visits, test on later ones. It shows whether the model holds when things change over time (new drugs, guidelines, coding), which is how it would be used: trained on the past, used on the future.
- Training visits must have their 12-month window closed before the cutoff; otherwise I would use outcomes that were not yet known at that time. Hence training up to July 2021 and testing from July 2022.

## 4. Subgroups
- Sex and age first. I added clinical subgroups: reduced vs preserved ejection fraction (almost two different diseases), diabetes, NT-proBNP measured or missing.
- For each subgroup I look at discrimination and calibration with confidence intervals. The key question is whether the model is systematically wrong for a group, for example overestimating risk in women: that is where fairness problems start.
- Ethnicity can matter, especially across distant hospitals. Which subgroups to check should come from stakeholder elicitation with clinicians and patients, and the data must contain them; here they don't.

## 5. Reading the results
- The naive row split barely changed the C-index here: few visits per patient and a linear model. The rule still holds, because the size of the effect cannot be known in advance.
- The temporal test shows lower discrimination and about 5 points of overestimation: monitoring and periodic recalibration are needed.
- Calibration holds across subgroups. Discrimination is lower when NT-proBNP is missing, which clinicians should know.
