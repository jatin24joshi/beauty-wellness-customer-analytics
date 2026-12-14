# Beauty & Wellness Customer Analytics

A Streamlit dashboard for a Beauty & Wellness customer analytics internship project.

## Features
- Business overview: revenue, completed orders, customers, average order value, repeat-customer rate
- Monthly revenue and order trends
- Customer-level purchase metrics and top customers
- Product, brand and category performance
- Repeat-purchase behaviour analysis
- Data-quality checks and CSV downloads
- Upload your own Customers, Orders and Products CSV files

## Important note about sample data
The CSV files in `data/` are **synthetic demonstration data generated for testing the software**. They are not real customer records and must not be presented as actual business results. Upload your own authorized dataset for your assignment analysis.

## Requirements
- Windows 10/11
- Python 3.10–3.12 recommended
- Internet connection for the first package installation

## Run on Windows (PowerShell)
1. Extract the ZIP file.
2. Open the extracted `Beauty_Wellness_Customer_Analytics` folder.
3. Click the folder address bar, type `powershell`, and press Enter.
4. Create a virtual environment:

   ```powershell
   py -3.12 -m venv .venv
   ```

   If Python 3.12 is not installed, install it from https://www.python.org/downloads/ or use `py -m venv .venv` with a supported Python version.
5. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run this only in the current PowerShell window:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```
6. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
7. Start the app:

   ```powershell
   python -m streamlit run app.py
   ```
8. Streamlit will show a local URL, usually `http://localhost:8501`. Open it in your browser.

## CSV formats

### customers.csv
Required columns: `customer_id`, `signup_date`

### orders.csv
Required columns: `order_id`, `customer_id`, `order_date`, `product_id`, `quantity`, `unit_price`, `discount`, `order_status`, `revenue`

Use `completed` for completed purchases. Other statuses are excluded from the primary analysis.

### products.csv
Required columns: `product_id`, `product_name`, `category`, `brand`, `price`

The `product_id` values in Orders must match Products.

## Project structure
- `app.py` — Streamlit application
- `data/` — synthetic example CSVs; replace/upload your authorized data
- `requirements.txt` — Python packages
- `README.md` — setup and usage instructions
- `models/` — reserved for a future validated predictive model

## Analytical definition
A repeat customer is a customer with at least two distinct completed orders in the available dataset. This is a descriptive label, not automatically a future prediction. For predictive modelling, define a feature cutoff date and a separate future label window, then validate without leakage.

## Privacy and GitHub
Do not commit personal customer data, credentials, API keys, passwords, or restricted datasets. Add only anonymized/sample data and code. Check that your dataset licence permits redistribution before publishing it.
