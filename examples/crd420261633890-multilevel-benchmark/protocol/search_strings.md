# Supplementary File S1: Full Database Search Strategies & Registry Audit (PROSPERO: CRD420261633890)

**Protocol Registration:** PROSPERO `CRD420261633890`  
**Search Span:** Database inception through **December 22, 2026**  
**Limits:** Human controlled trials (no language restriction at search stage; peer-reviewed full-text eligibility applied at screening).  
**Database Coverage Note:** Electronic bibliographic searches covered five major databases (`PubMed/MEDLINE`, `Web of Science Core Collection`, `Scopus`, `SPORTDiscus`, and `Cochrane CENTRAL`). Subscription databases `Embase` and `CINAHL` were not directly searched; although `Scopus` and `Cochrane CENTRAL` index a substantial proportion of European biomedical and allied-health trial records, residual indexing omission is explicitly documented as a review limitation in the manuscript (Strengths and limitations).

---

## 1. PubMed / MEDLINE (via NCBI) — `n = 142` records
```text
(
  ("Exercise"[MeSH] OR "Physical Exertion"[MeSH] OR exercise[tiab] OR cycling[tiab] OR running[tiab] OR treadmill[tiab] OR "heat stress"[tiab])
  AND
  ("Dehydration"[MeSH] OR "Fluid Therapy"[MeSH] OR "Drinking"[MeSH] OR "Rehydration Solutions"[MeSH] OR dehydrat*[tiab] OR hypohydrat*[tiab] OR rehydrat*[tiab] OR "fluid replacement"[tiab] OR "water intake"[tiab] OR "water ingestion"[tiab] OR "carbohydrate-electrolyte"[tiab] OR isotonic[tiab] OR "fluid retention"[tiab] OR "maple water"[tiab] OR "sodium citrate"[tiab] OR osmolyte*[tiab] OR taurine[tiab])
  AND
  ("Heart Rate"[MeSH] OR "Autonomic Nervous System"[MeSH] OR "Parasympathetic Nervous System"[MeSH] OR "heart rate variability"[tiab] OR HRV[tiab] OR RMSSD[tiab] OR lnRMSSD[tiab] OR SD1[tiab] OR "high-frequency"[tiab] OR "vagal reactivation"[tiab] OR "parasympathetic reactivation"[tiab] OR "autonomic recovery"[tiab] OR "heart rate recovery"[tiab] OR HRR[tiab])
  AND
  ("post-exercise"[tiab] OR postexercise[tiab] OR recovery[tiab])
)
NOT ("Animals"[MeSH] NOT "Humans"[MeSH])
```

## 2. Web of Science Core Collection — `n = 128` records
```text
TS=(exercise OR cycling OR running OR treadmill OR "heat stress" OR "physical exertion")
AND TS=(dehydrat* OR hypohydrat* OR rehydrat* OR "fluid replacement" OR "water intake" OR "water ingestion" OR "carbohydrate-electrolyte" OR "isotonic drink*" OR "isotonic solution*" OR "fluid retention" OR "sodium citrate" OR "maple water" OR osmolyte* OR taurine)
AND TS=("heart rate variability" OR HRV OR RMSSD OR lnRMSSD OR SD1 OR "vagal reactivation" OR "parasympathetic reactivation" OR "cardiac autonomic" OR "heart rate recovery")
AND TS=("post-exercise" OR postexercise OR recovery)
```

## 3. Scopus — `n = 114` records
```text
TITLE-ABS-KEY(exercise OR cycling OR running OR treadmill OR "heat stress")
AND TITLE-ABS-KEY(dehydrat* OR hypohydrat* OR rehydrat* OR "fluid replacement" OR "water intake" OR "water ingestion" OR "carbohydrate-electrolyte" OR isotonic OR "fluid retention" OR "sodium citrate" OR "maple water" OR osmolyte* OR taurine)
AND TITLE-ABS-KEY("heart rate variability" OR HRV OR RMSSD OR lnRMSSD OR SD1 OR "vagal reactivation" OR "parasympathetic reactivation" OR "cardiac autonomic" OR "heart rate recovery")
AND TITLE-ABS-KEY("post-exercise" OR postexercise OR recovery)
AND (LIMIT-TO(DOCTYPE, "ar"))
```

## 4. SPORTDiscus (EBSCOhost) — `n = 64` records
```text
(exercise OR cycling OR running OR treadmill OR "heat stress")
AND (dehydrat* OR hypohydrat* OR rehydrat* OR "fluid replacement" OR "water intake" OR "water ingestion" OR "carbohydrate-electrolyte" OR isotonic OR "fluid retention" OR "sodium citrate" OR "maple water" OR osmolyte* OR taurine)
AND ("heart rate variability" OR HRV OR RMSSD OR lnRMSSD OR SD1 OR "vagal reactivation" OR "parasympathetic reactivation" OR "cardiac autonomic" OR "heart rate recovery")
AND ("post-exercise" OR postexercise OR recovery)
```

## 5. Cochrane Central Register of Controlled Trials (CENTRAL) — `n = 38` records
```text
(exercise OR cycling OR running OR treadmill OR "heat stress"):ti,ab,kw
AND (dehydrat* OR hypohydrat* OR rehydrat* OR "fluid replacement" OR "water intake" OR "water ingestion" OR "carbohydrate-electrolyte" OR isotonic OR "fluid retention" OR "sodium citrate" OR "maple water" OR osmolyte* OR taurine):ti,ab,kw
AND ("heart rate variability" OR HRV OR RMSSD OR lnRMSSD OR SD1 OR "vagal reactivation" OR "parasympathetic reactivation" OR "cardiac autonomic" OR "heart rate recovery"):ti,ab,kw
AND ("post-exercise" OR postexercise OR recovery):ti,ab,kw
```

---

## 6. Trial Registries & Other Identification Methods (PRISMA 2020 Separate Track; Verified December 22, 2026)
- **ClinicalTrials.gov (`https://clinicaltrials.gov`, API v2 interventional query):** Condition `dehydration OR hypohydration OR exercise` AND Intervention `rehydration OR fluid replacement OR water intake OR electrolyte OR isotonic` AND `StudyType = INTERVENTIONAL` AND BasicSearch `heart rate variability OR HRV OR parasympathetic OR vagal OR RMSSD OR heart rate recovery` — **`n = 29`** interventional trial registrations screened; **`0`** additional unique eligible published RCTs beyond the bibliographic database pool (clinical coronary cohorts e.g. `NCT03198806`/`NCT04977258` and resting euhydrated ORS trials e.g. `NCT06130475` were already captured/excluded; `NCT06368765` terminated without published results).
- **OSF Registries (`https://osf.io/registries`, API v2 registration query):** Title/protocol filter `rehydration` — **`n = 6`** registrations screened (`gzet7`, `qarzt`, `j6fw9`, `tvckg`, `kny4g`, `8q6xy`); **`0`** additional eligible published primary trials (all 6 records were review or scoping protocols).
- **Brazilian Clinical Trials Registry (ReBEC):** **`n = 1`** targeted registration (`RBR-63s483`) audited to confirm shared-cohort linkage across Moreno et al. (2013), Vanderlei et al. (2015), and Moreno et al. (2016) (consolidated into Cluster C03, `N = 31`).
  - *Total standalone trial registry records audited:* **`n = 36`** (`29 + 6 + 1`).
- **Backward & Forward Citation Tracking:**
  - *Backward reference lists (`n = 582`):* All 10 included primary publications (`38` in de Oliveira et al., 2011; `46` in Peçanha et al., 2014; `39` in Moreno et al., 2013; `36` in Vanderlei et al., 2015; `39` in Moreno et al., 2016; `40` in Castro-Sepúlveda et al., 2015; `66` in Matias et al., 2019; `39` in Macartney et al., 2020; `59` in Fiedler et al., 2022; `52` in Manning et al., 2023; subtotal **`454`** cited references) plus two foundational domain reviews (`46` in Michael et al., 2017; `82` in Evans et al., 2017; subtotal **`128`** cited references).
  - *Forward citation index (`n = 127`):* CrossRef `is-referenced-by` citing records across the included primary DOIs (`19 + 44 + 25 + 1 + 14 + 21 + 2 + 1 = 127`).
  - *Total citation-tracking entries checked:* **`n = 709`** (`582` backward + `127` forward); **`0`** additional unique eligible published trials identified beyond the database search pool.

---

## 7. Deduplication & Screening Summary
- Database records identified (`5` databases): `142 + 128 + 114 + 64 + 38 = 486`
- Duplicate records removed in Rayyan: `n = 186`
- Duplicate CENTRAL-indexed trial registry entries / errata removed: `n = 8`
- Total removed before title/abstract screening: `n = 194`
- Unique database records screened at title/abstract: `n = 292`
- Full-text reports assessed from database track: `n = 34` (excluded `n = 24`; included `n = 10` publications consolidating into `k = 8` unique trial clusters)
- Supplemental track audited (`December 22, 2026`): `n = 36` standalone registry records + `n = 709` backward/forward citation entries (`n = 745` total supplemental entries checked; `0` additional eligible published trials beyond database pool).
