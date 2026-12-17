select
    'legacy' as source_system,
    id as order_detail_id,
    order_id,
    product_id,
    quantity,
    unit_price,
    cast(discount as decimal(10, 4)) as discount,
    status_id,
    cast(nullif(date_allocated, '') as date) as date_allocated,
    cast(purchase_order_id as varchar) as purchase_order_id,
    cast(inventory_id as varchar) as inventory_id
from {{ source('raw', 'legacy_order_details') }}
