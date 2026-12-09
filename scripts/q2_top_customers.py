"""Show the five customers with the highest sales revenue."""

import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "northwind.duckdb"

SQL = """
SELECT
    c.company,
    c.city,
    COUNT(DISTINCT (f.source_system, f.order_id)) AS orders,
    ROUND(SUM(f.net_amount), 2) AS revenue
FROM main_warehouse.fact_sales AS f
JOIN main_warehouse.dim_customer AS c
    ON f.customer_key = c.customer_key
GROUP BY c.customer_key, c.company, c.city
ORDER BY revenue DESC, c.company
LIMIT 5
"""


def main() -> None:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Warehouse database not found: {DB_PATH}")

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        rows = con.execute(SQL).fetchall()

    headers = ("company", "city", "orders", "revenue")
    rendered = [
        (
            str(company or ""),
            str(city or ""),
            f"{orders:,}",
            f"{revenue:,.2f}",
        )
        for company, city, orders, revenue in rows
    ]
    widths = [
        max(len(header), *(len(row[index]) for row in rendered))
        for index, header in enumerate(headers)
    ]

    print("Q2: Top 5 customers by sales revenue")
    print("  ".join(header.ljust(width) for header, width in zip(headers, widths)))
    print("  ".join("-" * width for width in widths))
    for row in rendered:
        print("  ".join(value.ljust(width) for value, width in zip(row, widths)))
    print(f"({len(rows)} rows)")


if __name__ == "__main__":
    main()
