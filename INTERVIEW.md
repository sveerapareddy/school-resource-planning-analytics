# Explaining the school resource planner

## A one-minute explanation

“Through my work in education and public welfare, I became interested in how administrators plan when enrollment changes. This prototype starts with public government-school totals for Andhra Pradesh and India. It compares four forecasting rules using past years in order. In Andhra Pradesh, the simplest rule performed best on average but still missed the held-out year by over 400,000 learners. That led to a second question. How would the budget behave under different assumptions? The simulator shows where the next whole classroom or teacher changes what a budget can cover. Its local inputs are hypothetical. I used AI assistance for research, software development, testing and writing.”

Use your own words. Describe only work you can demonstrate. Explain what the source measures, where the assumptions enter and which results you have independently checked.

## Demonstrate the key result by hand

Choose Andhra Pradesh, 2027–28 and Expected. Keep the example cohort at 1,000. A lakh means 100,000 rupees.

1. **Rooms.** Divide 1,000 by 35 and round up to 29. There are 25 funded rooms, so four extra rooms cost ₹720,000.
2. **Teachers.** Divide 1,000 by 30 and round up to 34. Seven additional teacher-years cost ₹3,360,000.
3. **Materials.** Five books at ₹120 plus one kit at ₹400 cost ₹1,000 per learner. For the cohort that is ₹1,000,000.
4. **Total.** Full cost is ₹5,080,000, or ₹50.80 lakh. With ₹45 lakh available, the shortfall is ₹5.80 lakh.

Now explain the unused money. At 980 learners, 28 rooms are exactly full. Spending is ₹44 lakh. One more learner requires a new room and another set of materials, costing an additional ₹181,000. The ₹100,000 balance falls short. Change the budget to ₹46 lakh. Now teaching capacity limits the plan to 990.

## Questions to practise

**Why use SQL with such a small table?**

SQLite makes the key and calculation rules inspectable. The view partitions rows by geography before comparing consecutive years. Without that partition, the last state observation could be treated as the prior value for India.

**Why avoid a random train-test split?**

A random split could let a later observation influence an earlier forecast. Each rolling test uses only preceding years. The final year stays out of model selection. After evaluation, all ten years inform the planning paths.

**What do the error measures tell you?**

MAE is an average miss in learners. RMSE penalizes big misses more. sMAPE expresses the miss relative to the average size of the forecast and actual count. A signed error is forecast minus actual. The state baseline missed high by 4,050,116 − 3,643,083 = 407,033 in 2024–25.

**What does smoothing do?**

The new level is halfway between this year's count and the previous smoothed level. Recent years carry more weight. The national series shows how the method with the lowest average validation error can perform worse than the baseline on the final observation.

**Why three scenarios?**

The annual spread is a transparent sensitivity assumption. For the state baseline, 1,000 × 1.03³ gives 1,093 after rounding. The high case has no assigned probability. A one-year score cannot validate this three-year path.

**What does the optimization guarantee?**

It finds the largest number of complete packages under the specified costs and capacities. A complete package requires a place, teaching capacity, books and a kit. Whole units create cost jumps. The code checks that one more learner would exceed the budget whenever demand remains.

**Would you recommend a staffing change?**

No. The enrollment series measures regional totals, the reporting method changed and the assumed staff and classroom counts are hypothetical. I would first verify current registrations, accessible rooms, location, approved costs and the needs of different grades. The model cannot select a school, student or employee.

## Self-check

Run [Study.ipynb](Study.ipynb) and predict coverage at ₹50 lakh before looking at the output. Explain why a ₹51 lakh cap covers all 1,000. Then switch to India and identify which part of the calculation changes while unit prices remain fixed.
