# Decision log

## 1. Preprocessing without pooling data
- My first answer was that each hospital should impute and standardize on its own. That is wrong for a shared model: with local means and standard deviations, the same creatinine value becomes a different number at each site, so a single coefficient for "standardized creatinine" means something different everywhere, and the weights the server averages are no longer comparable.
- The fix is **federated statistics**: each hospital sends only aggregates (count, sum, sum of squares), the server computes the global mean and standard deviation and sends them back, and every hospital applies the same transformation. Medians are harder to compute this way, so I impute with the global mean and keep the missing indicator.
- **Before training: harmonization.** Same units (H2's creatinine in µmol/L would have broken everything), same definitions and codes (the reason for a common data model like OMOP), the same feature code at every site, and data quality checks.

## 2. Weights in FedAvg
- I first said H3 should get a smaller weight. FedAvg already does that, since it weights by number of patients, and that is exactly the problem: H3 is small and different (fewer events), so the global model is dominated by H1 and H2.
- Alternatives go the other way: more equal weights between hospitals, FedProx to limit how far each hospital drifts from the global model in its local steps, or personalization (a shared model plus a small local adjustment).

## 3. Evaluation without moving data
- The **final global model** is evaluated on each hospital's **local test set**, never on data used in training, and not the locally updated model.
- Each hospital computes metrics locally and sends only aggregates: AUROC, number of patients and events, mean predicted risk, observed rate (and counts per risk group to rebuild a pooled calibration curve). AUROCs from different hospitals cannot be combined into an exact global AUROC, so they are reported per hospital.

## 4. Which scenario is best for H3
- Clarified: "best" has two answers. A local model trained on few patients should discriminate worse but be calibrated to H3; centralized and federated models have more data but are dominated by H1 and H2, so they overestimate risk at H3.
- The simple correction: keep the shared weights and re-estimate only the **intercept** on H3's own data, as in the recalibration of project 01. In federated learning this is personalization.

## 5. Reading the results
- FedAvg converged to almost the same weights as the centralized model: for a convex model, privacy costs no accuracy here.
- My expectation that the local H3 model would discriminate worse was not confirmed, but H3's test set has 57 patients and an AUROC interval of about 0.46–0.78: the models cannot be told apart, and I should say so rather than force a conclusion.
- Calibration is where they differ: the shared model overestimates H3 by about 10 points and underestimates H2 by about 3. Equal weights only shift the compromise. The local intercept fixes H3 calibration without changing the ranking.
