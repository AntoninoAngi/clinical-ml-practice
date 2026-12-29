"""Generate a synthetic heart-failure dataset: patients.csv, visits.csv, events.csv.

Deterministic (fixed seed): running it again reproduces the same files.
The data include two deliberate real-world issues: H2 records creatinine in umol/L,
and NT-proBNP is missing not at random (measured more often in sicker patients).
"""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 3000
SITES = ["H1", "H2", "H3"]
START = pd.Timestamp("2018-01-01")
END = pd.Timestamp("2024-12-31")

# --- Patients ---
site = rng.choice(SITES, size=N, p=[0.5, 0.35, 0.15])
age_at_entry = np.clip(rng.normal(70, 11, N), 30, 98)
sex = rng.choice(["F", "M"], size=N, p=[0.42, 0.58])
diabetes = rng.binomial(1, 0.32, N)
entry = START + pd.to_timedelta(rng.integers(0, 365 * 5, N), unit="D")
birth = entry - pd.to_timedelta((age_at_entry * 365.25).astype(int), unit="D")
patients = pd.DataFrame({
    "patient_id": [f"P{i:05d}" for i in range(N)],
    "site": site,
    "sex": sex,
    "birth_date": birth.date,
    "diabetes": diabetes,
    "first_hf_diagnosis": entry.date,
})

# Latent risk per patient (age, diabetes, hospital)
site_effect = pd.Series({"H1": 0.0, "H2": 0.3, "H3": -0.4})[site].to_numpy()
latent = 0.04 * (age_at_entry - 70) + 0.4 * diabetes + site_effect + rng.normal(0, 0.6, N)

# --- Visits and labs ---
rows = []
for i in range(N):
    n_vis = rng.poisson(6) + 1
    days = np.sort(rng.integers(0, 365 * 6, n_vis))
    trend = rng.normal(0.0004, 0.0004)  # worsening over time
    for d in days:
        vdate = entry[i] + pd.Timedelta(days=int(d))
        if vdate > END:
            continue
        sev = latent[i] + trend * d
        ntprobnp = float(np.exp(7 + 0.8 * sev + rng.normal(0, 0.4)))
        creat = float(np.clip(1.0 + 0.25 * sev + rng.normal(0, 0.2), 0.4, 6))
        sbp = float(np.clip(130 - 6 * sev + rng.normal(0, 12), 80, 200))
        lvef = float(np.clip(40 - 6 * sev + rng.normal(0, 6), 10, 70))
        # H2 records creatinine in umol/L (unit issue to discover)
        if site[i] == "H2":
            creat = creat * 88.4
        # Missing not at random: NT-proBNP measured more often in sicker patients
        if rng.random() > 1 / (1 + np.exp(-(sev + 0.3))):
            ntprobnp = np.nan
        if rng.random() < 0.15:
            lvef = np.nan
        rows.append([f"P{i:05d}", vdate.date(), round(ntprobnp, 0) if ntprobnp == ntprobnp else np.nan,
                     round(creat, 2), round(sbp, 0), round(lvef, 0) if lvef == lvef else np.nan])
visits = pd.DataFrame(rows, columns=["patient_id", "visit_date", "nt_probnp_pg_ml",
                                     "creatinine", "sbp_mmhg", "lvef_pct"])

# --- Events (HF hospitalizations, death) and end of follow-up ---
ev_rows, fu_rows = [], []
for i in range(N):
    pid = f"P{i:05d}"
    t = entry[i]
    rate_hosp = 0.25 * np.exp(0.7 * latent[i]) / 365
    rate_death = 0.08 * np.exp(0.9 * latent[i]) / 365
    death = t + pd.Timedelta(days=int(rng.exponential(1 / rate_death)))
    cens = t + pd.Timedelta(days=int(rng.integers(200, 365 * 7)))
    end_fu = min(death, cens, END)
    cur = t
    while True:
        cur = cur + pd.Timedelta(days=int(rng.exponential(1 / rate_hosp)) + 1)
        if cur >= end_fu:
            break
        ev_rows.append([pid, cur.date(), "hf_hospitalization"])
    if death <= min(cens, END):
        ev_rows.append([pid, death.date(), "death"])
    fu_rows.append([pid, end_fu.date()])
events = pd.DataFrame(ev_rows, columns=["patient_id", "event_date", "event_type"])
followup = pd.DataFrame(fu_rows, columns=["patient_id", "last_followup_date"])
patients = patients.merge(followup, on="patient_id")

# No visits after the end of follow-up
visits = visits.merge(followup, on="patient_id")
visits = visits[pd.to_datetime(visits.visit_date) <= pd.to_datetime(visits.last_followup_date)]
visits = visits.drop(columns="last_followup_date")

OUT = Path(__file__).parent
patients.to_csv(OUT / "patients.csv", index=False)
visits.to_csv(OUT / "visits.csv", index=False)
events.to_csv(OUT / "events.csv", index=False)
print(len(patients), len(visits), len(events))
print(events.event_type.value_counts())
