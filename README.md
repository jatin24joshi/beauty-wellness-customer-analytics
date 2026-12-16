# Beauty & Wellness Customer Analytics — Week 3 Software

A Streamlit application for profiling, cleaning and preprocessing customer, order and product CSV files.

## Features
- Upload Customers, Orders and Products CSV files.
- Profile rows, columns, missing values, duplicates and unique values.
- Standardize column names and text fields.
- Parse common date and numeric columns.
- Remove exact duplicate rows (optional).
- Detect numeric outliers with the IQR rule and add flags; outliers are not automatically deleted.
- Add basic business-rule issue flags.
- Join Orders to Customers or Products after checking key uniqueness.
- Download cleaned CSV files and a ZIP containing all outputs.

## Requirements
- Windows 10/11
- Python 3.10 or newer (recommended: Python 3.11 or 3.12)
- Internet connection for the first package installation

## Install on Windows (PowerShell)
1. Extract the ZIP file.
2. Open the extracted `beauty_wellness_week3_software` folder.
3. Open PowerShell in that folder.
4. Create a virtual environment:

   ```powershell
   py -3.12 -m venv .venv
   ```

   If Python 3.12 is not installed, use `py -m venv .venv`.

5. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation for this terminal only:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

6. Install packages:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

7. Start the application:

   ```powershell
   python -m streamlit run app.py
   ```

8. Streamlit will open the app in your browser. If it does not, open the local URL shown in PowerShell (normally `http://localhost:8501`).

## Test with sample data
Use these files in the first tab:
- `data/sample/customers.csv`
- `data/sample/orders.csv`
- `data/sample/products.csv`

The sample data intentionally contains a few common quality issues for demonstration. It is synthetic and must not be represented as real customer data.

## Expected input columns
### Customers
`customer_id`, `signup_date`

### Orders
`order_id`, `customer_id`, `order_date`, `product_id`, `quantity`, `unit_price`, `discount`, `order_status`, `revenue`

### Products
`product_id`, `product_name`, `category`, `brand`, `price`

Extra columns are retained. Column names are normalized to lowercase snake_case.

## Important data handling notes
- Keep original raw files unchanged and store outputs separately.
- The app reports missing values but does not guess values for missing IDs or dates.
- Outliers are flagged for review, not deleted.
- The discount column may be a fraction (0–1) or percentage (0–100); confirm its definition before setting range checks.
- Revenue calculation rules depend on the source's definition of gross/net sales, discounts, refunds and returns.
- Exact duplicate removal is not the same as duplicate order-line detection. Define the source table grain before removing business-key duplicates.
- Review `business_rule_issue` and `*_outlier_flag` columns before using data for analysis or modeling.
- For machine learning, split into train/test before fitting imputers, encoders or scalers. This application focuses on dataset cleaning and profiling; model-specific transformations should be built in a training pipeline.

## Project structure
```text
beauty_wellness_week3_software/
├── app.py
├── preprocessing.py
├── requirements.txt
├── README.md
├── .gitignore
├── data/
│   └── sample/
│       ├── customers.csv
│       ├── orders.csv
│       └── products.csv
└── outputs/
```

## GitHub
Do not commit private customer data, passwords, API keys or confidential files. Commit the source code, README, requirements and synthetic sample data.


## Included example outputs

The `outputs/sample_run/` folder contains example cleaned CSV files, a cleaning summary, and validated join outputs generated from the included sample CSV datasets. These are demonstration outputs only; upload your own Customers, Orders, and Products CSVs in the app to generate outputs for your internship data.
