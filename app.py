import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import datetime
import io, json

st.set_page_config(page_title="Beauty & Wellness Analytics", page_icon="💄", layout="wide")

st.title("💄 Beauty & Wellness Customer Analytics")
st.caption("Customer purchase behaviour • Repeat purchase analysis • Product performance")

DATA_DIR = Path(__file__).parent / "data"
REQUIRED = {
    "customers": ["customer_id", "signup_date"],
    "orders": ["order_id", "customer_id", "order_date", "product_id", "quantity",
               "unit_price", "discount", "order_status", "revenue"],
    "products": ["product_id", "product_name", "category", "brand", "price"],
}

def load_csv(upload, default_name):
    if upload is not None:
        return pd.read_csv(upload)
    path = DATA_DIR / default_name
    return pd.read_csv(path) if path.exists() else None

def validate(df, name):
    missing = [c for c in REQUIRED[name] if c not in df.columns]
    if missing:
        st.error(f"{name.title()} file is missing required columns: {', '.join(missing)}")
        return False
    return True

def prepare(customers, orders, products):
    c, o, p = customers.copy(), orders.copy(), products.copy()
    c.columns = c.columns.str.strip().str.lower()
    o.columns = o.columns.str.strip().str.lower()
    p.columns = p.columns.str.strip().str.lower()
    for col in ["signup_date"]:
        c[col] = pd.to_datetime(c[col], errors="coerce")
    o["order_date"] = pd.to_datetime(o["order_date"], errors="coerce")
    for col in ["quantity", "unit_price", "discount", "revenue"]:
        o[col] = pd.to_numeric(o[col], errors="coerce")
    p["price"] = pd.to_numeric(p["price"], errors="coerce")
    o["order_status"] = o["order_status"].astype(str).str.strip().str.lower()
    o["customer_id"] = o["customer_id"].astype(str)
    c["customer_id"] = c["customer_id"].astype(str)
    o["product_id"] = o["product_id"].astype(str)
    p["product_id"] = p["product_id"].astype(str)
    c = c.drop_duplicates(subset=["customer_id"])
    p = p.drop_duplicates(subset=["product_id"])
    o = o.drop_duplicates()
    completed = o[o["order_status"].eq("completed")].copy()
    completed = completed.dropna(subset=["customer_id", "order_id", "order_date", "revenue"])
    merged = completed.merge(c, on="customer_id", how="left").merge(p, on="product_id", how="left")
    return c, o, p, completed, merged

with st.sidebar:
    st.header("📂 Data input")
    st.write("Upload your own three CSV files, or use the included demonstration dataset.")
    cust_file = st.file_uploader("Customers CSV", type="csv")
    order_file = st.file_uploader("Orders CSV", type="csv")
    product_file = st.file_uploader("Products CSV", type="csv")
    st.divider()
    st.caption("Required column names are listed in the README file.")

customers = load_csv(cust_file, "customers.csv")
orders = load_csv(order_file, "orders.csv")
products = load_csv(product_file, "products.csv")

if customers is None or orders is None or products is None:
    st.warning("Upload all three CSV files to begin.")
    st.stop()
if not all([validate(customers, "customers"), validate(orders, "orders"), validate(products, "products")]):
    st.stop()

customers, orders_all, products, completed, data = prepare(customers, orders, products)

if completed.empty:
    st.error("No completed orders found. Check the order_status values in your Orders CSV.")
    st.stop()

# Customer-level metrics based on completed orders
cust_metrics = completed.groupby("customer_id").agg(
    total_orders=("order_id", "nunique"),
    total_spent=("revenue", "sum"),
    total_quantity=("quantity", "sum"),
    last_order=("order_date", "max"),
    first_order=("order_date", "min")
).reset_index()
cust_metrics["average_order_value"] = cust_metrics["total_spent"] / cust_metrics["total_orders"].replace(0, np.nan)
cust_metrics["repeat_customer"] = (cust_metrics["total_orders"] >= 2).astype(int)
cutoff = completed["order_date"].max()
cust_metrics["recency_days"] = (cutoff - cust_metrics["last_order"]).dt.days
cust_metrics["signup_to_first_order_days"] = np.nan
if "signup_date" in customers.columns:
    signup = customers[["customer_id", "signup_date"]]
    cust_metrics = cust_metrics.merge(signup, on="customer_id", how="left")
    cust_metrics["signup_to_first_order_days"] = (cust_metrics["first_order"] - cust_metrics["signup_date"]).dt.days

st.sidebar.success(f"Loaded {len(customers):,} customers • {len(completed):,} completed order rows")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Overview", "👥 Customer Analysis", "🧴 Product Analysis", "🤖 Repeat Purchase", "🧹 Data Quality"])

with tab1:
    st.subheader("Business overview")
    total_revenue = completed["revenue"].sum()
    total_orders = completed["order_id"].nunique()
    total_customers = cust_metrics["customer_id"].nunique()
    repeat_count = int(cust_metrics["repeat_customer"].sum())
    aov = total_revenue / total_orders if total_orders else 0
    repeat_rate = repeat_count / total_customers * 100 if total_customers else 0
    cols = st.columns(5)
    cols[0].metric("Completed revenue", f"{total_revenue:,.2f}")
    cols[1].metric("Completed orders", f"{total_orders:,}")
    cols[2].metric("Customers", f"{total_customers:,}")
    cols[3].metric("Average order value", f"{aov:,.2f}")
    cols[4].metric("Repeat customer rate", f"{repeat_rate:.1f}%")
    st.caption(f"Analysis period: {completed['order_date'].min().date()} to {completed['order_date'].max().date()}")
    monthly = completed.assign(month=completed["order_date"].dt.to_period("M").astype(str)).groupby("month").agg(
        revenue=("revenue","sum"), orders=("order_id","nunique")).reset_index()
    left, right = st.columns(2)
    with left:
        st.write("**Monthly revenue**")
        fig, ax = plt.subplots()
        ax.plot(monthly["month"], monthly["revenue"], marker="o")
        ax.set_ylabel("Revenue"); ax.tick_params(axis="x", rotation=45); fig.tight_layout()
        st.pyplot(fig); plt.close(fig)
    with right:
        st.write("**Monthly completed orders**")
        fig, ax = plt.subplots()
        ax.bar(monthly["month"], monthly["orders"])
        ax.set_ylabel("Orders"); ax.tick_params(axis="x", rotation=45); fig.tight_layout()
        st.pyplot(fig); plt.close(fig)
    st.write("**Monthly summary**")
    st.dataframe(monthly, use_container_width=True)

with tab2:
    st.subheader("Customer purchase behaviour")
    left, right = st.columns(2)
    with left:
        st.write("**Top 10 customers by spending**")
        top = cust_metrics.nlargest(10, "total_spent")[["customer_id","total_orders","total_spent","average_order_value"]]
        st.dataframe(top, use_container_width=True)
    with right:
        st.write("**One-time vs repeat customers**")
        counts = cust_metrics["repeat_customer"].value_counts().reindex([0,1], fill_value=0)
        fig, ax = plt.subplots()
        ax.bar(["One-time","Repeat"], counts.values)
        ax.set_ylabel("Customers")
        st.pyplot(fig); plt.close(fig)
    st.write("**Customer-level metrics**")
    st.dataframe(cust_metrics.sort_values("total_spent", ascending=False), use_container_width=True)
    st.download_button("Download customer analysis CSV", cust_metrics.to_csv(index=False).encode("utf-8"), "customer_analysis.csv", "text/csv")

with tab3:
    st.subheader("Product and category performance")
    product_summary = data.groupby(["category","brand"], dropna=False).agg(
        order_rows=("order_id","count"), units_sold=("quantity","sum"),
        revenue=("revenue","sum"), unique_customers=("customer_id","nunique")
    ).reset_index().sort_values("revenue", ascending=False)
    st.dataframe(product_summary, use_container_width=True)
    cat = data.groupby("category", dropna=False)["revenue"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots()
    cat.plot(kind="bar", ax=ax)
    ax.set_ylabel("Revenue"); ax.set_xlabel("Category"); fig.tight_layout()
    st.pyplot(fig); plt.close(fig)
    st.download_button("Download product summary CSV", product_summary.to_csv(index=False).encode("utf-8"), "product_summary.csv", "text/csv")

with tab4:
    st.subheader("Repeat-purchase analysis")
    st.info("This module calculates repeat-customer status from observed completed orders. It is an analytical baseline, not a validated future-purchase prediction model.")
    st.write("Repeat customer = customer with at least 2 distinct completed orders in the available dataset.")
    repeat_by_category = data.groupby("category").agg(
        customers=("customer_id","nunique"),
        revenue=("revenue","sum"),
        orders=("order_id","nunique")
    ).reset_index()
    st.dataframe(repeat_by_category, use_container_width=True)
    st.write("**Repeat vs one-time spending distribution**")
    plot_df = cust_metrics.copy()
    fig, ax = plt.subplots()
    groups = [plot_df.loc[plot_df.repeat_customer==0, "total_spent"].dropna(),
              plot_df.loc[plot_df.repeat_customer==1, "total_spent"].dropna()]
    if any(len(g) for g in groups):
        ax.boxplot(groups, tick_labels=["One-time","Repeat"])
        ax.set_ylabel("Total spend")
        st.pyplot(fig); plt.close(fig)
    st.caption("For a true predictive model, define a historical feature cutoff and a future label window, then validate with a time-based split. Do not use future order counts as model inputs.")

with tab5:
    st.subheader("Data quality checks")
    dq = []
    for name, frame in [("Customers", customers), ("Orders", orders_all), ("Products", products)]:
        dq.append({"Table":name, "Rows":len(frame), "Columns":len(frame.columns),
                   "Missing cells":int(frame.isna().sum().sum()), "Duplicate rows":int(frame.duplicated().sum())})
    st.dataframe(pd.DataFrame(dq), use_container_width=True)
    st.write("**Missing values by column**")
    for name, frame in [("Customers", customers), ("Orders", orders_all), ("Products", products)]:
        with st.expander(name):
            miss = frame.isna().sum().rename("missing_count").to_frame()
            miss["missing_percent"] = (miss["missing_count"]/max(len(frame),1)*100).round(2)
            st.dataframe(miss, use_container_width=True)
    st.warning("Review negative quantities, invalid dates, impossible signup-to-order intervals, inconsistent discounts, unmatched IDs, and cancelled/returned orders before modelling.")

st.divider()
st.caption("Beauty & Wellness Customer Analytics • Built with Python and Streamlit")
