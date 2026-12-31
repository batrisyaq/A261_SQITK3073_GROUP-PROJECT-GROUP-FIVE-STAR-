import re
import sqlite3
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "telco_retention.sqlite3"
KAGGLE_DATASET = "aadityabansalcodes/telecommunications-industry-customer-churn-dataset"
TABLE_NAMES = ["demographics", "location", "population", "services", "status"]


class MissingTablesError(Exception):
    def __init__(self, missing):
        super().__init__(f"Missing tables: {', '.join(missing)}")
        self.missing = missing


TABLE_COLUMNS = {
    "demographics": [
        "customer_id",
        "gender",
        "age",
        "senior_citizen",
        "married",
        "dependents",
        "number_of_dependents",
    ],
    "location": ["customer_id", "country", "state", "city", "zip_code", "latitude", "longitude"],
    "population": ["zip_code", "population"],
    "services": [
        "customer_id",
        "tenure_months",
        "phone_service",
        "avg_monthly_long_distance_charges",
        "multiple_lines",
        "internet_service",
        "internet_type",
        "avg_monthly_gb_download",
        "online_security",
        "online_backup",
        "device_protection",
        "premium_tech_support",
        "streaming_tv",
        "streaming_movies",
        "streaming_music",
        "unlimited_data",
        "contract",
        "paperless_billing",
        "payment_method",
        "monthly_charge",
        "monthly_charge_clean",
        "total_charges",
        "total_refunds",
        "total_extra_data_charges",
        "total_long_distance_charges",
        "total_revenue",
        "number_of_referrals",
        "referred_a_friend",
    ],
    "status": [
        "customer_id",
        "customer_status",
        "churn_label",
        "churn_value",
        "churn_score",
        "satisfaction_score",
        "churn_category",
        "churn_reason",
    ],
}

SHORTER_COLUMN_NAMES = {
    "tenure_in_months": "tenure_months",
    "device_protection_plan": "device_protection",
}

STANDARD_CONTRACTS = {
    "month-to-month": "Month-to-Month",
    "one year": "One Year",
    "two year": "Two Year",
}
STANDARD_INTERNET_TYPES = {
    "fiber optic": "Fibre Optic",
    "fibre optic": "Fibre Optic",
    "cable": "Cable",
    "dsl": "DSL",
}

DISPLAY_NAMES = {
    "contract": {"Month-to-Month": "No Contract Monthly Plan"},
    "internet_type": {"None": "Without Internet Service"},
    "customer_status": {"Joined": "Newly Joined"},
}

TENURE_BANDS = ["0–6m", "7–12m", "13–24m", "25–48m", "49–72m"]


def download_kaggle_files():
    import kagglehub

    folder = Path(kagglehub.dataset_download(KAGGLE_DATASET))
    return [(path.name, path.read_bytes()) for path in sorted(folder.rglob("*")) if path.is_file()]


def read_sheets(filename, content):
    name = filename.lower()
    if name.endswith(".csv"):
        try:
            return {name: pd.read_csv(BytesIO(content))}
        except UnicodeDecodeError:
            return {name: pd.read_csv(BytesIO(content), encoding="latin1")}
    if name.endswith(".xlsx"):
        sheets = pd.read_excel(BytesIO(content), sheet_name=None)
        return {f"{name} {sheet_name.lower()}": sheet for sheet_name, sheet in sheets.items()}
    return {}


def standardise_column_name(name):
    name = re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")
    return SHORTER_COLUMN_NAMES.get(name, name)


def read_raw_tables(files):
    tables = {}
    for filename, content in files:
        for sheet_name, sheet in read_sheets(filename, content).items():
            for table_name in TABLE_NAMES:
                if table_name in sheet_name:
                    tables[table_name] = sheet.rename(columns=standardise_column_name)

    missing = [name for name in TABLE_NAMES if name not in tables]
    if missing:
        raise MissingTablesError(missing)
    return tables


def to_number(column):
    return pd.to_numeric(column, errors="coerce")


def to_yes_no(column):
    is_yes = column.astype(str).str.strip().str.lower().isin(["yes", "y", "1", "true"])
    return np.where(is_yes, "Yes", "No")


def to_text(column, default):
    return column.astype("string").str.strip().replace("", None).fillna(default).astype(str)


def to_standard_name(column, standard_names, default):
    text = to_text(column, default)
    return text.str.lower().map(standard_names).fillna(text)


def clean_demographics(table):
    table["age"] = to_number(table["age"])
    table["age"] = table["age"].fillna(table["age"].median())
    table["number_of_dependents"] = to_number(table["number_of_dependents"]).fillna(0).astype(int)
    table["gender"] = to_text(table["gender"], "Unknown")
    for column in ["senior_citizen", "married", "dependents"]:
        table[column] = to_yes_no(table[column])
    return table


def clean_location(table):
    for column in ["country", "state", "city", "zip_code"]:
        table[column] = to_text(table[column], "Unknown")
    return table


def clean_population(table):
    table["zip_code"] = to_text(table["zip_code"], "Unknown")
    population = table["population"].astype(str).str.replace(",", "")
    table["population"] = to_number(population)
    return table.drop_duplicates("zip_code")


def clean_services(table):
    number_columns = [
        "avg_monthly_long_distance_charges",
        "avg_monthly_gb_download",
        "monthly_charge",
        "total_refunds",
        "total_extra_data_charges",
        "total_long_distance_charges",
        "total_revenue",
    ]
    whole_number_columns = ["tenure_months", "number_of_referrals"]
    yes_no_columns = [
        "phone_service",
        "multiple_lines",
        "internet_service",
        "online_security",
        "online_backup",
        "device_protection",
        "premium_tech_support",
        "streaming_tv",
        "streaming_movies",
        "streaming_music",
        "unlimited_data",
        "paperless_billing",
        "referred_a_friend",
    ]
    for column in number_columns:
        table[column] = to_number(table[column]).fillna(0)
    for column in whole_number_columns:
        table[column] = to_number(table[column]).fillna(0).astype(int)
    for column in yes_no_columns:
        table[column] = to_yes_no(table[column])

    table["contract"] = to_standard_name(table["contract"], STANDARD_CONTRACTS, "Month-to-Month")
    table["internet_type"] = to_standard_name(table["internet_type"], STANDARD_INTERNET_TYPES, "None")
    table["payment_method"] = to_text(table["payment_method"], "Unknown")
    table["monthly_charge_clean"] = table["monthly_charge"].clip(lower=0)

    estimated_total = table["monthly_charge_clean"] * table["tenure_months"]
    table["total_charges"] = to_number(table["total_charges"]).fillna(estimated_total)
    return table


def clean_status(table):
    table["customer_status"] = to_text(table["customer_status"], "Stayed").str.title()
    is_churned = table["customer_status"] == "Churned"
    table["churn_value"] = is_churned.astype(int)
    table["churn_label"] = np.where(is_churned, "Yes", "No")
    table["churn_score"] = to_number(table["churn_score"])
    table["satisfaction_score"] = to_number(table["satisfaction_score"])
    table["churn_category"] = to_text(table["churn_category"], "Other").where(is_churned, "")
    table["churn_reason"] = to_text(table["churn_reason"], "Not Specified").where(is_churned, "")
    return table


CLEANING_STEPS = {
    "demographics": clean_demographics,
    "location": clean_location,
    "population": clean_population,
    "services": clean_services,
    "status": clean_status,
}


def clean_tables(raw_tables):
    tables = {}
    for name, clean_table in CLEANING_STEPS.items():
        table = raw_tables[name].copy()
        if "customer_id" in table.columns:
            table["customer_id"] = table["customer_id"].astype(str).str.strip()
            table = table.drop_duplicates("customer_id")
        tables[name] = clean_table(table)[TABLE_COLUMNS[name]]
    return tables


def summarise_data_quality(source, raw_tables, tables):
    quarters = raw_tables["status"].get("quarter", pd.Series(dtype=str)).dropna().unique()
    return {
        "source": source,
        "period": f"{', '.join(quarters)} snapshot" if len(quarters) else "Single-quarter snapshot",
        "duplicates_removed": len(raw_tables["status"]) - len(tables["status"]),
        "blank_bills_filled": int(to_number(raw_tables["services"]["total_charges"]).isna().sum()),
        "negative_bills_corrected": int((tables["services"]["monthly_charge"] < 0).sum()),
    }


def save_tables(tables, audit, connection):
    for name, table in tables.items():
        table.to_sql(name, connection, if_exists="replace", index=False)
    pd.DataFrame([audit]).to_sql("data_audit", connection, if_exists="replace", index=False)


def join_tables(connection):
    customers = pd.read_sql_query(
        """
        SELECT *
        FROM status
        JOIN services USING (customer_id)
        JOIN demographics USING (customer_id)
        LEFT JOIN location USING (customer_id)
        LEFT JOIN population USING (zip_code)
        ORDER BY status.rowid
        """,
        connection,
    )
    return add_display_columns(customers)


def add_display_columns(customers):
    customers = customers.replace(DISPLAY_NAMES)
    customers["tenure_band"] = pd.cut(
        customers["tenure_months"],
        bins=[-1, 6, 12, 24, 48, 999],
        labels=TENURE_BANDS,
    )
    return customers


def load_customers(mode, uploaded_files=None):
    if mode == "kaggle":
        files = download_kaggle_files()
        source = "Kaggle"
        database = DB_PATH
    else:
        files = uploaded_files
        source = f"Manual upload ({len(files)} files)"
        database = ":memory:"

    raw_tables = read_raw_tables(files)
    tables = clean_tables(raw_tables)
    audit = summarise_data_quality(source, raw_tables, tables)

    connection = sqlite3.connect(database)
    save_tables(tables, audit, connection)
    customers = join_tables(connection)
    connection.close()

    audit["table_rows"] = {name: len(table) for name, table in tables.items()}
    return customers, audit
