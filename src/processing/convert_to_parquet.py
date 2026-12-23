from pathlib import Path
import duckdb

INPUT_PATH = Path(
    "data/raw/paysim/PS_20174392719_1491204439457_log.csv"
)
OUTPUT_PATH = Path(
    "data/processed/paysim/transactions.parquet"
)
if not INPUT_PATH.exists():
    raise FileNotFoundError(INPUT_PATH)
OUTPUT_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)

#convert windows paths into sql friendly paths 
#resolve rendre le chemin absolu donc de D: ....
#as_posix() change le \ a /
input_sql = INPUT_PATH.resolve().as_posix()
output_sql = OUTPUT_PATH.resolve().as_posix()

con = duckdb.connect()
print("Starting csv to parquet conversion...")
con.execute(f"""
    COPY(
       SELECT *
       from read_csv_auto('{input_sql}',header=True)  
    )
    TO '{output_sql}'
    (format parquet,compression zstd)
""")
print("#"*10,"conversion completed successfully","#"*10)
#verrify the generated parquet file 
result = con.execute(
    f'''
      select count(*) from read_parquet('{output_sql}')
    '''
).fetchone()
print("total rows in parquet :",result[0])

#verification de schema 
schema = con.execute(f"""
   describe select * from read_parquet('{output_sql}')
""").fetchdf()
print("Parquet schema:")
print(schema[["column_name","column_type"]])

con.close()
