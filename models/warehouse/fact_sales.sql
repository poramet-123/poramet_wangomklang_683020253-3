-- grain: 1 แถว = สินค้า 1 รายการในใบสั่งซื้อ 1 ใบ
with order_details as (
    -- รวมรายการสินค้าของ 2 ระบบ (stg_order_details และ stg_legacy_order_details)
    select
        source_system,
        order_id,
        product_id,
        quantity,
        unit_price,
        discount,
        order_detail_status_id as status_id,
        cast(null as date) as date_allocated,
        cast(null as varchar) as purchase_order_id,
        cast(null as varchar) as inventory_id
    from {{ ref('stg_order_details') }}
    union all
    select
        source_system,
        order_id,
        product_id,
        quantity,
        unit_price,
        discount,
        status_id,
        date_allocated,
        purchase_order_id,
        inventory_id
    from {{ ref('stg_legacy_order_details') }}
),
orders as (
    -- รวมหัวใบสั่งซื้อของ 2 ระบบ (stg_orders และ stg_legacy_orders)
    select
        source_system,
        order_id,
        customer_id,
        employee_id,
        shipper_id,
        order_date,
        shipped_date,
        paid_date
    from {{ ref('stg_orders') }}
    union all
    select
        source_system,
        order_id,
        customer_id,
        employee_id,
        shipper_id,
        order_date,
        shipped_date,
        paid_date
    from {{ ref('stg_legacy_orders') }}
)
select
    -- คีย์ไป dimension (5 คอลัมน์)
    cast(strftime(o.order_date, '%Y%m%d') as integer) as order_date_key,
    dc.customer_key,
    de.employee_key,
    dp.product_key,
    coalesce(ds.shipper_key, 0) as shipper_key,
    -- degenerate dimension (2 คอลัมน์)
    od.source_system,
    od.order_id,
    -- ตัววัด (4 คอลัมน์)
    od.quantity,
    od.unit_price,
    od.discount,
    od.quantity * od.unit_price * (1 - od.discount) as net_amount,
    -- รายละเอียดอื่น (7 คอลัมน์)
    od.status_id,
    od.date_allocated,
    od.purchase_order_id,
    od.inventory_id,
    o.shipped_date,
    o.paid_date,
    current_timestamp as insertion_timestamp
from order_details od
join orders o
    on od.source_system = o.source_system and od.order_id = o.order_id
join {{ ref('dim_customer') }} dc on o.customer_id = dc.customer_id
join {{ ref('dim_employee') }} de on o.employee_id = de.employee_id
join {{ ref('dim_product') }} dp on od.product_id = dp.product_id
left join {{ ref('dim_shipper') }} ds on o.shipper_id = ds.shipper_id