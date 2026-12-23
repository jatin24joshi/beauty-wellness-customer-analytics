import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from io import BytesIO

st.set_page_config(page_title="Beauty & Wellness | Week 4 EDA", page_icon="💄", layout="wide")
st.title("💄 Beauty & Wellness Customer Analytics")
st.subheader("Week 4 — Exploratory Data Analysis & Feature Engineering")
st.write("Upload your Week 3 cleaned CSV files to explore customer behaviour, product performance, sales trends, and engineered features.")

with st.sidebar:
    st.header("Upload cleaned datasets")
    customers_file = st.file_uploader("Customers CSV", type=["csv"], key="customers")
    orders_file = st.file_uploader("Orders CSV", type=["csv"], key="orders")
    products_file = st.file_uploader("Products CSV", type=["csv"], key="products")
    st.caption("Expected files: customers_clean.csv, orders_clean.csv, products_clean.csv")

def read_csv(upload, label):
    if upload is None:
        return None
    try:
        return pd.read_csv(upload)
    except Exception as exc:
        st.error(f"Could not read {label}: {exc}")
        return None

customers = read_csv(customers_file, "Customers")
orders = read_csv(orders_file, "Orders")
products = read_csv(products_file, "Products")

if orders is None:
    st.info("Start by uploading your cleaned Orders CSV. Customers and Products files enable additional analysis.")
    st.markdown("""
    **Expected core columns**
    - Orders: `order_id`, `customer_id`, `order_date`, `product_id`, `quantity`, `unit_price`, `discount`, `order_status`, `revenue`
    - Customers: `customer_id`, `signup_date`
    - Products: `product_id`, `product_name`, `category`, `brand`, `price`
    """)
    st.stop()

orders = orders.copy()
for col in ["order_date"]:
    if col in orders.columns:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")
if customers is not None and "signup_date" in customers.columns:
    customers = customers.copy()
    customers["signup_date"] = pd.to_datetime(customers["signup_date"], errors="coerce")

def numeric(df, cols):
    for col in cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df

orders = numeric(orders, ["quantity", "unit_price", "discount", "revenue"])
required = ["order_id", "customer_id", "revenue"]
missing = [c for c in required if c not in orders.columns]
if missing:
    st.error("Orders file is missing required columns: " + ", ".join(missing))
    st.stop()

# Join product attributes only if needed.
analysis = orders.copy()
if products is not None and "product_id" in analysis.columns and "product_id" in products.columns:
    product_cols = [c for c in ["product_id", "product_name", "category", "brand", "price"] if c in products.columns]
    if "category" not in analysis.columns or "brand" not in analysis.columns:
        analysis = analysis.merge(products[product_cols].drop_duplicates("product_id"), on="product_id", how="left")

if "order_status" in analysis.columns:
    completed = analysis[analysis["order_status"].astype(str).str.lower().str.strip().eq("completed")].copy()
else:
    completed = analysis.copy()
st.caption(f"Rows loaded: {len(orders):,} orders | Completed transactions used for sales analysis: {len(completed):,}")

# KPI cards
sales = completed["revenue"].sum()
order_count = completed["order_id"].nunique()
aov = sales / order_count if order_count else 0
customers_count = completed["customer_id"].nunique()
c1,c2,c3,c4 = st.columns(4)
c1.metric("Completed sales", f"{sales:,.2f}")
c2.metric("Completed orders", f"{order_count:,}")
c3.metric("Average order value", f"{aov:,.2f}")
c4.metric("Active customers", f"{customers_count:,}")

tabs = st.tabs(["Data Quality", "Sales & Products", "Customer Analysis", "Feature Engineering", "Downloads"])

with tabs[0]:
    st.header("Data quality overview")
    st.write("Review schema, missing values, duplicate rows, date coverage, and numeric distributions before interpreting results.")
    st.subheader("Orders preview")
    st.dataframe(orders.head(20), use_container_width=True)
    quality = pd.DataFrame({
        "column": orders.columns,
        "data_type": [str(orders[c].dtype) for c in orders.columns],
        "missing_values": [int(orders[c].isna().sum()) for c in orders.columns],
        "missing_percent": [round(orders[c].isna().mean()*100, 2) for c in orders.columns],
        "unique_values": [int(orders[c].nunique(dropna=True)) for c in orders.columns]
    })
    st.subheader("Column quality")
    st.dataframe(quality, use_container_width=True)
    q1,q2 = st.columns(2)
    q1.metric("Duplicate order rows", f"{int(orders.duplicated().sum()):,}")
    q2.metric("Missing cells", f"{int(orders.isna().sum().sum()):,}")
    if "order_date" in orders.columns and orders["order_date"].notna().any():
        st.write(f"Order date range: **{orders['order_date'].min().date()}** to **{orders['order_date'].max().date()}**")
    numeric_cols = orders.select_dtypes(include=np.number).columns.tolist()
    if numeric_cols:
        st.subheader("Numeric summary")
        st.dataframe(orders[numeric_cols].describe().T, use_container_width=True)

with tabs[1]:
    st.header("Sales and product analysis")
    if "category" in completed.columns:
        cat = completed.groupby("category", dropna=False).agg(
            orders=("order_id","nunique"), units=("quantity","sum") if "quantity" in completed.columns else ("order_id","count"),
            revenue=("revenue","sum")
        ).reset_index().sort_values("revenue", ascending=False)
        st.subheader("Revenue by category")
        st.dataframe(cat, use_container_width=True)
        fig, ax = plt.subplots(figsize=(9,4))
        sns.barplot(data=cat, x="category", y="revenue", ax=ax)
        ax.set_title("Completed Revenue by Product Category")
        ax.tick_params(axis="x", rotation=35)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.info("Category column not found. Upload Products CSV with product_id and category to enable category analysis.")
    if "order_date" in completed.columns and completed["order_date"].notna().any():
        monthly = completed.dropna(subset=["order_date"]).set_index("order_date").resample("ME").agg(
            revenue=("revenue","sum"), orders=("order_id","nunique"))
        st.subheader("Monthly sales trend")
        st.dataframe(monthly.reset_index(), use_container_width=True)
        fig, ax = plt.subplots(figsize=(9,4))
        monthly["revenue"].plot(ax=ax, marker="o")
        ax.set_title("Monthly Completed Sales")
        ax.set_ylabel("Revenue")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    if "revenue" in completed.columns:
        fig, ax = plt.subplots(figsize=(8,4))
        sns.histplot(completed["revenue"].dropna(), kde=True, ax=ax)
        ax.set_title("Distribution of Order Revenue")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    if "discount" in completed.columns and "quantity" in completed.columns:
        fig, ax = plt.subplots(figsize=(8,4))
        sns.scatterplot(data=completed, x="discount", y="quantity", alpha=.6, ax=ax)
        ax.set_title("Discount vs Quantity")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

with tabs[2]:
    st.header("Customer purchasing behaviour")
    if "customer_id" not in completed.columns:
        st.warning("customer_id is required for customer analysis.")
    else:
        agg_spec = {
            "frequency": ("order_id","nunique"),
            "monetary_value": ("revenue","sum"),
            "last_order_date": ("order_date","max") if "order_date" in completed.columns else ("order_id","count")
        }
        if "quantity" in completed.columns:
            agg_spec["total_quantity"] = ("quantity","sum")
        if "category" in completed.columns:
            agg_spec["category_diversity"] = ("category","nunique")
        customer_features = completed.groupby("customer_id").agg(**agg_spec).reset_index()
        if "order_date" in completed.columns and completed["order_date"].notna().any():
            analysis_date = completed["order_date"].max() + pd.Timedelta(days=1)
            customer_features["recency_days"] = (analysis_date - customer_features["last_order_date"]).dt.days
            customer_features["first_order_date"] = completed.groupby("customer_id")["order_date"].min().values
        else:
            customer_features["recency_days"] = np.nan
        customer_features["average_order_value"] = (
            customer_features["monetary_value"] / customer_features["frequency"].replace(0,np.nan)
        )
        customer_features["repeat_customer"] = (customer_features["frequency"] > 1).astype(int)
        st.dataframe(customer_features.sort_values("monetary_value", ascending=False), use_container_width=True)
        st.subheader("Top 10 customers by spending")
        top = customer_features.nlargest(10, "monetary_value")
        fig, ax = plt.subplots(figsize=(9,4))
        sns.barplot(data=top, x="customer_id", y="monetary_value", ax=ax)
        ax.tick_params(axis="x", rotation=45)
        ax.set_title("Top 10 Customers by Spending")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
        st.subheader("Repeat vs one-time customers")
        repeat_counts = customer_features["repeat_customer"].value_counts().rename(index={0:"One-time",1:"Repeat"})
        st.bar_chart(repeat_counts)
        st.session_state["customer_features"] = customer_features

with tabs[3]:
    st.header("Feature engineering")
    st.write("Features are calculated from completed orders. The recency reference date is one day after the latest order in the uploaded data.")
    if "customer_id" not in completed.columns:
        st.warning("customer_id is required.")
    else:
        group = completed.groupby("customer_id")
        feats = group.agg(
            frequency=("order_id","nunique"),
            monetary_value=("revenue","sum"),
            first_order_date=("order_date","min") if "order_date" in completed.columns else ("order_id","count"),
            last_order_date=("order_date","max") if "order_date" in completed.columns else ("order_id","count")
        ).reset_index()
        if "quantity" in completed.columns:
            qty = group["quantity"].sum().rename("total_quantity").reset_index()
            feats = feats.merge(qty, on="customer_id", how="left")
        if "category" in completed.columns:
            diversity = group["category"].nunique().rename("category_diversity").reset_index()
            feats = feats.merge(diversity, on="customer_id", how="left")
        if "order_date" in completed.columns and completed["order_date"].notna().any():
            ref_date = completed["order_date"].max() + pd.Timedelta(days=1)
            feats["recency_days"] = (ref_date - feats["last_order_date"]).dt.days
            feats["first_order_month"] = feats["first_order_date"].dt.month
            feats["first_order_quarter"] = feats["first_order_date"].dt.quarter
        else:
            feats["recency_days"] = np.nan
        feats["average_order_value"] = feats["monetary_value"] / feats["frequency"].replace(0,np.nan)
        feats["repeat_customer"] = (feats["frequency"] > 1).astype(int)
        if customers is not None and {"customer_id","signup_date"}.issubset(customers.columns) and "first_order_date" in feats.columns:
            feats = feats.merge(customers[["customer_id","signup_date"]], on="customer_id", how="left")
            feats["signup_to_first_order_days"] = (feats["first_order_date"] - feats["signup_date"]).dt.days
            feats["negative_signup_interval_flag"] = (feats["signup_to_first_order_days"] < 0).astype(int)
        st.dataframe(feats, use_container_width=True)
        st.info("Check negative signup-to-first-order intervals and confirm date definitions before using the feature in a model.")
        st.session_state["engineered_features"] = feats

with tabs[4]:
    st.header("Download analysis outputs")
    st.write("Download engineered customer features and data-quality summaries as CSV files.")
    if "engineered_features" in st.session_state:
        df = st.session_state["engineered_features"]
        st.download_button("Download engineered_features.csv", df.to_csv(index=False).encode("utf-8"), "engineered_features.csv", "text/csv")
    if "customer_features" in st.session_state:
        df = st.session_state["customer_features"]
        st.download_button("Download customer_analysis.csv", df.to_csv(index=False).encode("utf-8"), "customer_analysis.csv", "text/csv")
    quality = pd.DataFrame({
        "column": orders.columns,
        "missing_values": [int(orders[c].isna().sum()) for c in orders.columns],
        "duplicates_in_column": [int(orders[c].duplicated().sum()) for c in orders.columns]
    })
    st.download_button("Download data_quality.csv", quality.to_csv(index=False).encode("utf-8"), "data_quality.csv", "text/csv")

st.divider()
st.caption("Week 4 educational analytics tool. Verify column definitions, currency, discount semantics, and prediction time windows before business or model use.")
