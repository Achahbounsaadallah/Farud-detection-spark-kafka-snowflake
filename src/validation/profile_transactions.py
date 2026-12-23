from pathlib import Path
import pandas as pd
import duckdb 

FILE_PATH = Path(
    "data/raw/paysim/PS_20174392719_1491204439457_log.csv"
)

CHUNK_SIZE = 250000
#le chunk  c est pour que on veut filtrer partie par partie pour eviter de surcharger la ram
if not FILE_PATH.exists():
    raise FileNotFoundError(FILE_PATH)

total_rows = 0
null_counts = None 
type_counts = {}
fraud_counts = {}
flagged_counts = {}

amount_sum = 0.0
amount_count = 0
amount_min = float("inf")
amount_max = float("-inf")

step_min = float("inf")
step_max = float("-inf")

for chunk in pd.read_csv(FILE_PATH,chunksize=CHUNK_SIZE):
    total_rows += len(chunk)
    if null_counts is None:
        #une initialization pour notre serie des null car au debut il est "None" 
        null_counts = pd.Series(0,index=chunk.columns)
    null_counts += chunk.isnull().sum()
    type_counts_chunk = chunk["type"].value_counts()
    for key,value in type_counts_chunk.items():
        type_counts[key] = type_counts.get(key,0) + value

    flagged_chunk = chunk["isFlaggedFraud"].value_counts()
    for k,v in flagged_chunk.items():
        flagged_counts[k] = flagged_counts.get(k,0) + v

    fraud_chunk = chunk["isFraud"].value_counts()
    for k,v in fraud_chunk.items():
        fraud_counts[k] = fraud_counts.get(k,0) + v

    amounts = pd.to_numeric(chunk["amount"],errors="coerce")
    amount_sum += amounts.sum()
    amount_count += amounts.count()#nombre de lignes non null None on peut l appliuqer sur une df et donne le resultats sous format d une dic 
    amount_min = min(amount_min,amounts.min())
    amount_max = max(amount_max,amounts.max())

    step_min = min(step_min,chunk["step"].min())
    step_max = max(step_max,chunk["step"].max())

#partie de l implementation de duckdb 
con = duckdb.connect()
csv_path = FILE_PATH.resolve().as_posix()
#.resolve() affiche le path complete de la racine 
# et pour as_posix() il transforme la path d une format de windows "\"" a une le forme acceptable pour sql "/"

con.execute(f"""
    create view transactions as 
    select * from read_csv_auto('{csv_path}')
""")
distinct_accounts = con.execute("""
    select count(distinct nameOrig) from transactions
""").fetchone()[0]
distinct_destinations = con.execute(""" 
    select count(distinct nameDest) from transactions
""").fetchone()[0]
deplicate_rows = con.execute("""
        select count(*) - (select count(*) from (select distinct * from transactions))
        from transactions
""").fetchone()[0]
total, unique = con.execute("""
    SELECT
        (SELECT COUNT(*) FROM transactions) AS total_rows,
        (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM transactions)) AS unique_rows
""").fetchone()

print(f"Total  : {total}")
print(f"Unique : {unique}")
print(f"Diff   : {total - unique}")

con.close()


#affichage des resultats
print("\n========== DATASET PROFILE ==========")

print("Total rows:", total_rows)
print("File size (MB):", round(FILE_PATH.stat().st_size / 1024**2, 2))

print("\n========== NULL VALUES ==========")
print(null_counts)

print("\n========== TRANSACTION TYPES ==========")
print(type_counts)

print("\n========== FRAUD DISTRIBUTION ==========")
print(fraud_counts)

print("\n========== FLAGGED FRAUD ==========")
print(flagged_counts)

print("\n========== AMOUNT STATISTICS ==========")
print("Minimum:", amount_min)
print("Maximum:", amount_max)
print("Average:", amount_sum / amount_count)

print("\n========== TIME RANGE ==========")
print("Minimum step:", step_min)
print("Maximum step:", step_max)

print("\n========== ACCOUNTS ==========")
print("Unique origin accounts:", distinct_accounts)
print("Unique destination accounts:", distinct_destinations)

print("\n========== DUPLICATES ==========")
print("Exact duplicate rows:", deplicate_rows)

