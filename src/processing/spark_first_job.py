from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("FinancialDataPlatform")
    .getOrCreate()
)
#desactiver les logs info et warn
spark.sparkContext.setLogLevel("ERROR")

df = spark.read.parquet(
    "/opt/project/data/processed/paysim/transactions.parquet"
)

print("Total rows:", df.count())

df.printSchema()

df.groupBy("type").count().show()
result = df.groupBy("type").agg(
    F.count("*").alias("Total_transactions"),
    F.sum("amount").alias("Total_by_type"),
    F.avg("amount").alias("Average_by_type"),
    F.sum("isFraud").alias("Fraud_count")
)
result.explain("formatted")

result.show()

spark.stop()