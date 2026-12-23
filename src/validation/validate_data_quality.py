
from pathlib import Path
import pandas as pd
import duckdb
import numpy as np

# 1. Configuration

FILE_PATH = Path(
    "data/raw/paysim/PS_20174392719_1491204439457_log.csv"
)

EXPECTED_COLUMNS = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
    "isFlaggedFraud",
]

VALID_TYPES = {
    "PAYMENT",
    "CASH_OUT",
    "CASH_IN",
    "TRANSFER",
    "DEBIT",
}

NUMERIC_COLUMNS = [
    "step",
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
    "isFlaggedFraud",
]

if not FILE_PATH.exists():
    raise FileNotFoundError(FILE_PATH)
df = pd.read_csv(FILE_PATH)
print("Dataset loaded succesfuly:",len(df),"rows")

print("Schema validation",100*"#")

missing_columns = set(EXPECTED_COLUMNS) - set(df.columns)
unexpected_columns = set(df.columns) - set(EXPECTED_COLUMNS)

print("Missing columns :",missing_columns)
print("Unexpected colums :",unexpected_columns)

print("validation des donnees numerics",100*"#")
for column in NUMERIC_COLUMNS:
    converted = pd.to_numeric(df[column],errors="coerce")
    invalid_count = (
        converted.isna().sum() - df[column].isna().sum()
    )
    print(f"{column}: invalid numeric values = {invalid_count}")
print("\n========== DOMAIN VALIDATION ==========")

print(
    "Invalid transaction types:",
    (~df["type"].isin(VALID_TYPES)).sum()
)

print(
    "Invalid isFraud values:",
    (~df["isFraud"].isin([0, 1])).sum()
)

print(
    "Invalid isFlaggedFraud values:",
    (~df["isFlaggedFraud"].isin([0, 1])).sum()
)

#Range validation 

for column in [
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest"    
]:
   invalide_count = (df[column] < 0).sum()
   print(f"{column} : negative values = {invalide_count}")

print("Invalid step values :",((df["step"] < 1) | (df["step"] > 743)).sum())

print("Business Data validation",100*"#")

debit_types = ["PAYMENT","TRANSFER","CASH_OUT","DEBIT"]
debit_df = df[df["type"].isin(debit_types)]
expected_balance = (debit_df["oldbalanceOrg"] - debit_df["amount"])
origin_mismatch = (
    (expected_balance - debit_df["newbalanceOrig"]).abs() > 0.01
)

print("Origin balance mismatches :",origin_mismatch.sum())


#for CASH_IN ,compare the credited origin balance
cash_in_df = df[df["type"] == "CASH_IN"]
expected_cash_in_balance = (cash_in_df["oldbalanceOrg"] + cash_in_df["amount"])
cash_in_mismatch = (
    (expected_cash_in_balance - cash_in_df["newbalanceOrig"]).abs() > 0.01
)
print("cash_in balance mismatches :",cash_in_mismatch.sum())

print("Total rows checked:",len(df))
print("Total colums checked = ",len(df.columns))

#this part is a diagnostic part for mismatch analysis oldbalance - amount != 0 (on remplace != 0 par > 0.01 par ce que les donnees sont float et les calcules binaire proche de 0 sont imprecies)
print("-------Origin mismatch analysis","#"*100)
origin_diagnostics = debit_df[
    ["type","isFraud","amount","oldbalanceOrg","newbalanceOrig"]
].copy()

origin_diagnostics["expected_balance"] = (
    origin_diagnostics["oldbalanceOrg"] - origin_diagnostics["amount"]
)
origin_diagnostics["difference"] = (
    origin_diagnostics["newbalanceOrig"] - origin_diagnostics["expected_balance"]
)
origin_diagnostics["is_mismatch"] = (
    origin_diagnostics["difference"].abs() > 0.01
)

summary = origin_diagnostics.groupby("type").agg(
    total_transactions=("is_mismatch","size"),
    mismatches=("is_mismatch","sum")
)
summary["mismatch_percentage"] = (
    summary["mismatches"] / summary["total_transactions"] * 100
)
print(summary)

print("-------Mismatsh by fraud label",100*"#")
fraud_sammary = origin_diagnostics.groupby("isFraud").agg(
    total_transactions=("is_mismatch","size"),
    mismatches=("is_mismatch","sum")
)
fraud_sammary["mismatch_percentage"] = (
    fraud_sammary["mismatches"] / fraud_sammary["total_transactions"] * 100
)
print(fraud_sammary)
# Display examples
print("\n========== MISMATCH EXAMPLES ==========")

print(
    origin_diagnostics[
        origin_diagnostics["is_mismatch"]
    ].head(10).to_string(index=False)
)
print(origin_diagnostics["is_mismatch"].head(10))

print("\n========== CASH_IN MISMATCH ANALYSIS ==========")

cash_in_diagnostics = cash_in_df[
    ["amount","oldbalanceOrg","newbalanceOrig"]
].copy()
cash_in_diagnostics["expected_balance"] = (
    cash_in_diagnostics["oldbalanceOrg"] + cash_in_diagnostics["amount"]
)
cash_in_diagnostics["difference"] = (
    cash_in_diagnostics["newbalanceOrig"] - cash_in_diagnostics["expected_balance"]
)
cash_in_diagnostics["is_mismatch"]=(
    cash_in_diagnostics["difference"].abs() > 0.01
)
print(
    cash_in_diagnostics[
        cash_in_diagnostics["is_mismatch"]
    ].head(10).to_string(index=False)
)


print("\n========== IMPROVED BUSINESS VALIDATION ==========")
#1 convert money values to  integer cents 
# this avoid floatingpoint comparison problems 
debit_df2 = df[
    df["type"].isin(["PAYMENT","TRANSFER","CASH_OUT","DEBIT"])
].copy()
old_cents = np.rint(
    debit_df2["oldbalanceOrg"] * 100
).astype("int64")
amount_cents = np.rint(
    debit_df2["amount"] * 100 
).astype("int64")
new_cents = np.rint(
    debit_df2["newbalanceOrig"] * 100
).astype("int64")

expected_cents = old_cents - amount_cents 
debit_df2["is_mismatch"] = (expected_cents != new_cents)
print(debit_df2.head())

print("#"*10,"Mismatches by transaction type",10*"#")
type_summary = debit_df2.groupby("type").agg(
    total_transactions = ("is_mismatch","size"),
    mismatches=("is_mismatch","sum")
)
type_summary["mismatch_percentage"]=(
    type_summary["mismatches"] / type_summary["total_transactions"] * 100
)
print(type_summary)

#check insufficient origin balance 
debit_df2["insufficient_balance"]=(
    debit_df2["amount"] > debit_df2["oldbalanceOrg"]
)
print("Insufficient balance grouped:",debit_df2["insufficient_balance"].value_counts())

#Analyse mismatches with insufficient balance 
mismatch_df = debit_df2[debit_df2["is_mismatch"]]
print("\n--- Mismatch causes ---")
print(
    mismatch_df["insufficient_balance"].value_counts()
)

#check wether new balance is 0 
print("\n--- Mismatches with zero final balance ---")
print(
    mismatch_df.groupby(["insufficient_balance"]).agg(
        total = ("is_mismatch","size"),
        zero_final_balance = (
            "newbalanceOrig",
            lambda x : (x == 0).sum()
        )
    )
)
print(mismatch_df)

# 6. Display unexplained examples
unexplained = mismatch_df[
    ~mismatch_df["insufficient_balance"]
]
print(
    unexplained[
        [
            "type",
            "isFraud",
            "amount",
            "oldbalanceOrg",
            "newbalanceOrig"
        ]
    ].head(15).to_string(index=False)
)

# 7. CASH_IN validation in integer cents

cash_in = df[df["type"] == "CASH_IN"].copy()

cash_in_old = np.rint(
    cash_in["oldbalanceOrg"] * 100
).astype("int64")

cash_in_amount = np.rint(
    cash_in["amount"] * 100
).astype("int64")

cash_in_new = np.rint(
    cash_in["newbalanceOrig"] * 100
).astype("int64")

cash_in_mismatch = (
    cash_in_old + cash_in_amount
) != cash_in_new

print("\n--- CASH_IN exact cent comparison ---")
print("Total CASH_IN:", len(cash_in))
print("Mismatches:", cash_in_mismatch.sum())




print("\n========== CASH_IN DIFFERENCE DISTRIBUTION ==========")

cash_in = df[df["type"] == "CASH_IN"].copy()

cash_in["expected_balance"] = (
    cash_in["oldbalanceOrg"] + cash_in["amount"]
)

cash_in["difference"] = (
    cash_in["newbalanceOrig"]
    - cash_in["expected_balance"]
)

cash_in["difference_cents"] = (
    cash_in["difference"] * 100
).round().astype("int64")

print(
    cash_in["difference_cents"]
    .value_counts()
    .sort_index()
    .head(20)
)

print("\nAbsolute difference statistics:")

print(
    cash_in["difference"]
    .abs()
    .describe(percentiles=[0.5, 0.9, 0.95, 0.99])
)


print("\n========== CASH_IN ANOMALY INVESTIGATION ==========")

# Most frequent differences
print("\n--- Most frequent differences ---")

print(
    cash_in["difference_cents"]
    .value_counts()
    .head(15)
)

# Categorize absolute differences
abs_diff = cash_in["difference"].abs()

conditions = [
    abs_diff == 0,
    (abs_diff > 0) & (abs_diff <= 0.01),
    (abs_diff > 0.01) & (abs_diff <= 1),
    (abs_diff > 1) & (abs_diff <= 100),
    abs_diff > 100
]

labels = [
    "Exact match",
    "Minor difference <= 0.01",
    "Difference between 0.01 and 1",
    "Difference between 1 and 100",
    "Large difference > 100"
]

cash_in["anomaly_category"] = "Other"

for condition, label in zip(conditions, labels):
    cash_in.loc[condition, "anomaly_category"] = label

print("\n--- Anomaly categories ---")

print(
    cash_in["anomaly_category"].value_counts()
)

# Show the 10 largest discrepancies
print("\n--- Largest discrepancies ---")

print(
    cash_in.assign(
        absolute_difference=abs_diff
    )
    .sort_values(
        "absolute_difference",
        ascending=False
    )[
        [
            "amount",
            "oldbalanceOrg",
            "newbalanceOrig",
            "expected_balance",
            "difference",
            "isFraud"
        ]
    ]
    .head(10)
    .to_string(index=False)
)

