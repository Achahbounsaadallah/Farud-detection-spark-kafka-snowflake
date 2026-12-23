from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("PaySimPartitioning") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

df = spark.read.parquet(
    "/opt/project/data/processed/paysim/transactions.parquet"
)

# 1. Nombre initial de partitions
print("Initial:", df.rdd.getNumPartitions())

# 2. Repartition
df_repartitioned = df.repartition(4)

print("After repartition:", df_repartitioned.rdd.getNumPartitions())

# 3. Coalesce
df_coalesced = df_repartitioned.coalesce(2)

print("After coalesce:", df_coalesced.rdd.getNumPartitions())

# 4. Exécuter le traitement
df_coalesced.groupBy("type").count().show()

spark.stop()