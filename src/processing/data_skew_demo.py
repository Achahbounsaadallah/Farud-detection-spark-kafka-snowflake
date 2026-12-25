from pyspark.sql import SparkSession
import pyspark.sql.functions as F 

spark = SparkSession.builder \
    .appName("Spark skew demo") \
    .getOrCreate() \
    
spark.sparkContext.setLogLevel("ERROR")
#1 here i Disable AQE temporarioly to obserce the skew clearly 
spark.conf.set("Spark.sql.adaptive.enabled","false")

#Avoid automatic boardcast for the baseline comparison 
spark.conf.set("spark.sql.autoBroadcastJoinThreshold","-1")

#use a manageable number of shuffle partitions 
spark.conf.set("spark.sql.shuffle.partitions","8")

#creat a skewed transactions table 
transactions = (
    spark.range(500000)
    .withColumnRenamed("id","transaction_id")
    .withColumn(
        "customer_id",
        F.when(
            F.col("transaction_id") < 400000,
            F.lit("HOT")
        ).otherwise(
            F.concat(
                F.lit("C"),
                (F.col("transaction_id") % 10000).cast("string")
            )
        )
    )
    .withColumn(
        "amount",
        (F.col("transaction_id") % 1000).cast("double")
    )
)

#Create the cumstomers diemnsion 
customers = (
    spark.range(10001)
    .withColumn(
        "customer_id",
        F.when(
            F.col("id") == 0,
            F.lit("HOT")
        ).otherwise(
            F.concat(
                F.lit("C"),
                (F.col("id") - 1).cast("string")

            )
        )
    )
    .withColumn("city",F.lit("Morocco"))
    .select("customer_id","city")
)

#3 check key distribution
transactions.groupby("customer_id") \
    .count() \
    .orderBy(F.desc("count")) \
    .show(10)

classic_result = transactions.join(
    customers,
    on="customer_id",
    how="inner"
)
classic_result.explain("formatted")
print("Classic join result:", classic_result.count())


# --------------------------------
# 1. Salt the transactions
# --------------------------------

N = 10

salted_transactions = transactions.withColumn(
    "salt",
    F.when(
        F.col("customer_id") == "HOT",
        F.pmod(
            F.xxhash64("transaction_id"),
            F.lit(N)
        )
    ).otherwise(F.lit(0))
)

# --------------------------------
# 2. Replicate the hot customer
# --------------------------------

salted_customers = customers.withColumn(
    "salt",
    F.explode(
        F.when(
            F.col("customer_id") == "HOT",
            F.array(*[F.lit(i) for i in range(N)])
        ).otherwise(
            F.array(F.lit(0))
        )
    )
)

# --------------------------------
# 3. Join using customer_id and salt
# --------------------------------

salted_result = salted_transactions.join(
    salted_customers,
    on=["customer_id", "salt"],
    how="inner"
).drop("salt")

salted_result.explain("formatted")

print("Salted join result:", salted_result.count())
input("Appuie sur Entrée...")
spark.stop()