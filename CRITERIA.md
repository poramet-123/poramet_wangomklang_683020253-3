# เกณฑ์การแปลงข้อมูล (Transform criteria)

เกณฑ์มี 2 ชนิด

- **กติกาการแปลง** คือสิ่งที่ต้องทำกับข้อมูล เขียนเป็น SQL ในไฟล์โมเดล
- **เงื่อนไขที่ผลลัพธ์ต้องผ่าน** คือสิ่งที่ใช้ตรวจว่าแปลงถูก สัปดาห์นี้ตรวจ 2 ทาง: `dbt test` ตรวจกฎของคอลัมน์ในชั้น warehouse: คีย์ไม่ซ้ำ ไม่ว่าง คีย์ใน fact มีอยู่ใน dimension และ `source_system` มีได้ 2 ค่า (เขียนไว้ใน `models/warehouse/_warehouse.yml`) และ `python scripts/check_warehouse.py` ตรวจจำนวนแถวกับยอดขายเทียบกับต้นทาง

## ข้อมูลมาจาก 2 ระบบ

| | แหล่ง A: ระบบขายปัจจุบัน | แหล่ง B: ระบบขายเดิม |
|---|---|---|
| ไฟล์ | `data/raw/` 7 ไฟล์ | `data/legacy/` 2 ไฟล์ (`orders.csv`, `order_details.csv`) |
| ช่วงเวลา | ม.ค.–มิ.ย. 2006 | ก.ค. 2003–พ.ค. 2005 |
| ค่าของ `source_system` | `current` | `legacy` |

ลูกค้า สินค้า และพนักงานมีชุดเดียว (จากแหล่ง A) ทั้งสองระบบใช้รหัสชุดเดียวกัน
เลขใบสั่งซื้อของสองระบบซ้ำกันได้ จึงต้องใช้ `source_system` คู่กับ `order_id` เสมอ

## เกณฑ์ร่วมของทุกตาราง

| ชั้น | กติกาการแปลง | เงื่อนไขที่ต้องผ่าน |
|---|---|---|
| raw | เหมือนไฟล์ต้นทางทุกคอลัมน์ ไม่แก้ ไม่กรอง | จำนวนแถวเท่ากับไฟล์ CSV |
| staging | ชื่อคอลัมน์เป็นตัวเล็กแบบ snake_case · คอลัมน์ `id` เปลี่ยนชื่อเป็น `<ชื่อสิ่งนั้น>_id` · วันที่เป็นชนิด `date` · ไม่ JOIN ไม่คำนวณ | คีย์หลักไม่ซ้ำและไม่ว่าง · จำนวนแถวเท่ากับตาราง raw (ยกเว้นตารางที่ต้องตัดแถวซ้ำ) |
| warehouse | dimension มี surrogate key ชื่อ `…_key` และเก็บรหัสต้นทาง `…_id` ไว้ · มีคอลัมน์ `insertion_timestamp` | `…_key` และ `…_id` ไม่ซ้ำและไม่ว่าง · จำนวนแถวตามที่กำหนด |

## ชั้น staging

| โมเดล | กติกาการแปลงเฉพาะตาราง | คีย์ที่ต้องไม่ซ้ำ | จำนวนแถว |
|---|---|---|---|
| `stg_customers` | `id` → `customer_id` · ตัดแถวที่ซ้ำกันทั้งแถวออก | `customer_id` | 29 (raw มี 30) |
| `stg_employees` | `id` → `employee_id` | `employee_id` | 9 |
| `stg_suppliers` | `id` → `supplier_id` · `company` → `supplier_company` | `supplier_id` | 10 |
| `stg_shippers` | `id` → `shipper_id` · `company` → `shipper_company` | `shipper_id` | 3 |
| `stg_products` | `id` → `product_id` · `supplier_ids` ที่มีหลายรหัส (เช่น `2;6`) ให้ใช้รหัสแรกเป็น `supplier_id` · `discontinued` เป็น `boolean` · หมวด `Dairy \`dl_northwind\`.\`products\`` แก้เป็น `Dairy products` | `product_id` | 45 |
| `stg_orders` | เพิ่ม `source_system` = `current` · `id` → `order_id` · `order_date`, `shipped_date`, `paid_date` เป็นข้อความรูป เดือน/วัน/ปี ให้แปลงเป็น `date` · `status_id` → `order_status_id` | `order_id` | 48 |
| `stg_order_details` | เพิ่ม `source_system` = `current` · `id` → `order_detail_id` · `discount` เป็นทศนิยม · `date_allocated` เป็น `date` | `order_detail_id` | 58 |
| `stg_legacy_orders` | เพิ่ม `source_system` = `legacy` · คอลัมน์ผลลัพธ์เหมือน `stg_orders` ทุกตัว · วันที่เป็นรูป ปี-เดือน-วัน อยู่แล้ว | `order_id` | 830 |
| `stg_legacy_order_details` | เพิ่ม `source_system` = `legacy` · คอลัมน์ผลลัพธ์เหมือน `stg_order_details` ทุกตัว | `order_detail_id` | 2,155 |

## ชั้น warehouse

| โมเดล | กติกาการแปลงเฉพาะตาราง | คีย์ที่ต้องไม่ซ้ำ | จำนวนแถว |
|---|---|---|---|
| `dim_customer` | คอลัมน์ครบตามแบบ star schema | `customer_key`, `customer_id` | 29 |
| `dim_employee` | คอลัมน์ครบตามแบบ star schema | `employee_key`, `employee_id` | 9 |
| `dim_product` | พับ `supplier_company` เข้ามาด้วย LEFT JOIN · ถ้าไม่พบผู้จำหน่ายให้เป็น `N/A` | `product_key`, `product_id` | 45 |
| `dim_shipper` | บริษัทขนส่ง 3 ราย และแถวพิเศษ `shipper_key = 0` ชื่อ `Unknown` สำหรับใบสั่งซื้อที่ยังไม่ระบุบริษัทขนส่ง | `shipper_key` | 4 |
| `dim_date` | 1 แถวต่อ 1 วัน ครบทุกวันของปี 2003–2006 (ครอบคลุมทั้ง 2 ระบบ) · `date_key` รูป YYYYMMDD | `date_key` | 1,461 |
| `fact_sales` | รวมรายการขายของ 2 ระบบด้วย `UNION ALL` · grain: 1 แถว = สินค้า 1 รายการในใบสั่งซื้อ 1 ใบ · `net_amount` = `quantity` × `unit_price` × (1 − `discount`) | `source_system` + `order_id` + `product_key` | 2,213 (58 + 2,155) |

เงื่อนไขเพิ่มของ `fact_sales`

- คีย์ทั้ง 5 คอลัมน์ (`order_date_key`, `customer_key`, `employee_key`, `product_key`, `shipper_key`) ไม่มีค่าว่าง
- ใบสั่งซื้อที่ไม่มีรหัสบริษัทขนส่งต้องไม่หายไป: ใช้ LEFT JOIN กับ `dim_shipper` และให้ `shipper_key` เป็น 0
- ใบสั่งซื้อกับรายการสินค้าต้องจับคู่ภายในระบบเดียวกัน (JOIN ด้วย `source_system` และ `order_id`)
- `SUM(net_amount)` เท่ากับยอดที่คำนวณจากต้นทางของ 2 ระบบรวมกัน คือ 68,137.00 + 874,560.65 = 942,697.65
- `shipped_date` และ `paid_date` ว่างได้ (ใบสั่งซื้อที่ยังไม่ส่งหรือยังไม่ชำระ)

## กลุ่มคอลัมน์ของ fact_sales

| กลุ่ม | คอลัมน์ | ใช้ทำอะไร |
|---|---|---|
| คีย์ไป dimension | `order_date_key`, `customer_key`, `employee_key`, `product_key`, `shipper_key` | JOIN กับ dimension เพื่อกรองและจัดกลุ่ม |
| Degenerate dimension | `source_system`, `order_id` | รหัสที่ไม่มีตารางมิติของตัวเอง ใช้นับใบสั่งซื้อและแยกระบบ |
| ตัววัด | `quantity`, `unit_price`, `discount`, `net_amount` | นำไป SUM หรือคำนวณ |
| รายละเอียดอื่น | `status_id`, `date_allocated`, `purchase_order_id`, `inventory_id`, `shipped_date`, `paid_date`, `insertion_timestamp` | สถานะและรหัสอ้างอิงไปกระบวนการอื่น คงไว้ตามแบบเป้าหมาย |

## วิธีหาแถวซ้ำ

```sql
SELECT id, COUNT(*) AS n
FROM raw.customer
GROUP BY id
HAVING COUNT(*) > 1
```
