# Beauty & Wellness Customer Analytics — Week 4 Software

A Streamlit application for Exploratory Data Analysis (EDA) and Feature Engineering using the cleaned Week 3 CSV datasets.

## Features
- Upload Customers, Orders, and Products CSV files.
- Review missing values, duplicate rows, column types, and numeric summaries.
- Analyze completed sales, category performance, monthly trends, and revenue distributions.
- Explore customer spending, purchase frequency, recency, and repeat-purchase behaviour.
- Generate customer-level engineered features such as RFM-style metrics, average order value, category diversity, order timing, and signup-to-first-order duration.
- Download engineered features and data-quality summaries as CSV files.

## Required input columns

### Orders
`order_id`, `customer_id`, `revenue` are required. The following enable additional features: `order_date`, `product_id`, `quantity`, `unit_price`, `discount`, `order_status`, `category`.

### Customers
`customer_id`, `signup_date`

### Products
`product_id`, `product_name`, `category`, `brand`, `price`

## Installation (Windows PowerShell)

1. Extract the ZIP file.
2. Open PowerShell in the extracted project folder.
3. Create a virtual environment:

```powershell
py -m venv .venv
```

4. Activate it. If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

5. Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

6. Start the application:

```powershell
python -m streamlit run app.py
```

7. Open the local URL shown in the terminal, usually `http://localhost:8501`.
8. Upload your Week 3 cleaned CSV files from the sidebar.

## Expected project files
- `app.py` — Streamlit application
- `requirements.txt` — Python dependencies
- `README.md` — setup and usage guide
- `outputs/` — folder for exported analysis files

## Important analytical notes
- Sales analysis uses rows whose `order_status` is `completed` when that column exists.
- If `order_status` is absent, all uploaded order rows are used.
- The app uses the latest order date plus one day as the recency reference date.
- Check negative signup-to-first-order durations and investigate before modeling.
- For predictive modeling, calculate all features as of a defined cutoff date to prevent future-data leakage.
- Revenue and discount definitions/currency should be verified with the data owner.

This is an educational analytics project and does not claim that all proposed analyses have been independently validated for a production business.
