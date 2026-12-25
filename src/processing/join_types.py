from pyspark.sql.functions import broadcast
from pyspark.sql import SparkSession
spark = SparkSession.builder \
    .appName("JoinSparkSession") \
    .getOrCreate() 

spark.sparkContext.setLogLevel("ERROR")
df = spark.read.parquet(
    "/opt/project/data/processed/paysim/transactions.parquet"
)

transactions = df.select(
    "nameOrig",
    "amount",
    "type",
    "isFraud"
)
customers = df.select(
    df.nameOrig.alias("customer_id")
).distinct()
#boradcast join 
broadcast_result = transactions.join(
    broadcast(customers),
    transactions.nameOrig == customers.customer_id,
    "inner"
)
broadcast_result.explain("formatted")
spark.stop()