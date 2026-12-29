# Data register and source audit

The two CSVs contain selected public counts. No student records, staff identifiers, government logins or private files enter the analysis. The resource simulator uses invented prices, capacity and service ratios.

## Primary source

India's Ministry of Education published an [annexure to Lok Sabha unstarred question 1405, 9 February 2026](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf) on declining enrollment in government schools. This single publication provides comparable geographic labels for institution counts and enrollment. India includes Andhra Pradesh. Adding these series would double count the state.

The extraction uses the following PDF page numbers. Select the India and Andhra Pradesh rows on pages 1–7 and all 26 district entries on page 8. The publisher retains rights to its documents. These extracts attribute the numerical facts to the ministry. No official endorsement is implied.

| Pages | Fields | Years covered |
|---|---|---|
| [1](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf#page=1) and [2](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf#page=2) | Government schools | 2015–16 through 2019–20, then 2020–21 through 2024–25 |
| [3](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf#page=3) and [4](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf#page=4) | Girls, boys and total | 2015–16 and 2016–17, then 2017–18 and 2018–19 |
| [5](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf#page=5) and [6](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf#page=6) | Girls, boys and total | 2019–20 and 2020–21, then 2021–22 and 2022–23 |
| [7](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf#page=7) | Girls, boys and total | 2023–24 and 2024–25 |
| [8](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf#page=8) | Andhra Pradesh district totals | 2023–24 and 2024–25 |

## Reconstruct the inputs

1. Read the individual year headings. An enrollment table caption starts at 2014–15, while the first data columns start at 2015–16. Keep the ten years shared by both measures.
2. Transcribe the **regional count of schools** and the corresponding enrollment subtotals by region and academic year into [government_schools.csv](government_schools.csv), one row per region and year. Use plain integer digits. Include the published total independently of the component counts.
3. Transcribe district labels as printed, including Asr and Ntr, and both yearly totals into [ap_districts.csv](ap_districts.csv). Exclude any totals row. Save both files as UTF-8 with LF endings.
4. Run `python planning.py` then `python -m unittest discover -v`. Review a diff against the pinned snapshot before adopting any change. New years require a revised year grid, page map, cutoff, validation schedule and app labels.

The PDF selection is a manual extraction step. Subsequent processing runs offline. [planning.py](planning.py) trims whitespace, normalizes comma-grouped integers and rejects missing cells, invalid values, duplicates, gaps, incorrect page references and impossible state totals. It verifies that girls plus boys equal each published total. The districts sum to 4,050,116 and 3,643,083 in consecutive years. These checks cannot detect every transcription error, such as swapped district labels. The app compares source file SHA-256 digests with those recorded in [results.json](results.json).

| File | SHA-256 |
|---|---|
| government_schools.csv | `5ad99a21345f27b819a0768d4aeeb3bf4188f98b3ea8d12701d1bc137533a513` |
| ap_districts.csv | `4aaec0718ab6fdce70436510a01e39a4c67e3dcf7790985437d8a8e50358ee99` |

## Dictionary

| Table or output | Fields | Definition |
|---|---|---|
| annual | region, year | Geography and academic year in YYYY-YY format, joint key |
| annual | schools | Government institutions counted, irrespective of size |
| annual | girls, boys, enrollment | Government school enrollment counts, using the source's two published categories and total |
| annual | school_page, enrollment_page | PDF page numbers for each measure |
| district | district, 2023-24, 2024-25 | District label as key and two annual enrollment totals |
| history | learners_per_school | Enrollment divided by institution count |
| history | growth, school_growth | Fractional annual changes in enrollment and schools. The first year has no prior value |
| history | enrollment_index, school_index | Relative level with 2015–16 equal to 100 within each region |
| district_changes | change, growth | Later count minus earlier count, and that difference divided by the earlier count |
| scores | mae, rmse, smape | One-year validation errors in learners, learners and fractional units respectively |
| scores | holdout_prediction, holdout_error | Forecast and forecast minus observed enrollment for 2024–25 |
| resource CSV | required_*, funded_* | Quantities and costs at full demand and affordable coverage. New rooms and teachers are incremental units |
| resource CSV | uncovered, unspent_inr, shortfall_inr | Demand less coverage, cap less spending, and any positive excess of full cost over cap |

## Comparability warning

The Ministry's [2024–25 annual report, PDF page 35](https://www.education.gov.in/sites/upload_files/mhrd/files/document-reports/MoE_AR_En.pdf#page=35) describes a shift in UDISE+ from school-level enrollment totals through 2021–22 to student-level reporting from 2022–23. This project uses only published totals. Movements across that boundary can include measurement changes. Earlier collections may also differ. These are enrollment stocks. They do not identify dropouts, school transfers, attendance, classroom condition or usable capacity. Only two years of district data are available in this extract.
