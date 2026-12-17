select source_system, order_id, discount
from {{ ref('fact_sales') }}
where discount < 0
or discount > 1