# A small BEHRT-style foundation model on patient histories

Inspired by BEHRT (Li et al., Scientific Reports 2020), which treats a patient's history like a document and pre-trains a Transformer with masked tokens. The question here: **does a pre-trained sequence model beat a simple Cox model on hand-crafted features, and did pre-training actually help?**

Same data, prediction time and (time, event) target as [project 02](../02-hf-survival/). Data are synthetic (`data/generate_data.py`). Analysis in `analysis.ipynb` (CPU, a few minutes); reasoning in [`DECISIONS.md`](DECISIONS.md).

## Main choices
- **Tokens:** each lab value becomes a quantile bin (5 per lab, e.g. `BNP_4`), with bins computed on training patients only and shared across hospitals; hospitalizations are `HOSP` tokens; sex and diabetes are static tokens after `[CLS]`. A lab that was not measured has no token. Vocabulary: 28 tokens.
- **Embeddings:** token + position + 5-year age band + visit segment (as in BEHRT) + **days since the previous visit or event**, because BEHRT cannot tell visits 3 days apart from visits 8 months apart.
- **Model:** a small Transformer encoder (2 layers, 4 heads, 64 dimensions), far smaller than BEHRT (6 layers, 12 heads, 288 dimensions), to run on CPU.
- **Pre-training:** masked token prediction (15% of clinical tokens) on the full histories of training patients only. No test or H3 patient is seen.
- **Fine-tuning:** Cox partial-likelihood loss on the `[CLS]` representation, early stopping on a validation set (15% of training).
- **Split:** H3 held out as an unseen hospital; H1 and H2 split 80/20 (1,468 training, 260 validation, 433 test patients; 406 at H3).
- **Experiments:** pre-trained vs from scratch (ablation), learning curve with 10–100% of the training labels (3 seeds each), Cox on hand-crafted features as the benchmark, 12-month calibration (Breslow baseline hazard vs Kaplan–Meier), and an ablation of the time-gap embedding.

## Results

**C-index, mean over 3 seeds**

| Labels used | Cox (features) internal / H3 | Transformer from scratch internal / H3 | Pre-trained Transformer internal / H3 |
|---|---|---|---|
| 10% | 0.580 / 0.595 | 0.539 / 0.551 | 0.592 / 0.598 |
| 25% | 0.596 / 0.619 | 0.538 / 0.579 | 0.591 / 0.596 |
| 50% | 0.606 / 0.640 | 0.558 / 0.600 | 0.596 / 0.604 |
| 100% | 0.612 / 0.645 | 0.556 / 0.604 | 0.602 / 0.616 |

![Learning curve](figures/learning_curve.png)

- **Pre-training clearly helps the Transformer:** at every amount of labels it beats the same model trained from scratch, by about 0.04–0.05 internally, and it is much more stable across seeds.
- **But it does not beat the simple Cox model.** Only with 10% of the labels is it level with Cox (0.592 vs 0.580, within the seed variability); with more labels Cox is better, especially at H3 (0.645 vs 0.616). With small data and a few strong, well-measured signals, hand-crafted features are hard to beat. This is the case for benchmarking first and scaling pre-training only where it pays off.
- **Calibration at 12 months:** both models are calibrated internally (Transformer 40.5%, Cox 40.2%, observed 40.2%) and both overestimate H3 (35% and 34% vs 25%). A foundation model does not remove the shift between hospitals; H3 still needs local recalibration.
- **The time-gap embedding made no difference** (C-index 0.605 without it vs 0.602 with it). In this synthetic data visit timing carries no signal by construction; in real heart-failure data visit frequency likely would. An embedding can only help if the signal exists.

## Limitations and next steps
- The pre-training corpus is tiny (1,468 patients) and the same patients are used for fine-tuning. The real promise of foundation models is pre-training on far more unlabeled patients than are labeled for any task; that is not tested here.
- Only four labs and hospitalizations: no diagnoses, medications or notes, which is where sequence models have the most to gain over hand-crafted features.
- Small model, no hyperparameter search, three seeds.
- Explanations: attention weights are not used as explanations; event removal ("without this admission the risk would drop from X to Y") would be the next step.
- Next: long histories and a comparison with a state-space model (project 06).

## How to run
```bash
python data/generate_data.py
jupyter notebook analysis.ipynb
```
