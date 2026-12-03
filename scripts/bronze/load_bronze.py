from getpass import getpass
from pathlib import Path
from time import perf_counter

import mysql.connector
from mysql.connector import Error


project_root = Path(__file__).resolve().parent.parent
datasets = project_root / "datasets"

jobs = [
    ("crm_cust_info", datasets / "source_crm" / "cust_info.csv"),
    ("crm_prd_info", datasets / "source_crm" / "prd_info.csv"),
    ("crm_sales_details", datasets / "source_crm" / "sales_details.csv"),
    ("erp_loc_a101", datasets / "source_erp" / "LOC_A101.csv"),
    ("erp_cust_az12", datasets / "source_erp" / "CUST_AZ12.csv"),
    ("erp_px_cat_g1v2", datasets / "source_erp" / "PX_CAT_G1V2.csv"),
]

connection = None
current_table = "database connection"

try:
    connection = mysql.connector.connect(
        host="localhost",
        user=input("MySQL user: "),             #user = chot_hukum
        password=getpass("MySQL password: "),   #password = hukum
        database="bronze",
        allow_local_infile=True,
    )

    cursor = connection.cursor()
    batch_started = perf_counter()
    print("Loading Bronze Layer")

    for table, csv_path in jobs:
        current_table = table

        if not csv_path.is_file():
            raise FileNotFoundError(f"CSV file not found: {csv_path}")

        print(f">> Truncating Table: bronze.{table}")
        started = perf_counter()

        try:
            cursor.execute(f"TRUNCATE TABLE `{table}`")
            cursor.execute(
                f"""
                LOAD DATA LOCAL INFILE %s
                INTO TABLE `{table}`
                FIELDS TERMINATED BY ',' 
                OPTIONALLY ENCLOSED BY '"'
                LINES TERMINATED BY '\\r\\n'
                IGNORE 1 LINES
                """,
                (csv_path.as_posix(),),
            )
            loaded_rows = cursor.rowcount
            connection.commit()
        except Error:
            connection.rollback()
            raise

        elapsed = perf_counter() - started
        print(f">> Loaded bronze.{table}: {loaded_rows} rows in {elapsed:.3f} seconds")

    print(f"Bronze load completed in {perf_counter() - batch_started:.3f} seconds")

except (Error, OSError) as exc:
    print(f"ERROR while processing {current_table}: {exc}")
    raise

finally:
    if connection is not None and connection.is_connected():
        connection.close()