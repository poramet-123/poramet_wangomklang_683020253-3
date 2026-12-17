select
    'current'    as source_system,
    id           as order_detail_id,
    order_id,
    product_id,
    quantity,
    unit_price,
    cast(discount as decimal(10, 4)) as discount,
    status_id    as order_detail_status_id
from {{ source('raw', 'order_details') }}
