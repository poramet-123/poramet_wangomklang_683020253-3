"""
ตรวจคลังข้อมูลหลังรัน dbt: จำนวนแถว คีย์ที่ต้องไม่ซ้ำ และยอดขายในคลังเทียบกับต้นทาง

    python scripts/check_warehouse.py
"""
import sys
from pathlib import Path

import duckdb

# ให้พิมพ์ภาษาไทยได้บน Windows ทุกรุ่น
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "northwind.duckdb"

# คีย์ที่ต้องไม่ซ้ำและไม่ว่าง (ดูเกณฑ์ทั้งหมดใน CRITERIA.md)
UNIQUE_KEYS = [
    ("main_staging.stg_customers", "customer_id"),
    ("main_staging.stg_employees", "employee_id"),
    ("main_staging.stg_suppliers", "supplier_id"),
    ("main_staging.stg_products", "product_id"),
    ("main_staging.stg_shippers", "shipper_id"),
    ("main_staging.stg_orders", "order_id"),
    ("main_staging.stg_order_details", "order_detail_id"),
    ("main_staging.stg_legacy_orders", "order_id"),
    ("main_staging.stg_legacy_order_details", "order_detail_id"),
    ("main_warehouse.dim_customer", "customer_key"),
    ("main_warehouse.dim_customer", "customer_id"),
    ("main_warehouse.dim_employee", "employee_key"),
    ("main_warehouse.dim_employee", "employee_id"),
    ("main_warehouse.dim_product", "product_key"),
    ("main_warehouse.dim_product", "product_id"),
    ("main_warehouse.dim_shipper", "shipper_key"),
    ("main_warehouse.dim_date", "date_key"),
]

# จำนวนแถวที่ควรได้เมื่อทำครบทุกขั้น
EXPECTED = {
    "main_staging.stg_customers": 29,
    "main_warehouse.dim_customer": 29,
    "main_warehouse.dim_employee": 9,
    "main_warehouse.dim_product": 45,
    "main_warehouse.dim_shipper": 4,
    "main_warehouse.dim_date": 1461,
    "main_warehouse.fact_sales": 2213,
}


def scalar(con, sql):
    return con.execute(sql).fetchall()[0][0]


def main() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)

    print("1) จำนวนแถวของแต่ละตาราง")
    tables = con.execute(
        """
        SELECT table_schema, table_name, table_type
        FROM information_schema.tables
        WHERE table_schema IN ('raw', 'main_staging', 'main_warehouse')
        ORDER BY CASE table_schema WHEN 'raw' THEN 1 WHEN 'staging' THEN 2 ELSE 3 END,
                 table_name
        """
    ).fetchall()
    found = set()
    for schema, name, kind in tables:
        full = f"{schema}.{name}"
        found.add(full)
        n = scalar(con, f"SELECT COUNT(*) FROM {full}")
        mark = ""
        if full in EXPECTED:
            mark = "ตรง" if n == EXPECTED[full] else f"ไม่ตรง (ควรได้ {EXPECTED[full]:,})"
        kind = "view" if kind == "VIEW" else "table"
        print(f"  {full:<34} {kind:<6} {n:>6,}  {mark}")

    print("\n2) คีย์ที่ต้องไม่ซ้ำและไม่ว่าง")
    for table, col in UNIQUE_KEYS:
        if table not in found:
            continue
        cols = [r[0] for r in con.execute(f"DESCRIBE {table}").fetchall()]
        if col not in cols:
            print(f"  {table + '.' + col:<50} ยังไม่มีคอลัมน์นี้")
            continue
        dup = scalar(con, f"SELECT COUNT(*) - COUNT(DISTINCT {col}) FROM {table} WHERE {col} IS NOT NULL")
        nul = scalar(con, f"SELECT COUNT(*) FROM {table} WHERE {col} IS NULL")
        result = "ผ่าน" if dup == 0 and nul == 0 else f"ไม่ผ่าน (ซ้ำ {dup} แถว · ว่าง {nul} แถว)"
        print(f"  {table + '.' + col:<50} {result}")

    missing = [t for t in EXPECTED if t not in found]
    if missing:
        print("\nยังไม่มีตาราง: " + ", ".join(sorted(missing)))
        con.close()
        return

    print("\n3) ยอดขายสุทธิ: ต้นทาง เทียบกับ คลัง")
    formula = "SUM(quantity * unit_price * (1 - discount))"
    src_current = scalar(con, f"SELECT {formula} FROM raw.order_details")
    src_legacy = scalar(con, f"SELECT {formula} FROM raw.legacy_order_details")
    src = src_current + src_legacy
    dw = scalar(con, "SELECT SUM(net_amount) FROM main_warehouse.fact_sales")
    print(f"  raw.order_details          {src_current:>14,.2f}")
    print(f"  raw.legacy_order_details   {src_legacy:>14,.2f}")
    print(f"  รวม 2 ระบบ                  {src:>14,.2f}")
    print(f"  warehouse.fact_sales       {dw:>14,.2f}")
    print("  " + ("ตรงกัน" if abs(src - dw) < 0.01 else "ไม่ตรงกัน — ตรวจคีย์ซ้ำใน dimension แล้วตรวจ JOIN และสูตรใน fact_sales"))

    print("\n4) คีย์ใน fact_sales ที่ว่าง (ควรเป็น 0 ทุกคอลัมน์)")
    keys = ["order_date_key", "customer_key", "employee_key", "product_key", "shipper_key"]
    for k in keys:
        n = scalar(con, f"SELECT COUNT(*) FROM main_warehouse.fact_sales WHERE {k} IS NULL")
        print(f"  {k:<20} {n}")

    con.close()


if __name__ == "__main__":
    main()