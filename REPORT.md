# How much capacity can a fixed annual budget support?

**School resource planning and forecasting · Sravani Veerapareddy**

## Executive summary

In Andhra Pradesh, recorded government-school enrollment fell by **407,033** between 2023–24 and 2024–25. The number of government schools fell by **114**. The difference in relative movement warrants a local review of capacity and enrollment records. Statewide figures alone cannot establish why enrollment moved or which buildings are available.

A model that carried the previous year's enrollment forward produced the lowest average absolute error in five Andhra Pradesh validation years. It still overestimated 2024–25 by 407,033 learners. Given that miss, the practical question is how a plan behaves if projected demand is wrong.

In a hypothetical group of 1,000 learners, a ₹45 lakh cap funds **980 complete packages** in the central case. The budget leaves ₹1 lakh unused because the next learner crosses a classroom threshold. Treat the exercise as a way to identify which assumptions deserve verification before any funding discussion.

## Evidence and study design

The [Ministry of Education tables](DATA.md) supply 10 annual government-school observations per geography. The 26 district comparisons reconcile to the state totals. They offer too few years for local forecasting. India includes Andhra Pradesh, so the two histories are dependent.

| Series | 2015–16 | 2024–25 | Change over the period |
|---|---:|---:|---:|
| Andhra Pradesh enrollment | 4,118,992 | 3,643,083 | −11.55% |
| Andhra Pradesh schools | 44,907 | 44,886 | −0.05% |
| India enrollment | 145,610,248 | 121,589,911 | −16.50% |
| India schools | 1,104,796 | 1,013,322 | −8.28% |

The ratio of 3,643,083 learners to 44,886 Andhra Pradesh schools is 81.2 learners per institution. It says little about class sizes. Enrollment also rose to 4,696,207 in 2021–22 before falling. Reporting changed in 2022–23, so an endpoint comparison combines possible changes in counting with changes in enrollment. This descriptive exercise cannot identify causes.

## Out-of-time comparison

Training begins with 2015–16 through 2018–19. Predict 2019–20, add the observed year, and repeat through 2023–24. Each of five forecasts uses only earlier values. Four deliberately simple rules suit the short annual history.

- **Last value** carries the latest observed count forward.
- **Three-year mean** holds the mean of the three latest observations fixed.
- **Linear trend** fits ordinary least squares against the academic year index.
- **Exponential smoothing** starts at the first observation and gives each new count and the preceding smoothed level equal weight. Fixing the weight at 0.5 avoids tuning another parameter on five checks.

Choose the lowest validation mean absolute error (MAE) in each region. Root mean squared error (RMSE) gives large misses more influence. Symmetric mean absolute percentage error (sMAPE) averages the absolute error divided by the mean of the absolute actual and predicted values. Scores use unrounded predictions. Displayed counts round to the nearest learner.

| Reference | Method | MAE | RMSE | sMAPE | 2024–25 prediction | Signed error |
|---|---|---:|---:|---:|---:|---:|
| Andhra Pradesh | **Last value** | **289,051** | 347,544 | 6.68% | 4,050,116 | +407,033 |
| Andhra Pradesh | Three-year mean | 409,161 | 450,844 | 9.52% | 4,334,112 | +691,029 |
| Andhra Pradesh | Linear trend | 436,086 | 464,398 | 10.11% | 4,443,871 | +800,788 |
| Andhra Pradesh | Exponential smoothing | 349,219 | 390,304 | 8.10% | 4,213,848 | +570,765 |
| India | Last value | 5,648,185 | 6,492,306 | 4.15% | 127,490,199 | +5,900,288 |
| India | Three-year mean | 5,678,349 | 7,143,480 | 4.21% | 135,645,199 | +14,055,288 |
| India | Linear trend | 7,966,078 | 9,162,818 | 6.02% | 130,931,300 | +9,341,389 |
| India | **Exponential smoothing** | **5,492,288** | 6,477,100 | 4.07% | 132,433,283 | +10,843,372 |

The final two columns refer to a separate one-year check excluded from selection. Positive error means forecast minus observed is positive. India provides a cautionary example. Smoothing won on validation MAE, yet the last value performed better in the held-out year. A single year cannot establish model superiority.

Refitting on all ten observations gives constant selected paths of 3,643,083 for Andhra Pradesh and approximately 127,011,597 for India at each horizon from 2025–26 through 2027–28. Flat paths follow from these methods. They provide no evidence of permanent stability. This is a retrospective exercise fixed at the 2024–25 cutoff. No newer observations enter the comparison. The one-year evaluation cannot establish three-year accuracy.

## From regional counts to a planning exercise

At horizon *h*, scale a hypothetical baseline of 1,000 by projected regional enrollment divided by its 2024–25 count. Multiply this by 0.97 raised to *h* in the conservative case or 1.03 raised to *h* for high growth. Round once to a whole learner, with half units rounded up. Expected is a central scenario label. The spread is illustrative and carries no probability guarantee.

The annual budget counts incremental expenditure only. Assume 25 rooms and 27 teachers already funded, with 35 learners per room, 30 per teacher, five textbooks per learner and one materials kit. Each extra classroom-year costs ₹180,000 and each extra teacher-year ₹480,000. A book costs ₹120 and a kit ₹400. These rates are invented for the exercise. One lakh equals ₹100,000.

For demand D, maximize whole learners n receiving the complete package. Let r and t be nonnegative integer additions of rooms and teachers. The default constraints are

- 0 ≤ n ≤ D
- n ≤ 35 × (25 + r)
- n ≤ 30 × (27 + t)
- 1,000n + 180,000r + 480,000t ≤ 4,500,000

SciPy solves the integer program. At the optimal count, use the minimum whole capacity required. An independent check verifies affordability and, when demand remains, proves that the minimum cost for one more learner exceeds the cap. This works because each additional resource has a positive cost and total required expenditure never falls as demand increases.

### Andhra Pradesh reference · 2027–28 · ₹45 lakh cap

| Scenario | Demand | Extra rooms / teachers for full demand | Books / kits for full demand | Full cost in lakh | Covered | Uncovered | Spend in lakh | Gap in lakh |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Conservative | 913 | 2 / 4 | 4,565 / 913 | 31.93 | 913 | 0 | 31.93 | 0 |
| Expected | 1,000 | 4 / 7 | 5,000 / 1,000 | 50.80 | 980 | 20 | 44.00 | 5.80 |
| High growth | 1,093 | 7 / 10 | 5,465 / 1,093 | 71.53 | 980 | 113 | 44.00 | 26.53 |

At 980 learners, 28 rooms are full. Adding one learner requires another classroom-year and ₹1,000 in materials, raising cost to ₹45.81 lakh. At 991, the next teaching position becomes necessary. This explains why the ₹1 lakh balance cannot buy another complete package and why a small budget increase may have no effect.

## Recommendations and limits

1. **Reconcile local counts first.** Check whether recent movements reflect coverage, reporting or actual enrollment changes. Compare current aggregate registrations and usable rooms by location before relying on a state trend.
2. **Check the thresholds.** Verify approved capacities and unit rates, then test the next feasible step and the cost of full coverage. Record any changes alongside the downloaded report.
3. **Evaluate feasibility separately.** Pooled resources ignore travel, accessibility, grade and subject needs, condition, lead times, existing payroll, inflation and geographic equity. The model cannot assign learners, target employees or recommend closures.
4. **Revisit the forecast.** More years collected under the newer reporting method would support separate multi-year evaluation. Retain the simple baseline and update errors before reconsidering the chosen rule.

[Reproduce the analysis](Study.ipynb) · [Source register](DATA.md) · [Calculation code](budget.py)

AI assistance supported research, extraction, software development, testing and writing. Figures derive from the cited public tables and reproducible hypothetical calculations. This independent portfolio exercise has no government endorsement.
