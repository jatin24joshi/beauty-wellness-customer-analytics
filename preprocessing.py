import pandas as pd
import numpy as np

DATE_COLUMNS = {"signup_date", "order_date", "created_at", "updated_at"}
NUMERIC_COLUMNS = {
    "quantity", "unit_price", "discount", "revenue", "price",
    "rating", "amount", "total_amount"
}
CATEGORY_MAPS = {
    "order_status": {
        "complete": "completed",
        "completed": "completed",
        "canceled": "cancelled",
        "cancelled": "cancelled"
    }
}

def profile_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Return one row per column with data quality information."""
    rows = []
    for col in df.columns:
        s = df[col]
        rows.append({
            "column": col,
            "data_type": str(s.dtype),
            "missing_count": int(s.isna().sum()),
            "missing_percent": round(float(s.isna().mean() * 100), 2),
            "unique_values": int(s.nunique(dropna=True))
        })
    return pd.DataFrame(rows)

def clean_dataset(
    source: pd.DataFrame,
    dataset_name: str = "dataset",
    remove_exact_duplicates: bool = True,
    normalize_text: bool = True,
    detect_outliers: bool = True
):
    """Clean a copy of a DataFrame and return (cleaned_df, audit_summary)."""
    df = source.copy()
    rows_before = len(df)
    missing_before = int(df.isna().sum().sum())
    duplicates_before = int(df.duplicated().sum())

    # Standardize column labels for predictable processing.
    df.columns = (
        df.columns.astype(str).str.strip().str.lower()
          .str.replace(r"\s+", "_", regex=True)
          .str.replace(r"[^a-z0-9_]", "", regex=True)
    )

    # Standardize text values without converting missing values to strings.
    if normalize_text:
        text_cols = df.select_dtypes(include=["object", "string"]).columns
        for col in text_cols:
            df[col] = df[col].astype("string").str.strip()
            df[col] = df[col].str.replace(r"\s+", " ", regex=True)
            if col in {"category", "order_status"}:
                df[col] = df[col].str.lower()

    # Parse recognized dates; invalid values become NaT and remain measurable.
    for col in DATE_COLUMNS.intersection(df.columns):
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # Convert known numeric columns; invalid strings become NaN for review.
    for col in NUMERIC_COLUMNS.intersection(df.columns):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Map known aliases only where the business definition is clear.
    for col, mapping in CATEGORY_MAPS.items():
        if col in df.columns:
            df[col] = df[col].astype("string").str.lower().replace(mapping)

    if remove_exact_duplicates:
        df = df.drop_duplicates().copy()

    # Add flags; do not automatically delete unusual values.
    flagged_outliers = 0
    if detect_outliers:
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        for col in numeric_cols:
            non_null = df[col].dropna()
            if len(non_null) >= 4 and non_null.nunique() > 1:
                q1 = non_null.quantile(0.25)
                q3 = non_null.quantile(0.75)
                iqr = q3 - q1
                if iqr > 0:
                    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                    flag_col = f"{col}_outlier_flag"
                    df[flag_col] = df[col].notna() & ~df[col].between(low, high)
                    flagged_outliers += int(df[flag_col].sum())

    # General issue flags for common business fields.
    issue_flags = []
    if "quantity" in df.columns:
        issue_flags.append(df["quantity"].notna() & (df["quantity"] <= 0))
    if "unit_price" in df.columns:
        issue_flags.append(df["unit_price"].notna() & (df["unit_price"] < 0))
    if "price" in df.columns:
        issue_flags.append(df["price"].notna() & (df["price"] < 0))
    if "discount" in df.columns:
        # Discount scale differs by source; only flag negative values generically.
        issue_flags.append(df["discount"].notna() & (df["discount"] < 0))
    if issue_flags:
        df["business_rule_issue"] = np.logical_or.reduce(issue_flags)

    summary = {
        "dataset": dataset_name,
        "rows_before": rows_before,
        "rows_after": len(df),
        "exact_duplicates_before": duplicates_before,
        "duplicates_removed": rows_before - len(df) if remove_exact_duplicates else 0,
        "missing_cells_before": missing_before,
        "missing_cells_after": int(df.isna().sum().sum()),
        "outlier_flags_created": flagged_outliers,
        "columns_after": len(df.columns)
    }
    return df, summary

def build_cleaning_summary(summaries):
    return pd.DataFrame(summaries)

def safe_merge(left, right, key):
    """Left join with validation when the right side should have unique keys."""
    if key not in left.columns or key not in right.columns:
        raise KeyError(f"Join key '{key}' must exist in both datasets.")
    duplicate_right_keys = int(right[key].duplicated().sum())
    if duplicate_right_keys:
        raise ValueError(
            f"Cannot safely join: right table has {duplicate_right_keys} duplicate '{key}' keys. "
            "Resolve key duplicates before joining."
        )
    merged = left.merge(right, on=key, how="left", validate="many_to_one", indicator=True)
    counts = merged["_merge"].value_counts().to_dict()
    report = {
        "join_key": key,
        "left_rows": len(left),
        "right_rows": len(right),
        "joined_rows": len(merged),
        "match_counts": {str(k): int(v) for k, v in counts.items()}
    }
    return merged.drop(columns="_merge"), report
