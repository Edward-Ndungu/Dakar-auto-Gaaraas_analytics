# Vehicle Market Intelligence Dashboard

### Data Collection, Cleaning and Analytics of Vehicle Listings in Senegal

**Author:** Ndungu Edward Mwangi  
**Programme:** MSc Big Data  
**Institution:** African Institute for Mathematical Sciences (AIMS), Senegal  
**Academic Year:** 2026

---

## 1. Project Overview

This project focuses on collecting, cleaning and analysing vehicle listing data from online automobile marketplaces in Senegal.

It aims to transform raw vehicle listing data into meaningful information through web scraping, data preprocessing, database management and interactive visualisation.

An interactive Streamlit dashboard provides an environment for exploring vehicle listings and understanding patterns in the automobile market.

## 2. Project Objectives

- Collect vehicle listing data from online platforms.
- Apply data cleaning and preprocessing techniques.
- Store and explore structured vehicle data.
- Analyse vehicle prices and characteristics.
- Develop an interactive data visualisation dashboard.
- Gather user feedback through online evaluation forms.

## 3. Data Sources

The project focuses on two automobile platforms:

- Dakar-Auto
- Gaaraas

Data collection uses Selenium and the Web Scraper Chrome extension.

## 4. Technologies Used

- Python
- Pandas
- Selenium
- Web Scraper Chrome Extension
- Streamlit
- Plotly
- SQLite
- GitHub
- Google Forms
- KoboToolbox

## 5. Dashboard Sections

The application contains five main sections:

1. **Cleaned Data Dashboard** – Explore cleaned vehicle datasets using filters, indicators and visualisations.
2. **Selenium Scraper** – Collect vehicle listings through automated web scraping.
3. **Raw Web Scraper Data** – Explore datasets collected using the Web Scraper extension.
4. **SQL Database Explorer** – Explore stored vehicle information using SQL.
5. **Evaluation Forms** – Access the online Google Forms and KoboToolbox evaluation forms.

## 6. Data Cleaning

The collected data undergoes preprocessing, including:

- Removing unwanted characters and formatting inconsistencies.
- Converting variables to appropriate data types.
- Identifying and handling missing values.
- Preparing datasets for analysis.

## 7. Project Structure

```text
DC_PROJECT/
├── app.py
├── scraper_selenium.py
├── requirements.txt
├── README.md
├── vehicles.db
├── data/
│   ├── raw/
│   └── cleaned/
├── images/
└── .streamlit/
    └── config.toml
```

## 8. Installation and Execution

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
streamlit run app.py
```

## 9. Evaluation

User feedback is collected through online evaluation forms using Google Forms and KoboToolbox.

## 10. Author

**Ndungu Edward Mwangi**  
MSc Big Data  
African Institute for Mathematical Sciences (AIMS), Senegal.

---

*Developed as an academic project within the MSc Big Data programme.*
