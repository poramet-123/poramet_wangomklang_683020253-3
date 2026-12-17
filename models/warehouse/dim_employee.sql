select
    row_number() over (order by employee_id) as employee_key,  -- surrogate key
    employee_id,                                            -- natural key จากระบบต้นทาง
    company,
    last_name,
    first_name,
    email_address,
    job_title,
    business_phone,
    home_phone,
    mobile_phone,
    fax_number,
    address,
    city,
    state_province,
    zip_postal_code,
    country_region,
    web_page,
    notes,
    attachments,
    current_timestamp as insertion_timestamp
from {{ ref('stg_employees') }}