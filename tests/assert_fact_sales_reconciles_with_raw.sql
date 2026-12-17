with source_total as (
    select sum(quantity * unit_price * (1 - discount)) as amount
    from (
        select quantity, unit_price, discount
        from {{ source('raw', 'order_details') }}
        union all
        select quantity, unit_price, discount
        from {{ source('raw', 'legacy_order_details') }}
    )
),
warehouse_total as (
    select sum(net_amount) as amount from {{ ref('fact_sales') }}
)
select s.amount, w.amount, w.amount - s.amount as difference
from source_total s cross join warehouse_total w
where abs(w.amount - s.amount) > 0.01