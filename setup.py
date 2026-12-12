import os, sys
from dotenv import load_dotenv 

STORAGE_ACCOUNT = "adlsnataliamendieta"
CONTAINER = "medallion-fx"
BASE_PATH = f"abfss://{CONTAINER}@{STORAGE_ACCOUNT}.dfs.core.windows.net"
BRONZE_PATH = f"{BASE_PATH}/bronze"
SILVER_PATH = f"{BASE_PATH}/silver"
GOLD_PATH = f"{BASE_PATH}/gold"

def get_spark():
    load_dotenv()
    os.environ["HADOOP_HOME"] = r"C:\hadoop"
    os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    key = os.getenv("AZURE_STORAGE_KEY")
    if not key:
        raise RuntimeError("Falta AZURE_STORAGE_KEY en el archivo .env")

    from pyspark.sql import SparkSession
    from delta import configure_spark_with_delta_pip

    java_ssl = "-Djavax.net.ssl.trustStore=NUL -Djavax.net.ssl.trustStoreType=WINDOWS-ROOT"
    builder = (SparkSession.builder
        .master("local[*]")
        .appName("MedallionFX")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config(f"spark.hadoop.fs.azure.account.key.{STORAGE_ACCOUNT}.dfs.core.windows.net", key)
        .config("spark.driver.extraJavaOptions", java_ssl)
        .config("spark.executor.extraJavaOptions", java_ssl))

    return configure_spark_with_delta_pip(
        builder, extra_packages=["org.apache.hadoop:hadoop-azure:3.5.0"]
    ).getOrCreate()