# CareGauge: Capacity, Supplies and Waste after the Pandemic

**10Alytics Global Hackathon 2026, Health Track. Analytical report for the regional health board.**

32 countries, 212 health system regions, 2018 Q1 to 2024 Q4. Worked example: Nigeria.

*Synthetic data: every performance, workforce and spending figure is simulated for the 10Alytics challenge. Country facts (WHO region, income group, EU and OECD membership, population) are real.*

## 1. Executive summary

**Key findings**

1. **The pandemic filled ICUs and broke emergency flow.** Average ICU occupancy rose from 69.4% before the pandemic to 79.1% in the acute phase. Emergency 4-hour performance fell from a pre-pandemic average of 77.7% to a low of 57.4% in 2022 Q2 and was still 66.3% in 2024 Q4. Nigeria had the second largest ICU rise of the 32 countries: +18.1 points.
2. **Only 6 of 32 countries have cleared their surgery backlog.** The average elective wait across all 32 countries (population-weighted) went from 9.9 weeks in 2019 to 17.3 weeks in 2021. In 2023 to 2024, 6 countries were within 10% of their pre-pandemic wait, 14 were partly recovered and 12 were not. Nigeria is partly recovered: 14.5 weeks against 11.4 before, a gap of 27.1%. The size of the original hit is the one factor clearly linked to the remaining gap (rank correlation +0.70).
3. **Staff burnout is the strongest workforce signal.** Burnout peaked at 73.5 (0 to 100) in 2022. Across 1,484 region-years, vacancies rise with burnout (r = 0.58, about 2.87 vacancy points per 10 burnout points). In our driver model, burnout is the most important factor for surgery waits.
4. **Hospitals hold capacity they could win back without new beds.** Kenya keeps patients 6.46 days against a typical 5.31 days for its income group; matching that would free 17.8% of its bed capacity, about 13,523 beds' worth. Nigeria's stays are already below its peers (5.16 against 5.31 days), but its 30-day readmissions run 0.58 points above them: 5.79 avoidable readmissions per 1,000 discharges. Stays in Japan, South Korea and China run far above their peers; part of that may be long-term care kept in hospital beds, so we report it but do not headline it as waste.
5. **Every bed-day avoided also cuts waste and carbon.** Using WHO's figure of 0.5 kg of hazardous waste per hospital bed per day (high-income countries) and a published 45 kg CO2e per bed-day (one US hospital study), each 1,000 bed-days avoided in a high-income system saves about 0.5 tonnes of hazardous waste and 45 tonnes of CO2e. No published per bed-day factors were found for lower-middle income countries such as Nigeria, so we do not estimate them. Separately, countries with more nurses (rank correlation -0.43) and more beds (-0.41), and a smaller ICU surge (+0.43), had fewer acute excess deaths. These are associations, not proof of cause.

**The models.** We built four models and four rule-based rankings (Section 4). A grouping model sorts the 32 countries into three pandemic profiles; Nigeria sits in "Hit hard, backlog still high". A driver model ranks burnout first for surgery waits and explains 24.6% of the variation in countries it had not seen. Within countries, each extra burnout point goes with 0.511 more weeks of wait, shrinking to 0.195 once the shared pandemic swing is removed. A recovery model and an efficiency model show that the size of the hit drives recovery, and that efficiency is not explained by the columns in this data.

**Headline recommendation for the board.** Win capacity back from what the system already has before buying more. Three levers come first: retain staff by bringing burnout back to its pre-pandemic level, bring lengths of stay toward peer hospitals, and cut avoidable emergency readmissions. For Nigeria the readmission lever is the largest: at peer level it would avoid about 19,138 readmissions and 98,656 bed-days a year. New beds and procurement should follow once these gains are measured.

## 2. Data and scope

The dataset follows 212 fictional regions in 32 countries every quarter from 2018 Q1 to 2024 Q4 (5,936 rows), with an annual staff survey (1,484 rows). Country figures are population-weighted averages of their regions. Phases come from the data's own `pandemic_phase` column: Pre-Pandemic 2018 Q1 to 2020 Q1, Acute 2020 Q2 to 2021 Q3, Recovery 2021 Q4 to 2022 Q4, Post-Pandemic 2023 Q1 to 2024 Q4.

The data has no stock, procurement, waste, energy or emissions columns. Supply, waste and environmental effects are therefore measured through the bed-day: one patient in one bed for one day. That is the unit that uses supplies, drugs, power and water. Outside factors per bed-day come from published sources listed in Section 5.

## 3. Detailed analysis

### 3.1 Capacity: the pandemic shock in acute care

**ICU occupancy.** Average ICU occupancy across the 32 countries rose from 69.4% (pre-pandemic) to 79.1% (acute phase). Every country rose. The largest rises were Egypt (+20.1 points), Nigeria (+18.1) and Ethiopia (+17.4). The smallest were China (+3.4), New Zealand (+3.2) and Australia (+0.3). Nigeria's ICUs went from 66.9% to 85.0% full and were back to 66.5% after the pandemic.

![ICU occupancy before and during the acute pandemic](charts/01_icu_pre_vs_acute.png)

**Emergency 4-hour performance.** Before the pandemic, 77.7% of emergency patients were seen within 4 hours on average. The lowest quarter was 2022 Q2 at 57.4%. The biggest single-quarter fall came earlier, in 2021 Q3, when performance dropped 6.5 points (70.2% to 63.7%). Performance had climbed back to 66.3% by 2024 Q4, still about 11 points below the pre-pandemic average. Nigeria's 4-hour rate went from 79.1% before to 69.1% after the pandemic, a 10.1 point drop.

**Respiratory illness.** The share of people with a recorded respiratory consultation averaged 8.57% before the pandemic, 10.16% in the acute phase, 9.06% in recovery and 8.55% after. It peaked at 10.63% in 2021 Q1. It first returned to its normal band (pre-pandemic mean plus one standard deviation, 8.72%) in 2023 Q1.

![Emergency 4-hour performance and respiratory illness by quarter](charts/02_ed_and_respiratory.png)

**Supply of capacity and excess deaths.** Countries with more nurses per 1,000 (rank correlation -0.43) and more beds per 1,000 (-0.41) had fewer excess deaths in the acute phase. Countries whose ICUs surged more had more excess deaths (+0.43). This links staff and bed supply to outcomes in a shock. It does not prove that adding nurses or beds would have saved those lives.

![Nurses, beds and ICU surge against acute excess deaths](charts/10_supply_vs_excess_deaths.png)

### 3.2 The elective backlog and who recovered

**2019 against 2021.** The population-weighted average elective wait across all 32 countries went from 9.9 weeks in 2019 to 17.3 weeks in 2021. The median country's wait rose by 86.1%. Eleven countries moved within 10 percentage points of that median: South Africa, Ethiopia, Brazil, Kenya, Uganda, Mexico, Spain, Switzerland, Austria, the United Kingdom and Egypt. The largest rises in weeks were France (+22.5), the Netherlands (+13.9) and South Africa (+13.7). The smallest were China (+2.5), Japan (+2.2) and New Zealand (+1.2). Nigeria went from 11.3 to 18.9 weeks (+67.0%).

![Elective wait change 2019 to 2021 by country](charts/03_elective_2019_2021.png)

**Nordics and Germany after 2021.** All five cut their waits sharply from 2021 Q1 to 2024 Q4: Germany 24.1 to 9.0 weeks, Denmark 17.1 to 9.2, Sweden 16.2 to 8.3, Norway 14.6 to 7.6 and Finland 13.3 to 8.4. Most of the fall happened by 2022 Q3; waits have been flat since.

**United Kingdom against 2019 and the EU.** The UK wait was 7.8 weeks in 2019, below the EU average of 9.4. It rose every year to 15.6 weeks in 2023 (7.8 weeks above 2019) and was 15.4 in 2024. EU members peaked at 22.9 weeks in 2021 and fell to 12.5 in 2024. Since 2023 the UK wait has been above the EU average.

![Nordics and Germany waits; UK against EU waits](charts/04_waits_nordic_uk.png)

**Who recovered.** Recovery gap % = (2023 to 2024 wait / pre-pandemic wait - 1) x 100. Six countries are Recovered (within 10%): Germany, Norway, Finland, Denmark, Sweden and New Zealand. Fourteen are Partly recovered (within 40%), including Nigeria at 27.1%. Twelve are Not recovered. The United Kingdom has the largest gap of all 32 at 95.4%.

![Recovery gap by country](charts/05_recovery_gap.png)

### 3.3 Procurement and health spending

**UK against the EU.** Across 2018 to 2024, the UK spent USD 4,758 per person a year against an EU member average of USD 5,029, a gap of -5.4%. The gap held every year, between -4.8% (2023) and -5.9% (2022). UK spending rose from USD 4,276 in 2018 to USD 5,276 in 2024; the EU average rose from USD 4,524 to USD 5,563.

![Health spending per person, UK against EU](charts/06_spending_uk_eu.png)

**Does spending buy shorter waits?** Between countries, more spending goes with shorter surgery waits (rank correlation -0.54) and fewer vacant posts (-0.60). Inside a country over time, once the pandemic swing shared by all countries is removed, the link between spending and waits disappears (-0.00). Spending level also shows no clear link to how far a country's wait has recovered (-0.11, p = 0.556). For a procurement board this means a higher budget describes which countries are richer; it does not by itself shorten a backlog.

**Supplies per bed-day.** A regular acute inpatient unit in a US hospital spent about USD 57 per bed-day on consumable supplies and equipment, drugs excluded (Prasad et al., 2021). This is the only published per bed-day supply figure we found, so it is applied to high-income countries only.

### 3.4 Supply availability: the workforce under strain

**Burnout by year.** The staff burnout index rose from 59.2 in 2018 to a peak of 73.5 in 2022, then fell to 69.0 in 2023 and 64.3 in 2024. Vacancy rates followed the same path: 8.4% in 2018, 14.5% in 2022, 10.1% in 2024.

**Vacancies against burnout.** Across all 1,484 region-years, regions with higher burnout have more vacant posts (r = 0.58). On average, 10 more burnout points go with 2.87 more vacancy points. Nigeria's regions sit in the lower-left of the cloud: Nigeria's 2024 vacancy rate was 6.9%, below the 32-country average of 8.3%.

![Burnout and vacancies by year; vacancy against burnout](charts/07_workforce.png)

**UK against the EU.** UK vacancies were above the EU average every year: 9.2% against 6.1% in 2018, 16.3% against 9.8% at the 2022 peak, 13.5% against 7.4% in 2024.

![Vacancies, UK against EU](charts/08_vacancy_uk_eu.png)

**UK burnout after 2022.** From 2022 to 2024, UK burnout fell 4.3 points. The other high-income countries fell 8.7 points on average. The UK had the smallest fall of the 19 high-income countries. In 2024 UK burnout was 9.6 points above its own 2018 to 2019 level, the largest rise of the 32 countries. Nigeria's 2024 burnout was 4.6 points above its pre-pandemic level (60.3 against 55.7).

### 3.5 Wastage: bed-days and readmissions

**Method.** Two signals, each measured against the median of the country's World Bank income group after the pandemic. (1) Stays longer than the peer median: if stays matched, the same beds would treat more patients. (2) Emergency readmissions within 30 days above the peer median: care delivered twice.

**Results.** Fifteen countries have stays above their peer median. Capacity freed is largest in South Korea (59.8%), Japan (56.1%), China (47.4%), Germany (19.3%) and France (19.1%). In beds' worth that is China 2,700,990, Japan 872,326, South Korea 359,892, Germany 115,853 and France 73,085. The total across the 32 countries is 4,278,479 beds' worth. Avoidable readmissions are highest in China (36.6 per 1,000 discharges), South Korea (20.0), Brazil (17.4) and Italy (15.3).

**Nigeria.** Average stay 5.16 days against a lower-middle-income median of 5.31: no stay excess. Readmissions 14.34% against 13.76%: 0.58 points above peers, 5.79 avoidable readmissions per 1,000 discharges (8th largest excess of 32).

![Capacity freed and avoidable readmissions](charts/09_waste_lens.png)

Caveat: some systems keep long-term and rehabilitation patients in hospital beds, which lengthens average stays for reasons other than waste. The figures are the most capacity that matching the peer could release, not a target.

### 3.6 Environmental impact

We convert avoidable bed-days into waste, energy, carbon and supplies with published per bed-day factors. Each factor is applied only to the income groups its source covers.

| Factor per bed-day | Value | Applied to | Source |
|---|---|---|---|
| Bed occupancy | 72% | High and upper-middle income | OECD Health at a Glance 2025 |
| Bed occupancy | 42.14% | Lower-middle and low income | Aloh et al. 2020, Southeast Nigeria teaching hospitals |
| Hazardous waste | 0.5 kg | High income | WHO health-care waste fact sheet 2024 |
| Hazardous waste | 0.2 kg | Low income | WHO health-care waste fact sheet 2024 |
| Energy | 73.9 kWh | High income | Prasad et al. 2021, one US hospital |
| Carbon | 45 kg CO2e | High income | Prasad et al. 2021, one US hospital |
| Supplies and equipment | USD 57 | High income | Prasad et al. 2021, one US hospital |

**High-income countries with stays above their peer median (9 countries).** Bed-days avoided a year = beds' worth freed x 72% occupancy x 365. Together that is 389.12 million bed-days a year, equal to about 17,510 thousand tonnes of CO2e, 194,560 tonnes of hazardous waste, 28,756 GWh of energy and USD 22,180 million of supplies and equipment. Japan accounts for 229.25 million of those bed-days and South Korea for 94.58 million. Germany's share is 30.45 million bed-days: about 1,370 thousand tonnes of CO2e, 15,223 tonnes of hazardous waste, 2,250 GWh and USD 1,735 million of supplies.

![Carbon tied to stays above the high-income median](charts/11_environment_high_income.png)

**Where no figure exists.** We found no published per bed-day energy, carbon or supply figure for middle or low income countries, and WHO gives no hazardous waste figure for middle-income countries. China's 2,700,990 beds' worth (upper-middle income) therefore has no environmental figure in this report. Nigeria (lower-middle income) has none either; its readmission saving is valued in WHO-CHOICE cost terms below.

**Nigeria worked example.** Beds = 110,702 (beds per 1,000 x population). Discharges a year = beds x 42.14% occupancy x 365 / 5.155 days = about 3,303,055. Cutting readmissions by 0.58 points to the peer median avoids about 19,138 readmissions and 98,656 bed-days a year. At WHO-CHOICE's I$22.61 per bed-day for a Nigerian secondary hospital (2010 international dollars, drugs and tests excluded), that is about I$2,230,610 a year of hospital hotel cost.

### 3.7 Long-running disease trends

Recorded heart disease rose in every WHO region, by 0.128 (African) to 0.19 (South-East Asia) percentage points a year. Diabetes in adults aged 20 to 79 rose by 0.117 (Eastern Mediterranean) to 0.136 (Western Pacific) points a year. Neither moved with the pandemic. The Eastern Mediterranean has the highest diabetes level (21.4% in 2024).

Recorded new cancers rose in high-income countries from 694 to 715 per 100,000 (2018 to 2024) and fell in low-income countries from 71 to 64. In 2024 high-income countries recorded 11.2 times as many per person. "Recorded" means diagnosed and registered. Older populations explain part of the gap, since the rate is crude and all-age. The rest is likely fewer diagnoses: countries with fewer doctors, scans and cancer registries record fewer cases even when people are just as ill. A falling recorded rate in low-income countries should be read first as a detection gap.

![Heart disease, diabetes and cancer trends](charts/12_disease_trends.png)

## 4. The models

The track asks us to build models. We built four trained or fitted models. The country scores (strain, shock, recovery, efficiency) are rule-based rankings, not trained models. We chose rankings for scores because a board needs to see why a country sits where it does: each rank traces back to two to four named measures, with no fitted weights that could shift when data is added.

**4.1 Grouping model (k-means clustering).** Inputs: eight standardised measures of shock and recovery (ICU rise, ED drop, % wait rise, acute excess deaths, the post-pandemic gaps in ICU, ED and wait, and current strain). The number of groups was chosen by silhouette score: k = 3, silhouette 0.249. That is moderate separation, so the groups are a guide, not hard boundaries.

| Group | Members |
|---|---|
| Absorbed the shock (9) | Australia, China, Denmark, Finland, Japan, New Zealand, Norway, South Korea, Sweden |
| Hit hard, partly recovered (3) | Austria, Rwanda, Uganda |
| Hit hard, backlog still high (20) | Brazil, Canada, Egypt, Ethiopia, France, Germany, India, Ireland, Italy, Kenya, Malawi, Mexico, Netherlands, Nigeria, South Africa, Spain, Switzerland, Türkiye, United Kingdom, United States |

The "Absorbed" group's wait rose 34.7% in the shock and is 9.9% above pre-pandemic now. The "Hit hard, backlog still high" group's wait rose 78.7% and is still 42.7% above.

**4.2 Driver model (random forest per outcome).** One model per outcome on country-year data, tested with 5-fold cross-validation grouped by country, so each test is on countries the model had not seen. Importance by permutation; direction from a standardised linear model (change when the factor rises by one standard deviation).

| Outcome | Variation explained in unseen countries | Top factors (importance, direction per 1 sd) |
|---|---|---|
| Surgery wait | 24.6% | Burnout 0.49 (+1.54 weeks); vacancies 0.26 (+0.37 weeks); nurses per 1,000 0.25 (-1.17 weeks) |
| ED 4-hour % | 34.9% | Beds per 1,000 0.51 (-1.54 pts); burnout 0.30 (-4.80 pts); vacancies 0.26 (-1.75 pts) |
| Length of stay | 28.0% | Beds per 1,000 1.69 (+2.95 days); spending 0.21 (+0.59 days) |

Burnout is the top driver of surgery waits. More beds go with longer stays, which fits the waste lens: where beds are plentiful, they tend to be filled for longer.

**4.3 Burnout and waits within countries (fixed effects regression).** Elective wait regressed on burnout across 224 country-years, demeaned within each country, so it compares a country with itself over time. Each extra burnout point goes with 0.511 more weeks of wait (standard error 0.049, within R² 0.573). Removing year effects too (the pandemic swing every country shared) leaves 0.195 weeks per point (standard error 0.13, R² 0.018), which is not clearly different from zero. Most of the link is the shared pandemic rise and fall. This is an association.

**4.4 Recovery model and efficiency model (links tests, Parts B and C).** Recovery: we screened spending, doctors, nurses, beds, pre-pandemic burnout, and burnout and vacancy change 2022 to 2024 against each country's remaining wait gap. Only the size of the original wait shock passed after correcting for many tests (rank correlation +0.70). A five-factor model explains 28% of the gap in unseen countries (leave-one-out; 52% in sample). Without shock size, the other four explain 4%: resources and staff pressure add almost nothing once the size of the hit is known.

Efficiency: we tested staff mix, vacancies, burnout, beds and length of stay against the efficiency score. None was clearly linked. A five-factor model did worse than guessing the average on unseen countries (leave-one-out R² -0.40; 7% in sample). This is a tested null: what makes a country efficient here is not in these columns.

**4.5 Rule-based rankings (all 32 countries).** Least overloaded now (strain rank 1 to 3): Norway, Canada, Finland. Most overloaded: Brazil (32). Hit hardest (shock rank 1 to 3): Netherlands, India, Austria. Best value against countries with similar spending and staff (efficiency rank 1 to 3): Finland, Türkiye, New Zealand; last are Brazil (32) and South Korea (31). Nigeria: strain 11, shock 11, recovery 10, efficiency 22.

## 5. Method notes

**Ranks.** For each measure the 32 countries are ranked 1 to 32. A country's ranks are averaged and the averages ranked again. Ties share the average rank.

- *Strain* (1 = least overloaded): post-pandemic ICU occupancy (emptiest = 1), ED 4-hour % (highest = 1), surgery wait (shortest = 1). Burnout and vacancies are left out on purpose: they are tested as drivers (Section 4), and including them would make the test circular.
- *COVID shock* (1 = hit hardest): rise in ICU occupancy pre to acute, drop in ED 4-hour %, % rise in surgery wait, acute-phase excess deaths.
- *Recovery* (1 = closest to pre-pandemic): surgery wait only. Gap % = (post wait / pre wait - 1) x 100, smallest = 1. Post = 2023 to 2024. Labels: within 10% Recovered, within 40% Partly recovered, else Not recovered.
- *Efficiency* (1 = best value): results average rank of ED 4-hour %, surgery wait and 30-day readmissions (32 = best), minus the average results rank of countries with similar resources. Resources = average rank of spending per person, doctors and nurses per 1,000 (most = 32); the 32 countries are split into thirds on it (10 or 11 each). This answers the track's "relative to their spending and workforce" and avoids favouring poorer countries, which a plain results-minus-resources rank does. Largest = 1. Whole period 2018 to 2024.

**Headline numbers.**

| Number | Measure, filter and period |
|---|---|
| ICU 69.4% to 79.1% | Mean `icu_occupancy_pct`, Pre-Pandemic against Acute phase quarters, all countries |
| ED low 57.4%, 2022 Q2; fall -6.5 pts, 2021 Q3 | Mean `ed_4hr_pct` by quarter; fall = quarter minus previous quarter |
| Respiratory 8.57 / 10.16 / 9.06 / 8.55% | Mean of quarterly averages by phase; back in band = first quarter after the peak at or below pre mean + 1 sd |
| Waits 9.9 to 17.3 weeks; median +86.1% | Population-weighted `elective_wait_weeks`, calendar 2019 against 2021; similar = within 10 points of the median % change |
| 6 / 14 / 12 recovered | Recovery gap rule above |
| UK spend -5.4% | Mean `health_spend_per_capita_usd`, UK against EU members, 2018 to 2024 |
| Burnout peak 73.5 (2022); r = 0.58 | Survey `burnout_index` by year; correlation r on 1,484 region-years with `vacancy_rate_pct` |
| UK burnout -4.3 vs -8.7 | 2024 minus 2022 burnout, UK against mean of the other 18 high-income countries |
| Capacity freed; 4,278,479 beds' worth | (stay - peer median) / stay; beds' worth = beds per 1,000 x population x capacity freed %; post-pandemic |
| Avoidable readmissions per 1,000 | (readmission % - peer median) x 10 |
| Excess deaths rho -0.43 / -0.41 / +0.43 | Spearman across 32 countries, acute excess deaths per 100k against nurses per 1,000, beds per 1,000 and ICU rise |
| Disease slopes | Least-squares slope per year of the population-weighted WHO region series, 2018 to 2024 |

**Derived formulas (What to do page).** L = average stay 2023 to 2024, B = beds, occ = occupancy, c = days cut, p = readmission points cut. Discharges a year = B x occ x 365 / L. Beds' worth freed = B x c / L. Readmissions avoided = discharges x p / 100. Bed-days avoided = discharges x c + readmissions avoided x (L - c). Waste, energy, carbon, supplies and cost = bed-days avoided x the per bed-day factor.

**Associations.** Between-country links use Spearman rank correlation with bootstrap 95% ranges (2,000 resamples). Over-time links are shown with and without year effects. Many tests were run, so results are reported after correction (q values). None of these show cause.

**Sources for outside figures.** OECD, Health at a Glance 2025, "Hospital beds and occupancy". Aloh, Onwujekwe, Aloh, Nweke, Cost Effectiveness and Resource Allocation 18:21, 2020. WHO, Health-care waste fact sheet, 2024. Prasad, Joshi, Lighter et al., International Journal of Life Cycle Assessment, 2021, doi:10.1007/s11367-021-01998-8. WHO-CHOICE estimates of cost for inpatient and outpatient health service delivery, 2021. Exact quotes are kept in `analysis/assumptions.json`.

## 6. Actionable insights

1. **Protect the workforce first.** Burnout is the top driver of surgery waits in our model, and vacancies rise 2.87 points for every 10 burnout points. Set a target to bring burnout back to each system's 2018 to 2019 level and track vacancies alongside it. Caveat: once the shared pandemic swing is removed, the within-country link falls to 0.195 weeks per point and is not clearly different from zero, so this is the best-supported lever, not a proven cause.
2. **Cut avoidable readmissions (Nigeria's first lever).** Nigeria's readmissions are 0.58 points above lower-middle-income peers. Discharge planning and early follow-up that reach the peer median would avoid about 19,138 readmissions and 98,656 bed-days a year. Caveat: the data does not record why patients come back, so a local audit should confirm which readmissions are avoidable.
3. **Bring long stays toward peers where they exceed them.** Germany, France, Italy, Spain, Austria, Switzerland and Finland each hold 12.6% to 19.3% of their capacity in stays above the high-income median. Japan, South Korea and China are much higher but likely reflect long-term care inside hospital beds. Caveat: shorter stays only free capacity if discharge is safe; watch readmissions as stays fall.
4. **Count the environmental gain in procurement.** Every bed-day avoided in a high-income hospital saves about 0.5 kg of hazardous waste, 73.9 kWh, 45 kg CO2e and USD 57 of supplies. Put these factors into business cases for discharge and readmission programmes. Caveat: energy, carbon and supply factors come from one US hospital; local factors should replace them, and no published figure exists for middle or low income systems.
5. **Do not expect money alone to clear the backlog.** More spending goes with shorter waits between countries, but not with faster recovery (rank correlation -0.11) or with waits over time once the pandemic swing is removed. Recovery tracks the size of the hit (+0.70). Plan backlog targets from each system's own shock and recovery path.
6. **Fund diagnosis where cancer is under-recorded.** Low-income countries record one eleventh of the cancer rate of high-income countries and their recorded rate is falling. Before reading this as lower need, invest in diagnosis and registries so the board can see real demand.
7. **Hold ICU surge reserves and nurse staffing for the next shock.** Countries with more nurses and beds, and a smaller ICU surge, had fewer acute excess deaths. Nigeria's ICUs rose 18.1 points to 85.0% full. A surge plan should name where extra ICU capacity and staff come from before they are needed. Caveat: association across 32 countries, not a tested effect.

*Synthetic data: every performance, workforce and spending figure is simulated for the 10Alytics challenge.*
