# Decision log

## 0. Reading BEHRT first
BEHRT (Li et al., 2020) treats diagnoses as words, visits as sentences and the patient history as a document, with four embeddings (disease, position, age, visit segment) and BERT-style masked pre-training. What I would want before trusting it clinically: external validation, calibration and a simple baseline. Its 0.95 AUROC is averaged per patient over 301 diseases, so it is dominated by easy negatives, and only patients with at least one future diagnosis were included.

## 1. Turning lab values into tokens
- Units first: H2 creatinine converted to mg/dL.
- Then quantile bins (5 per lab), so the vocabulary stays small. The price is lost precision. Alternatives: clinical thresholds agreed with cardiologists, or a lab-type token plus the numeric value projected into an embedding.
- **Bins computed on training patients only**, and the same bins for every hospital; otherwise "high NT-proBNP" would mean something different at each site.
- A lab that was not measured simply has no token, so "not measured" enters the model naturally, with the same cross-hospital risk as the missing indicator in project 01.

## 2. Time
- BEHRT represents time only through age and order: two consecutive visits look the same whether they are 3 days or 8 months apart. In heart failure visit frequency can be a severity signal, so I added an embedding of the **days since the previous visit or event** (binned), plus 5-year age bands.
- Hospitalizations are tokens; one on the same day as the prediction is not included in the history, since it may be the outcome.

## 3. Pre-training
- Masked token prediction on the **full histories of training patients only**: self-supervised, no labels needed, and no test or H3 patient is ever seen.
- 15% of the clinical tokens masked.

## 4. Fine-tuning and target
- Same prediction time and (time, event) target as project 02, censored at 12 months; the Transformer is fine-tuned with a Cox partial-likelihood loss on its [CLS] representation, with early stopping on a validation set.

## 5. Was pre-training useful? (the question I first answered wrongly)
- I first proposed comparing with gradient boosting and regression. That tells whether the model beats baselines, not whether pre-training helped. Two experiments isolate it:
  - **Ablation:** the same model fine-tuned from random weights.
  - **Learning curve:** fine-tuning on 10%, 25%, 50% and 100% of the labels; pre-training usually helps most when labels are few.
- Plus H3 as an unseen hospital, and the comparison with Cox on hand-crafted features as the benchmark the whole approach has to beat.

## 6. Explaining predictions
- I first said attention weights could be used with LIME/SHAP and that RAG or LLMs could explain the model. Both are wrong: LIME and SHAP are model-agnostic and do not use attention, and RAG is not an explainability method for a risk model.
- Attention shows associations, not causes, and across layers and heads over mixed embeddings it is not a faithful explanation. Better: attribution methods, or remove an event and show how the risk changes ("without this admission the risk would drop from 40% to 28%"), which is also a contrastive explanation. Then check that explanations are faithful before showing them to clinicians.
