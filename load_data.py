import duckdb

con = duckdb.connect("northwind_dw.duckdb")
con.execute("create schema if not exists raw")

files = {name: f"raw/{name}.csv" for name in
         ["customer", "employees", "orders", "order_details",
          "products", "shippers", "suppliers"]}
files["legacy_orders"] = "legacy/orders.csv"
files["legacy_order_details"] = "legacy/order_details.csv"

for table, path in files.items():
    con.execute(f"create or replace table raw.{table} as select * from read_csv_auto('{path}', header=true)")
    print("loaded", table)

con.close()
