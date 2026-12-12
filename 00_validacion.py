from setup import get_spark, BRONZE_PATH, SILVER_PATH, GOLD_PATH
from pyspark.sql  import functions as F
spark = get_spark()


bronze = spark.read.format("delta").load(BRONZE_PATH)
silver = spark.read.format("delta").load(SILVER_PATH)
stats = spark.read.format("delta").load(f"{GOLD_PATH}/stats_rates")
latest = spark.read.format("delta").load(f"{GOLD_PATH}/latest_rates")


# 1. Bronze: una ingesta por corrida, ~166 filas cada una
(bronze.groupBy(F.substring("ingestion_timestamp",1,16).alias("ingesta"),"api_last_update")
 .count().orderBy("ingesta").show(truncate=False)
 )

#2 . Silver: no debe haber duplicados:
dups = (silver.groupBy("base_currency","target_currency","api_last_update")
        .count().filter("count > 1").count()
        )
print("Duplicados en silver:", dups) #debe ser 0

#3 Gold: La última ingesta debe ser de la corrida reciente:
latest.filter("target_currency = 'COP'").select("units_per_usd","api_last_update","ingestion_timestamp").show(truncate = False)

stats.filter("target_currency in ('COP','EURO')")\
     .select("target_currency","n_observations","first_rate","variation_pct")