select source_system, order_id, net_amount
from {{ ref('fact_sales') }}
where net_amount < 0