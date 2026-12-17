select
    c.company,
    c.city,
    count(distinct (f.source_system, f.order_id)) as orders,
    round(sum(f.net_amount), 2) as revenue
from main_warehouse.fact_sales f
join main_warehouse.dim_customer c using (customer_key)
group by c.customer_key, c.company, c.city
order by revenue desc, c.company
limit 5;