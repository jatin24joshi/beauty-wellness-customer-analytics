import streamlit as st
import pandas as pd
import json
from pathlib import Path
from io import BytesIO
from preprocessing import clean_dataset, profile_dataset, build_cleaning_summary, safe_merge

st.set_page_config(page_title="Beauty & Wellness Data Cleaner", page_icon="🧴", layout="wide")

st.title("🧴 Beauty & Wellness Customer Analytics")
st.subheader("Week 3 — Data Cleaning & Preprocessing Pipeline")
st.write("Upload your Customers, Orders and Products CSV files, inspect data quality, clean records and download the processed outputs.")

with st.sidebar:
    st.header("Pipeline settings")
    remove_exact_duplicates = st.checkbox("Remove exact duplicate rows", value=True)
    normalize_text = st.checkbox("Standardize text columns", value=True)
    flag_outliers = st.checkbox("Detect outliers using IQR", value=True)
    st.caption("Outliers are flagged for review; they are not automatically deleted.")
    st.divider()
    st.info("Use the sample CSV files in data/sample to test the application.")

tabs = st.tabs(["Upload & Profile", "Clean Data", "Join Tables", "About"])

with tabs[0]:
    st.header("1. Upload datasets")
    c1, c2, c3 = st.columns(3)
    with c1:
        customers_file = st.file_uploader("Customers CSV", type=["csv"], key="customers")
    with c2:
        orders_file = st.file_uploader("Orders CSV", type=["csv"], key="orders")
    with c3:
        products_file = st.file_uploader("Products CSV", type=["csv"], key="products")

    datasets = {}
    for name, uploaded in [("customers", customers_file), ("orders", orders_file), ("products", products_file)]:
        if uploaded is not None:
            try:
                datasets[name] = pd.read_csv(uploaded)
            except Exception as exc:
                st.error(f"Could not read {name} file: {exc}")

    if datasets:
        st.success(f"Loaded {len(datasets)} dataset(s).")
        for name, df in datasets.items():
            st.markdown(f"### {name.title()} — {df.shape[0]} rows × {df.shape[1]} columns")
            a, b, c, d = st.columns(4)
            a.metric("Rows", f"{len(df):,}")
            b.metric("Columns", len(df.columns))
            c.metric("Missing cells", int(df.isna().sum().sum()))
            d.metric("Exact duplicates", int(df.duplicated().sum()))
            with st.expander(f"Preview {name}"):
                st.dataframe(df.head(20), width="stretch")
            with st.expander(f"Data quality profile — {name}"):
                st.dataframe(profile_dataset(df), width="stretch")
    else:
        st.info("Upload one or more CSV files to begin.")

with tabs[1]:
    st.header("2. Clean and preprocess")
    if not datasets:
        st.warning("Upload at least one dataset in the first tab.")
    else:
        if st.button("Run cleaning pipeline", type="primary"):
            cleaned = {}
            summaries = []
            for name, df in datasets.items():
                result, detail = clean_dataset(
                    df,
                    dataset_name=name,
                    remove_exact_duplicates=remove_exact_duplicates,
                    normalize_text=normalize_text,
                    detect_outliers=flag_outliers
                )
                cleaned[name] = result
                summaries.append(detail)
            st.session_state["cleaned_data"] = cleaned
            st.session_state["cleaning_summary"] = pd.DataFrame(summaries)
            st.success("Cleaning pipeline completed. Review the summary and download the results below.")

    if "cleaned_data" in st.session_state:
        summary = st.session_state["cleaning_summary"]
        st.subheader("Cleaning summary")
        st.dataframe(summary, width="stretch")
        st.subheader("Cleaned dataset previews")
        for name, df in st.session_state["cleaned_data"].items():
            with st.expander(f"{name.title()} — cleaned data"):
                st.dataframe(df.head(30), width="stretch")
                st.download_button(
                    f"Download {name}_clean.csv",
                    data=df.to_csv(index=False).encode("utf-8"),
                    file_name=f"{name}_clean.csv",
                    mime="text/csv",
                    key=f"download_{name}"
                )
        csv_summary = summary.to_csv(index=False).encode("utf-8")
        st.download_button("Download cleaning summary CSV", csv_summary,
                           "cleaning_summary.csv", "text/csv")

        # Bundle all outputs
        buffer = BytesIO()
        import zipfile
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, df in st.session_state["cleaned_data"].items():
                zf.writestr(f"{name}_clean.csv", df.to_csv(index=False))
            zf.writestr("cleaning_summary.csv", summary.to_csv(index=False))
            zf.writestr("pipeline_notes.txt",
                        "Outliers are flagged, not automatically removed. Review all quality flags before analysis.")
        st.download_button("⬇ Download all cleaned files (ZIP)", buffer.getvalue(),
                           "beauty_wellness_cleaned_outputs.zip", "application/zip",
                           type="primary")

with tabs[2]:
    st.header("3. Combine datasets")
    if "cleaned_data" not in st.session_state:
        st.info("Run the cleaning pipeline first.")
    else:
        cleaned = st.session_state["cleaned_data"]
        if "orders" in cleaned and "customers" in cleaned:
            if st.button("Join Orders + Customers"):
                joined, report = safe_merge(cleaned["orders"], cleaned["customers"], "customer_id")
                st.session_state["orders_customers_joined"] = joined
                st.session_state["join_report"] = report
            if "orders_customers_joined" in st.session_state:
                st.write(st.session_state["join_report"])
                st.dataframe(st.session_state["orders_customers_joined"].head(50), width="stretch")
                st.download_button("Download joined dataset",
                    st.session_state["orders_customers_joined"].to_csv(index=False).encode("utf-8"),
                    "orders_customers_joined.csv", "text/csv")
        else:
            st.warning("Upload and clean both Orders and Customers to use this feature.")
        if "orders" in cleaned and "products" in cleaned:
            if st.button("Join Orders + Products"):
                joined, report = safe_merge(cleaned["orders"], cleaned["products"], "product_id")
                st.session_state["orders_products_joined"] = joined
                st.session_state["join_products_report"] = report
            if "orders_products_joined" in st.session_state:
                st.write(st.session_state["join_products_report"])
                st.dataframe(st.session_state["orders_products_joined"].head(50), width="stretch")
                st.download_button("Download orders-products dataset",
                    st.session_state["orders_products_joined"].to_csv(index=False).encode("utf-8"),
                    "orders_products_joined.csv", "text/csv")

with tabs[3]:
    st.header("About this software")
    st.markdown("""
    **Purpose:** Prepare beauty and wellness customer, order and product data for analysis and machine learning.

    **Included checks**
    - Missing-value profiling
    - Exact duplicate detection and optional removal
    - Text trimming and category/status normalization
    - Date and numeric type conversion for recognized fields
    - IQR-based outlier flags for numeric columns
    - CSV exports and cleaning audit summary

    **Important:** This tool does not know the business meaning of every field. Review flagged records, confirm discount units and revenue definitions, and keep an unchanged copy of your raw data.
    """)
    st.caption("Version 1.0 | Python + Pandas + Streamlit")
