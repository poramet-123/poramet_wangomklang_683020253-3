-- มิติวันที่: 1 แถว = 1 วัน ครอบคลุมทุกวันในปีที่มีใบสั่งซื้อ ของทั้ง 2 ระบบ
-- ปีงบประมาณในตัวอย่างนี้ให้ตรงกับปีปฏิทิน

with orders as (

    select order_date from {{ ref('stg_orders') }}
    union all
    select order_date from {{ ref('stg_legacy_orders') }}

),

bounds as (

    select
        date_trunc('year', min(order_date))                                     as first_day,
        date_trunc('year', max(order_date)) + interval 1 year - interval 1 day  as last_day
    from orders

),

days as (

    select cast(unnest(generate_series(first_day, last_day, interval 1 day)) as date) as full_date
    from bounds

)

select
    cast(strftime(full_date, '%Y%m%d') as integer)  as date_key,        -- คีย์รูป YYYYMMDD
    full_date,
    year(full_date)                                 as year,
    weekofyear(full_date)                           as year_week,
    dayofyear(full_date)                            as year_day,
    year(full_date)                                 as fiscal_year,
    'Q' || quarter(full_date)                       as fiscal_qtr,
    month(full_date)                                as month,
    monthname(full_date)                            as month_name,
    isodow(full_date)                               as week_day,        -- 1 = จันทร์ … 7 = อาทิตย์
    dayname(full_date)                              as day_name,
    isodow(full_date) <= 5                          as day_is_weekday
from days
order by date_key