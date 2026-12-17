from pathlib import Path

import duckdb
import streamlit as st

# หาไฟล์ .duckdb ในโปรเจกต์ (ถ้ามีหลายไฟล์ ให้แก้ DB_PATH เป็นไฟล์ที่ต้องการ)
ROOT = Path(__file__).resolve().parent.parent
db_files = [p for p in ROOT.rglob("*.duckdb") if ".venv" not in p.parts]

st.set_page_config(page_title="คลังข้อมูล Northwind", layout="wide")
st.markdown('# :blue[Hello world:] :red[This is my first  streamlit app] :green[poramet wangomklang  683020253-3]')
st.title("คลังข้อมูล Northwind")

if not db_files:
    st.error("ไม่พบไฟล์ .duckdb ให้โหลดข้อมูลและรัน dbt ก่อน")
    st.stop()

DB_PATH = max(db_files, key=lambda p: p.stat().st_size)  # เลือกไฟล์ที่มีข้อมูล
st.caption(f"ฐานข้อมูล: {DB_PATH.name}")


def query(sql):
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute(sql).df()


tab1, tab2, tab3 = st.tabs(["1. ตารางในคลัง", "2. ดูข้อมูลในตาราง", "3. สรุปยอดขาย"])

with tab1:
    st.subheader("ตารางในคลังข้อมูล")

    tables = query("""
        select table_schema as "schema",
               table_name   as "table",
               table_type   as "type"
        from information_schema.tables
        where table_schema in ('raw', 'staging', 'warehouse', 'main_staging', 'main_warehouse')
        order by 1, 2
    """)

    rows, columns = [], []
    for schema, table in zip(tables["schema"], tables["table"]):
        rows.append(query(f'select count(*) as n from "{schema}"."{table}"')["n"][0])
        columns.append(query(f"""
            select count(*) as n
            from information_schema.columns
            where table_schema = '{schema}' and table_name = '{table}'
        """)["n"][0])
    tables["rows"] = rows
    tables["columns"] = columns

    for col, schema in zip(st.columns(3), ["raw", "staging", "warehouse"]):
        col.metric(f"schema {schema}", f"{tables['schema'].str.endswith(schema).sum()} ตาราง")

    st.dataframe(tables, hide_index=True, width="stretch")

with tab2:
    st.subheader("ดูข้อมูลในตาราง")

    names = (tables["schema"] + "." + tables["table"]).tolist()
    default = next((i for i, n in enumerate(names) if n.endswith(".fact_sales")), 0)

    selected = st.selectbox("เลือกตาราง", names, index=default)
    limit = st.slider("จำนวนแถวที่แสดง", min_value=5, max_value=100, value=10, step=5)

    schema, table = selected.split(".")

    st.subheader("คอลัมน์")
    st.dataframe(
        query(f"""
            select column_name as "column", data_type as "type"
            from information_schema.columns
            where table_schema = '{schema}' and table_name = '{table}'
            order by ordinal_position
        """),
        hide_index=True,
        width="stretch",
    )

    st.subheader("ข้อมูลตัวอย่าง")
    st.dataframe(query(f'select * from "{schema}"."{table}" limit {limit}'), hide_index=True)

with tab3:
    st.subheader("สรุปยอดขาย")

    if "fact_sales" not in tables["table"].values:
        st.info("ยังไม่มีตาราง fact_sales ในฐานข้อมูล กรุณารัน dbt เพื่อสร้างคลังข้อมูลก่อน")
    else:
        # dbt ตั้งชื่อ schema เป็น main_warehouse (บางเครื่องเป็น warehouse)
        wh = "main_warehouse" if "main_warehouse" in tables["schema"].values else "warehouse"

        kpi = query(f"""
            select sum(net_amount)                                  as revenue,
                   count(distinct source_system || '-' || order_id) as orders,
                   count(*)                                         as order_lines,
                   count(distinct customer_key)                     as customers
            from {wh}.fact_sales
        """)

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("ยอดขายรวม", f"{kpi['revenue'][0]:,.2f}")
        k2.metric("ใบสั่งซื้อ", f"{kpi['orders'][0]:,}")
        k3.metric("รายการขาย", f"{kpi['order_lines'][0]:,}")
        k4.metric("ลูกค้าที่ซื้อ", f"{kpi['customers'][0]:,}")

        by_year = query(f"""
            select cast(d.year as varchar) as year, round(sum(f.net_amount), 2) as revenue
            from {wh}.fact_sales f
            join {wh}.dim_date d on d.date_key = f.order_date_key
            group by 1 order by 1
        """)

        by_category = query(f"""
            select p.category, round(sum(f.net_amount), 2) as revenue
            from {wh}.fact_sales f
            join {wh}.dim_product p using (product_key)
            group by 1 order by 1
        """)

        left, right = st.columns(2)
        with left:
            st.markdown("*ยอดขายรายปี*")
            st.bar_chart(by_year, x="year", y="revenue")
        with right:
            st.markdown("*ยอดขายตามหมวดสินค้า (Q1)*")
            st.bar_chart(by_category, x="category", y="revenue", horizontal=True)

        st.markdown("*ลูกค้า 5 อันดับแรก (Q2)*")
        st.dataframe(query(f"""
            select c.company, c.city,
                   count(distinct f.source_system || '-' || f.order_id) as orders,
                   round(sum(f.net_amount), 2) as revenue
            from {wh}.fact_sales f
            join {wh}.dim_customer c using (customer_key)
            group by 1, 2
            order by revenue desc
            limit 5
        """), hide_index=True, width="stretch")

        st.markdown("*ยอดขายของพนักงานรายปี (Q3)*")
        st.dataframe(query(f"""
            select e.first_name || ' ' || e.last_name as employee, d.year,
                   round(sum(f.net_amount), 2) as revenue
            from {wh}.fact_sales f
            join {wh}.dim_employee e using (employee_key)
            join {wh}.dim_date d on d.date_key = f.order_date_key
            group by 1, 2
            order by 1, 2
        """), hide_index=True, width="stretch")