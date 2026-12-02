"""
Glue PySpark job: raw CSV -> cleaned Parquet (curated layer).

Business logic:
- Drop rows with null or invalid values in required fields (id, event_ts, amount, customer)
- Cast types, derive date partition (dt)
- Deduplicate on id keeping latest event_ts
- Write Parquet partitioned by dt
"""
import sys
from pyspark.sql import Window, functions as F


def clean_data(df):
    """Transformations used by both the Glue job and unit tests."""
    required = ["id", "event_ts", "amount", "customer"]
    df = df.withColumn("event_ts", F.to_timestamp("event_ts"))
    df = df.withColumn("amount", F.col("amount").cast("double"))
    df = df.dropna(subset=required)
    df = df.withColumn("dt", F.to_date("event_ts"))

    tie_breakers = [
        F.col(column).asc_nulls_last()
        for column in sorted(df.columns)
        if column not in {"id", "event_ts"}
    ]
    latest_by_id = Window.partitionBy("id").orderBy(
        F.col("event_ts").desc(),
        *tie_breakers,
    )
    df = (
        df.withColumn("_row_number", F.row_number().over(latest_by_id))
        .filter(F.col("_row_number") == 1)
        .drop("_row_number")
    )
    return df


def main():
    from awsglue.context import GlueContext
    from awsglue.job import Job
    from awsglue.utils import getResolvedOptions
    from pyspark.context import SparkContext

    args = getResolvedOptions(sys.argv, ["JOB_NAME", "RAW_PATH", "CURATED_PATH"])
    sc = SparkContext()
    glue = GlueContext(sc)
    spark = glue.spark_session
    job = Job(glue)
    job.init(args["JOB_NAME"], args)

    raw = spark.read.option("header", "true").csv(args["RAW_PATH"])
    curated = clean_data(raw)

    (curated.write
        .mode("overwrite")
        .partitionBy("dt")
        .parquet(args["CURATED_PATH"]))

    job.commit()


if __name__ == "__main__":
    main()