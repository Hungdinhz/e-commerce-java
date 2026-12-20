# 06 — Mô Hình Dữ Liệu PostgreSQL (ERD, 16 Schemas, Constraints, Indexes & Flyway)

> Toàn bộ hệ thống dùng **1 instance PostgreSQL 16** duy nhất ở Phase 1–3, nhưng tách thành **16 schema độc lập** để thực thi ranh giới Bounded Context ngay từ dòng code đầu tiên và dễ dàng tách DB riêng (`pg_dump --schema=<name>`) ở Phase 4.

---

## 4.1 Sơ đồ ERD tổng thể mức Entity (Logical Relationships — ID-only xuyên schema)

```mermaid
erDiagram
    IDENTITY_USERS ||--o{ IDENTITY_ADDRESSES : "so huu"
    IDENTITY_USERS ||--o{ IDENTITY_AUDIT_LOGS : "thuc hien"
    STORE_STORES ||--o{ STORE_SERVICE_AREAS : "phuc vu Tinh-Xa"
    STORE_STORES ||--o{ STORE_DELIVERY_SLOTS : "co khung gio"
    CATALOG_CATEGORIES ||--o{ CATALOG_PRODUCTS : "phan loai"
    CATALOG_PRODUCTS ||--o{ CATALOG_SKUS : "Lon_Loc_Thung"
    CATALOG_SKUS ||--o{ CATALOG_BARCODES : "nhieu EAN-13"
    CATALOG_SKUS ||--o{ CATALOG_STORE_PRICES : "ghi de gia chi nhanh"
    PROCUREMENT_SUPPLIERS ||--o{ PROCUREMENT_POS : "nhan PO"
    PROCUREMENT_POS ||--o{ PROCUREMENT_GRNS : "giao nhieu dot"
    PROCUREMENT_GRNS ||--o{ INVENTORY_BATCHES : "tao lo HSD"
    PROCUREMENT_SUPPLIERS ||--o{ PROCUREMENT_RTVS : "tra hang NCC"
    PROCUREMENT_SUPPLIERS ||--o{ PROCUREMENT_INVOICES : "cong no AP"
    INVENTORY_BALANCES ||--o{ INVENTORY_BATCHES : "tong hop base_unit"
    INVENTORY_BATCHES ||--o{ INVENTORY_MOVEMENTS : "so cai bat bien"
    CART_CARTS ||--o{ CART_ITEMS : "chua SKU"
    ORDERING_ORDERS ||--o{ ORDERING_ITEMS : "snapshot gia va VAT"
    ORDERING_ORDERS ||--o{ INVENTORY_RESERVATIONS : "giu ton tang 1"
    ORDERING_ORDERS ||--o{ PROMO_VOUCHER_USAGES : "ap dung voucher"
    ORDERING_ORDERS ||--o{ PAYMENT_PAYMENTS : "giao dich TT"
    PAYMENT_PAYMENTS ||--o{ PAYMENT_REFUNDS : "hoan tien"
    ORDERING_ORDERS ||--o| FULFILL_PICK_LISTS : "lenh nhat FEFO"
    ORDERING_ORDERS ||--o{ FULFILL_SHIPMENTS : "van don"
    FULFILL_SHIPMENTS ||--o{ FULFILL_COD_REMITTANCES : "doi soat COD"
    ORDERING_ORDERS ||--o{ AFTERSALES_RETURNS : "doi tra"
    ORDERING_ORDERS ||--o{ SUPPORT_TICKETS : "khieu nai CSKH"
    ORDERING_ORDERS ||--o{ EINVOICE_INVOICES : "HDDT goc va dieu chinh"
    ORDERING_ITEMS ||--o| REVIEW_REVIEWS : "danh gia verified"
    IDENTITY_USERS ||--|| PROMO_LOYALTY_ACCOUNTS : "diem thuong"
```

---

## 4.2 Quy ước thiết kế dữ liệu bắt buộc

1. **Khóa chính (`PK`):** `id UUID PRIMARY KEY` sinh **UUIDv7** phía ứng dụng Java (`com.fasterxml.uuid:java-uuid-generator`) — vừa không lộ số đếm kinh doanh, vừa sắp xếp theo thời gian tránh phân mảnh B-Tree index PostgreSQL.
2. **Mã nghiệp vụ dễ đọc (`UNIQUE`):** Song hành cùng `UUID` cho mọi chứng từ người dùng/nhân viên nhìn thấy: `ORD-YYYYMMDD-XXXXXX`, `PO-YYYYMMDD-XXXX`, `GRN-YYYYMMDD-XXXX`, `RTV-YYYYMMDD-XXXX`, `PL-YYYYMMDD-XXXX`, `RET-YYYYMMDD-XXXX`, `TCK-YYYYMMDD-XXXX`, `REM-YYYYMMDD-XXXX`.
3. **Quan hệ vật lý vs logic:**
   - **Cùng schema:** Bắt buộc tạo `FOREIGN KEY` vật lý (vd `ordering.order_items.order_id → ordering.orders.id`).
   - **Xuyên schema:** Chỉ lưu cột `UUID` (ID-only), **không** tạo `FOREIGN KEY` vật lý xuyên schema để đảm bảo tách Microservices mượt.
4. **Kiểu dữ liệu chuẩn:**
   - Tiền tệ (`VND`): `NUMERIC(12, 2)` (tổng chứng từ lớn dùng `NUMERIC(14, 2)`).
   - Cân nặng / số lượng quy đổi: `NUMERIC(10, 3)` hoặc `NUMERIC(12, 3)`.
   - Thời gian: `TIMESTAMPTZ` (UTC); ngày HSD / ngày kế toán: `DATE` (`Asia/Ho_Chi_Minh`).
   - Snapshot / cấu hình linh hoạt: `JSONB` (không lạm dụng `JSONB` cho dữ liệu cần JOIN/aggregate thường xuyên).

---

## 4.3 Quy hoạch đầy đủ 16 PostgreSQL Schema (~59 bảng)

| # | Schema | Bảng thuộc module | Ràng buộc (Constraints) trọng yếu | Index bắt buộc |
|---|---|---|---|---|
| 1 | `shared` | `outbox_events`, `processed_events` | `processed_events PK(event_id, consumer_group)` | `idx_outbox_pending(next_retry_at, created_at) WHERE status='PENDING'` |
| 2 | `identity` | `users`, `roles`, `permissions`, `role_permissions`, `user_roles`, `refresh_tokens`, `password_reset_tokens`, `user_addresses`, `consent_logs`, `audit_logs`, `system_settings` | `UNIQUE(email)`, `UNIQUE(phone)`, `UNIQUE(token_hash)`, partial `UNIQUE(user_id) WHERE is_default=TRUE` trên `user_addresses` | `idx_refresh_family(family_id)`, `idx_audit_res(resource_type, resource_id, created_at DESC)`, `idx_audit_actor(actor_id, created_at DESC)` |
| 3 | `store` | `stores`, `store_service_areas`, `delivery_slots` | `UNIQUE(store_id, province_code, ward_code)`, `CHECK(booked_orders BETWEEN 0 AND max_orders)`, `UNIQUE(store_id, fulfillment_type, slot_date, start_time, end_time)` | `idx_area_lookup(province_code, ward_code, priority ASC)`, `idx_slots_open(store_id, slot_date) WHERE status='OPEN'` |
| 4 | `catalog` | `categories`, `brands`, `products`, `product_skus`, `sku_barcodes`, `store_product_prices`, `product_images` | `UNIQUE(slug)`, `UNIQUE(sku_code)`, `UNIQUE(barcode)`, `CHECK(conversion_factor > 0)`, `CHECK(vat_rate IN (0,5,8,10))`, `UNIQUE(store_id, sku_id)` | `idx_cat_path(path varchar_pattern_ops)`, `idx_prod_name_trgm USING gin (lower(immutable_unaccent(name)) gin_trgm_ops)`, `idx_spp_store(store_id, sku_id)` |
| 5 | `promotion` | `promotions`, `promotion_targets`, `vouchers`, `voucher_usages`, `loyalty_tiers`, `loyalty_accounts`, `loyalty_transactions` | `CHECK(starts_at < ends_at)`, `CHECK(used_count <= usage_limit_total)`, `UNIQUE(voucher_id, order_id)`, `version` (Optimistic Lock) trên `loyalty_accounts` | `idx_promo_active(status, starts_at, ends_at)`, `idx_vusage_user(voucher_id, user_id)`, `idx_ltx_user(user_id, created_at DESC)` |
| 6 | `cart` | `carts`, `cart_items` | `CHECK((user_id IS NOT NULL) <> (guest_token IS NOT NULL))`, partial `UNIQUE(user_id) WHERE status='ACTIVE'`, partial `UNIQUE(guest_token) WHERE status='ACTIVE'`, `UNIQUE(cart_id, sku_id)` | `idx_cart_items_cart(cart_id)` |
| 7 | `ordering` | `orders`, `order_items`, `order_status_history`, `order_amendments`, `idempotency_keys` | `UNIQUE(order_code)`, `idempotency_keys PK(user_id, idem_key)`, `CHECK(final_amount >= 0)` | `idx_orders_user_time(user_id, created_at DESC)`, `idx_orders_store_status(store_id, status, created_at DESC)`, `idx_orders_pay_exp(payment_expires_at) WHERE status='PENDING_PAYMENT'` |
| 8 | `payment` | `payments`, `payment_webhook_logs`, `refunds`, `payment_reconciliations`, `reconciliation_discrepancies` | `UNIQUE(merchant_txn_ref)`, `UNIQUE(provider_txn_id)`, `UNIQUE(idempotency_ref)` trên `refunds`, `UNIQUE(provider, settlement_date)` | `idx_payments_order(order_id)`, `idx_refunds_order(order_id)`, `idx_webhook_ref(merchant_txn_ref)` |
| 9 | `inventory` | `inventory_batches`, `store_stock_balances`, `stock_reservations`, `stock_movements`, `stock_takes`, `stock_take_items`, `stock_transfers`, `stock_transfer_items`, `stock_write_offs` | `balances PK(store_id, product_id)`, **`CHECK(reserved_qty >= 0 AND reserved_qty <= sellable_on_hand)`**, `UNIQUE(store_id, product_id, batch_code)`, `UNIQUE(order_item_id)` trên `stock_reservations`, `CHECK(approved_by <> created_by)` trên `stock_takes` & `stock_write_offs` | **`idx_batches_fefo(store_id, product_id, exp_date ASC, received_at ASC) WHERE qty_on_hand > 0 AND status IN ('ACTIVE','NEAR_EXPIRY')`**, `idx_res_exp(expires_at) WHERE status='HELD'`, `idx_move_prod(store_id, product_id, created_at DESC)` |
| 10 | `procurement` | `suppliers`, `supplier_products`, `purchase_requisitions`, `purchase_orders`, `purchase_order_items`, `goods_receipts`, `goods_receipt_items`, `return_to_vendors`, `return_to_vendor_items`, `supplier_invoices`, `supplier_payments` | `UNIQUE(po_code)`, `UNIQUE(grn_code)`, `UNIQUE(rtv_code)`, `UNIQUE(supplier_id, invoice_no)`, `CHECK(accepted_qty + rejected_qty = received_qty)`, `CHECK(approved_by <> created_by)` trên PO/RTV | `idx_po_store_status(store_id, status)`, `idx_ap_due(supplier_id, due_date) WHERE match_status <> 'PAID'` |
| 11 | `fulfillment` | `pick_lists`, `pick_list_items`, `delivery_routes`, `shipments`, `shipment_events`, `cod_remittances`, `cod_remittance_items` | `UNIQUE(order_id)` trên `pick_lists`, `UNIQUE(shipment_id)` trên `cod_remittance_items` (chống đối soát COD trùng 1 vận đơn) | `idx_pick_store_status(store_id, status)`, `idx_ship_driver(driver_id, status)`, `idx_ship_unremitted(driver_id) WHERE cod_remitted = FALSE AND status='DELIVERED'` |
| 12 | `aftersales` | `return_requests`, `return_items` | `UNIQUE(return_code)`, `CHECK(refund_amount >= 0)` | `idx_returns_order(order_id)`, `idx_returns_store_status(store_id, status)` |
| 13 | `support` | `support_tickets`, `ticket_messages` | `UNIQUE(ticket_code)`, `CHECK(priority IN ('P1','P2','P3'))` | `idx_ticket_sla(status, priority, sla_due_at ASC)` |
| 14 | `einvoice` | `einvoices`, `einvoice_items`, `accounting_journal_entries`, `accounting_journal_lines` | `UNIQUE(serial_no, invoice_no)`, `CHECK(invoice_type='ORIGINAL' OR original_invoice_id IS NOT NULL)`, `CHECK((debit_amount > 0) <> (credit_amount > 0))` | `idx_einvoice_order(order_id)`, `idx_journal_date(entry_date, store_id)` |
| 15 | `reporting` | `daily_store_sales_facts`, `daily_sku_sales_facts`, `daily_inventory_snapshots`, `daily_fulfillment_kpis` | Composite PK `(report_date, store_id[, product_id])` | `idx_sales_fact_range(store_id, report_date DESC)` |
| 16 | `notification` | `notification_templates`, `notification_logs` | `UNIQUE(event_id, channel, recipient_address)` | `idx_noti_user(recipient_user_id, created_at DESC)` |

---

## 4.4 Lộ trình Flyway Migrations (`backend/src/main/resources/db/migration/`)

| File | Phase | Nội dung |
|---|---|---|
| `V1__init_schemas.sql` | Phase 0 | `CREATE SCHEMA IF NOT EXISTS ...` cho đủ 16 schema |
| `V2__identity_and_store.sql` | Phase 1 | `identity.*` (cơ bản) + `store.*` |
| `V3__catalog_tables.sql` | Phase 1 | `catalog.*` (categories, brands, products, skus, barcodes, store_prices, images) |
| `V4__inventory_core.sql` | Phase 1 | `inventory_batches`, `store_stock_balances`, `stock_reservations`, `stock_movements` |
| `V5__cart_ordering_payment_fulfillment_mvp.sql` | Phase 1 | `cart.*`, `ordering.*`, `payment.{payments,webhook_logs,refunds}`, `fulfillment.{pick_lists,shipments}`, `notification.notification_logs` |
| `V6__promotion_and_loyalty.sql` | Phase 2 | `promotion.*` (promotions, targets, vouchers, usages, loyalty tiers/accounts/transactions) |
| `V7__procurement_and_inventory_ops.sql` | Phase 2 | `procurement.*` (suppliers, PR, PO, GRN+QC, RTV, AP) + `inventory.{stock_takes,transfers,write_offs}` |
| `V8__fulfillment_cod_and_aftersales.sql` | Phase 2 | `fulfillment.{routes,cod_remittances}`, `aftersales.*`, `review.*` |
| `V9__support_einvoice_audit_reporting.sql` | Phase 2 | `support.*`, `einvoice.*`, `identity.{consent_logs,audit_logs,system_settings}`, `payment.reconciliations`, `reporting.*` |
| `V10__shared_outbox_tables.sql` | Phase 3 | `shared.outbox_events`, `shared.processed_events` |
| `V11__catalog_vietnamese_fts.sql` | Phase 3 | Extension `unaccent`, `pg_trgm` + GIN trigram index tìm kiếm tiếng Việt không dấu |
| `db/seed/V99__dev_seed.sql` | Dev only | Chỉ load qua `spring.flyway.locations=classpath:db/migration,classpath:db/seed` trong profile `dev` |

> [!WARNING]
> **Tương thích H2 vs PostgreSQL khi viết test:** H2 hiện tại trong `backend/src/test/resources/application.properties` **không** hỗ trợ đầy đủ `JSONB`, `partial unique index WHERE ...`, `FOR UPDATE SKIP LOCKED`, `pg_trgm` hay `unaccent`. Vì vậy dùng **Unit Test (không DB)** cho logic domain, và dùng **Testcontainers PostgreSQL 16** cho mọi Repository & Integration test!
