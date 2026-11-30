# CareGauge

### Healthcare Intelligence for Better Capacity and Resource Decisions

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-red?logo=streamlit)](https://careguage-fpdcvyhmn7toftckvfjgcc.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Framework-Streamlit-FF4B4B?logo=streamlit)](https://streamlit.io/)

**CareGauge** is a healthcare intelligence and decision-support platform developed for the Health Track of the 10Alytics Global Hackathon 2026.

It helps healthcare decision-makers understand health-system capacity pressure, assess post-pandemic recovery, examine workforce and service-delivery relationships, and explore opportunities to improve the utilisation of existing healthcare resources.

**Live Application:** https://careguage-fpdcvyhmn7toftckvfjgcc.streamlit.app/

---

## 1. The Problem

Healthcare systems must continuously expand their ability to serve patients while operating within limited financial, workforce and infrastructure resources.

However, decision-makers often face fragmented information about hospital capacity, workforce pressure, patient waiting times and resource utilisation.

Without a unified view of these indicators, it becomes difficult to identify where health systems are under the greatest pressure, understand persistent post-pandemic service disruptions, and determine where existing resources could be used more effectively.

CareGauge addresses this challenge by transforming healthcare data into interpretable analytical insights that support evidence-informed planning.

## 2. Our Solution

CareGauge provides an interactive platform for exploring healthcare system performance across multiple countries and health-system regions.

The platform brings together statistical analysis, machine learning, benchmarking and scenario-based calculations to help users:

- Identify health systems experiencing significant capacity pressure.
- Examine the impact of the COVID-19 period on healthcare service delivery.
- Assess the extent of post-pandemic recovery.
- Explore relationships between workforce pressure and service performance.
- Compare health-system indicators across countries.
- Estimate potential capacity improvements under alternative resource-utilisation scenarios.

CareGauge is designed to support human decision-making, not replace healthcare professionals or policy experts.

## 3. Key Features

### Health-System Overview
Provides a high-level view of healthcare performance and key indicators across the countries covered by the dataset.

### Country Analysis
Enables users to examine individual country profiles, compare performance and identify areas requiring further attention.

### Workforce and Performance Analysis
Explores relationships involving workforce burnout, staff vacancies, health expenditure, waiting times and healthcare service indicators.

### Pandemic Shock and Recovery
Examines the changes in healthcare performance across pre-pandemic, pandemic and post-pandemic periods.

### Resource Optimisation
Explores potential capacity improvements using length-of-stay and readmission benchmarking and scenario calculations.

### Disease Trends
Provides additional views of selected disease-related indicators included in the challenge dataset.

### Methodology and Data
Documents the analytical approach, data sources, assumptions and limitations behind the platform's outputs.

## 4. Dataset and Scope

CareGauge uses the dataset supplied by the 10Alytics Global Hackathon 2026.

The analysis covers:

- 32 countries.
- 212 fictional health-system regions.
- Quarterly observations from 2018 Q1 to 2024 Q4.
- Additional annual workforce survey observations.

The dataset includes indicators relating to healthcare capacity, service performance, workforce pressure, health expenditure, length of stay and readmissions.

**Data transparency:** Health-system performance, workforce and spending figures are simulated challenge data. Country-level classifications and selected background characteristics may reflect real-world information.

The results should therefore be interpreted as analytical findings within the supplied challenge dataset, not as independently verified measurements of the current performance of national healthcare systems.

## 5. Analytical Methodology

The project combines data preparation, exploratory data analysis, statistical modelling and interactive visualisation.

Methods used in the analytical workflow include:

- **Exploratory Data Analysis:** Examining distributions, trends, missing observations and relationships between healthcare indicators.
- **K-Means Clustering:** Grouping countries according to selected health-system shock and recovery characteristics.
- **Random Forest Modelling:** Exploring the predictive contribution of selected indicators to healthcare performance outcomes.
- **Fixed-Effects Regression:** Examining relationships while accounting for time-invariant differences between countries.
- **Benchmarking and Scenario Analysis:** Comparing performance against selected peer benchmarks and estimating potential capacity improvements under stated assumptions.

The application presents these analyses through interactive dashboards and visualisations.

## 6. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Pandas | Data manipulation and analysis |
| NumPy | Numerical computation |
| Plotly | Interactive visualisations |
| Streamlit | Interactive web application |
| Scikit-learn | Machine learning and modelling |

## 7. Running the Project Locally

### Prerequisites

- Python 3.10 or a compatible version supported by the project's dependencies.
- Git.
- pip.

### Clone the repository

```bash
git clone https://github.com/kingsoduah/CareGuage.git
cd CareGuage
```

### Create and activate a virtual environment

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

macOS/Linux:

```bash
source venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the application

```bash
streamlit run app.py
```

If the application requires generated analytical outputs, run the relevant data preparation and analysis pipeline first, as documented in the project scripts.

## 8. Deployment

CareGauge is deployed using Streamlit Community Cloud.

**Live Demo:** https://careguage-fpdcvyhmn7toftckvfjgcc.streamlit.app/

## 9. Limitations and Responsible Interpretation

CareGauge is an analytical decision-support prototype developed using a simulated hackathon dataset.

The following limitations are important:

- The dataset does not directly measure medicine stockouts or procurement quantities.
- It does not directly measure clinical waste, energy consumption or national emissions.
- Statistical associations should not be interpreted as proof of causation.
- Scenario outputs depend on stated assumptions and peer benchmarks.
- Potentially excess readmissions are not necessarily confirmed preventable readmissions.
- Shorter hospital stays should not be pursued without considering patient safety and clinical outcomes.
- Resource and environmental estimates should not be interpreted as measured real-world savings.

These limitations are documented to support transparent and responsible use of the platform.

## 10. Project Team

Developed by Team CareGauge for the 10Alytics Global Hackathon 2026.

| Team Member | Role |
|---|---|
| Kings Oduah | Team Lead |
| Johnnie Modebe | Team Member |
| Onyeka Chinedu Collins | Team Member |

## 11. Hackathon Track

**10Alytics Global Hackathon 2026, Health Track. SDG 12: Responsible consumption and production.**

**Problem statement:** How can healthcare providers increase patient capacity and improve the availability of essential medical supplies while reducing resource wastage, unnecessary procurement, and the environmental impact of healthcare operations?

CareGauge's answer: win capacity back from the beds, staff and supplies a system already has before buying more.

| The track asks | Where CareGauge answers it |
|---|---|
| Increase patient capacity | Strain rank; "What to do": beds' worth freed and extra patients a year |
| Improve availability of essential supplies | Shorter stays and fewer readmissions free beds, staff time and consumables for the next patient |
| Reduce wastage and unnecessary procurement | "Capacity and waste": stays above peers and avoidable readmissions, the capacity to win back before procuring more |
| Reduce environmental impact | "What to do": hazardous waste, energy and carbon per bed-day avoided, from published figures (sources in `analysis/assumptions.json`) |
| Which systems are most under capacity strain | Strain rank: post-pandemic ICU occupancy, emergency 4-hour %, surgery wait (1 = least overloaded) |
| Which have recovered | Recovery rank: surgery wait now against pre-COVID (1 = closest); Recovered / Partly / Not recovered |
| Which use resources most efficiently relative to spending and workforce | Efficiency rank: results (emergency 4-hour, surgery wait, readmissions) against countries with similar spending, doctors and nurses |
| How well systems absorbed the pandemic shock | Shock rank (ICU rise, emergency drop, wait rise, excess deaths; 1 = hit hardest) and the k-means pandemic profiles |
| Key factors; links between spending, workforce pressure, waiting times and length of stay | "What drives it" (random forest) and "Links and drivers" (rank correlations, recovery and efficiency models) |

**Deliverables in this repository**

- Working prototype and interactive dashboard: https://careguage-fpdcvyhmn7toftckvfjgcc.streamlit.app/
- Analytical report: `reports/CareGauge_Report.pdf` (executive summary, detailed analysis, models, method notes, actionable insights)
- Python scripts: `analysis/pipeline.py`, `analysis/links.py`
- Dataset, raw and processed: `data/` and `outputs/`
- Impact assessment: "What to do" and "Capacity and waste" pages, report sections 3 and 6

---

*Better healthcare decisions begin with better visibility.*
