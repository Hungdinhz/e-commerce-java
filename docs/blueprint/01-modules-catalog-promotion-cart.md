# 01 — Nghiệp Vụ: Danh Mục Sản Phẩm, Giá & Khuyến Mãi, Giỏ Hàng & Checkout

> Tài liệu đặc tả chi tiết **Module 2.1 (`catalog`)**, **Module 2.2 (`promotion`)** và **Module 2.3 (`cart`)** gồm: mục tiêu, use cases, quy tắc nghiệp vụ, edge cases, state machine, SQL DDL PostgreSQL, REST API Contract và thuật toán cốt lõi.

---

## 2.1 Danh mục sản phẩm (`catalog`)

### Mục tiêu & Phạm vi
Quản lý dữ liệu chủ (master data) toàn bộ hàng hóa của chuỗi siêu thị từ FMCG đến thực phẩm tươi sống/mát/đông lạnh, hỗ trợ **đa đơn vị tính & quy đổi về đơn vị tồn kho gốc**, **nhiều barcode trên cùng 1 SKU**, **hàng cân đo theo trọng lượng**, **ngưỡng hạn sử dụng bán online**, **thuế suất GTGT theo sản phẩm** và **giá ghi đè theo chi nhánh**.

### Use case chính
1. Quản lý cây danh mục 2–3 cấp (`parent_id` + `materialized_path` dạng `/thuc-pham-tuoi/thit-heo/` để lọc toàn bộ nhánh con bằng 1 truy vấn `LIKE`).
2. Quản lý thương hiệu (`brands`), sản phẩm gốc (`products`), danh sách đơn vị bán (`product_skus` — vd Lon 330ml / Lốc 6 lon / Thùng 24 lon; Khay 500g / Cân kg), mã vạch (`sku_barcodes`) và hình ảnh (`product_images` qua interface `FileStorageService`).
3. Thiết lập giá chuẩn toàn chuỗi (`base_price`, `list_price`) và ghi đè giá hoặc bật/tắt bán tại từng chi nhánh (`store_product_prices`).
4. Khách hàng tìm kiếm, lọc theo danh mục/thương hiệu/vùng nhiệt độ/khoảng giá/còn hàng tại `storeId` và xem chi tiết SP kèm toàn bộ các đơn vị bán hiện có.

### Quy tắc nghiệp vụ
- `BR-CAT-01` **Quy đổi tồn kho về `base_unit`:** Kho chỉ quản lý tồn theo `product_id` ở đơn vị gốc `base_unit` (`LON`, `HOP`, `GOI`, `CHAI`, `KG`, `CAI`). Mỗi SKU phải có `conversion_factor > 0` (vd `1 Thùng = 24.000 LON`). Số lượng SKU khách thấy còn bán tại chi nhánh = `FLOOR(available_base_qty / conversion_factor)` (với `UNIT`) hoặc `available_base_qty` (với `WEIGHT`).
- `BR-CAT-02` **Phân loại nhiệt độ bảo quản (`storage_type`):** Bắt buộc 1 trong 4 giá trị: `AMBIENT` (nhiệt độ thường), `CHILLED` (mát 0–4°C), `FROZEN` (đông lạnh ≤ -18°C), `FRESH` (tươi sống). Thuộc tính này chi phối thứ tự nhặt hàng, tách túi lạnh, phụ phí vận chuyển và thời hạn đổi trả.
- `BR-CAT-03` **Hàng cân đo (`sale_type = WEIGHT`):** Khai báo `min_order_qty` (vd `0.300 kg`), `qty_step` (`0.100 kg`), `avg_unit_weight_kg` (ước lượng 1 bó/con), `weight_tolerance_pct` (mặc định `5.00%`). Hỗ trợ giải mã **barcode cân siêu thị (EAN-13 tiền tố `20`–`29`)**: 2 số prefix + 5 số mã PLU (`plu_code`) + 5 số trọng lượng (gram) + 1 check digit để Picker quét thẳng tem cân điện tử.
- `BR-CAT-04` **Ngưỡng hạn sử dụng tối thiểu bán online (`min_shelf_life_days`):** Ví dụ rau ăn lá `1`, thịt/cá tươi `1`, sữa thanh trùng `3`, sữa tiệt trùng `15`, mì gói `30`; hàng phi thực phẩm (`has_expiry = false`, vd nước rửa chén) để `0`.
- `BR-CAT-05` **Thuế suất GTGT (`vat_rate`):** Gắn trên từng `Product` (`0%` nông sản sơ chế/không chịu thuế, `5%`, `8%` theo chính sách giảm thuế từng kỳ, `10%` chuẩn — *Nguồn: Luật Thuế GTGT & các Nghị định giảm thuế GTGT hiện hành*). Snapshot vào `order_items` lúc đặt.
- `BR-CAT-06` **Giá hiệu lực tại chi nhánh:** `effective_price = COALESCE(spp.sale_price, sku.base_price)` khi bản ghi `store_product_prices` có `is_available = TRUE` và nằm trong khoảng `[effective_from, effective_to]`. Nếu `spp.is_available = FALSE`, ẩn SKU tại riêng chi nhánh đó.
- `BR-CAT-07` **Cấm xóa cứng:** Sản phẩm/SKU đã phát sinh dữ liệu kho hoặc đơn hàng chỉ được chuyển sang `INACTIVE` hoặc `DISCONTINUED`.

### Edge cases thực tế
- **Đổi bao bì có 2 barcode song song:** Nhà sản xuất đổi bao bì Tết có EAN-13 mới trong khi kho vẫn còn lô cũ → tách bảng `sku_barcodes` (`1 SKU : N barcodes`).
- **Hết SKU lớn nhưng còn SKU nhỏ:** Kho còn `20 lon` → SKU `Thùng 24` hiển thị *Hết hàng*, nhưng `Lốc 6` (còn 3 lốc) và `Lon lẻ` (còn 20 lon) vẫn bán bình thường.
- **Trùng slug khi đổi tên SP:** Không tự đổi `slug` của sản phẩm đang `ACTIVE` (tránh gãy link SEO/bookmark); nếu đổi phải lưu redirect hoặc kiểm tra unique.

### State Machine (`Product.status`)
```mermaid
stateDiagram-v2
    [*] --> DRAFT: Admin tao moi
    DRAFT --> ACTIVE: Du anh + SKU mac dinh + gia
    ACTIVE --> INACTIVE: Tam ngung ban toan chuoi
    INACTIVE --> ACTIVE: Mo ban lai
    ACTIVE --> DISCONTINUED: Ngung kinh doanh vinh vien
    INACTIVE --> DISCONTINUED: Ngung kinh doanh vinh vien
```

### Dữ liệu cốt lõi (Schema `catalog`)
```sql
CREATE TABLE catalog.categories (
    id          UUID PRIMARY KEY,
    parent_id   UUID NULL REFERENCES catalog.categories(id),
    name        VARCHAR(120) NOT NULL,
    slug        VARCHAR(140) NOT NULL UNIQUE,
    path        VARCHAR(500) NOT NULL, -- VD: /thuc-pham-tuoi/thit-heo/
    image_url   VARCHAR(500),
    sort_order  INT          NOT NULL DEFAULT 0,
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE catalog.brands (
    id        UUID PRIMARY KEY,
    name      VARCHAR(120) NOT NULL UNIQUE,
    slug      VARCHAR(140) NOT NULL UNIQUE,
    logo_url  VARCHAR(500),
    is_active BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE catalog.products (
    id                  UUID PRIMARY KEY,
    category_id         UUID           NOT NULL REFERENCES catalog.categories(id),
    brand_id            UUID           NULL REFERENCES catalog.brands(id),
    name                VARCHAR(255)   NOT NULL,
    slug                VARCHAR(280)   NOT NULL UNIQUE,
    short_description   VARCHAR(500),
    description         TEXT,
    base_unit           VARCHAR(20)    NOT NULL, -- LON, HOP, GOI, CHAI, KG, CAI
    storage_type        VARCHAR(20)    NOT NULL CHECK (storage_type IN ('AMBIENT','CHILLED','FROZEN','FRESH')),
    sale_type           VARCHAR(20)    NOT NULL DEFAULT 'UNIT' CHECK (sale_type IN ('UNIT','WEIGHT')),
    has_expiry          BOOLEAN        NOT NULL DEFAULT TRUE,
    min_shelf_life_days INT            NOT NULL DEFAULT 7 CHECK (min_shelf_life_days >= 0),
    vat_rate            NUMERIC(4, 2)  NOT NULL DEFAULT 8.00 CHECK (vat_rate IN (0, 5, 8, 10)),
    origin_country      VARCHAR(80),
    default_aisle       VARCHAR(40),             -- VD: A03-K2
    avg_rating          NUMERIC(3, 2)  NOT NULL DEFAULT 0.00,
    review_count        INT            NOT NULL DEFAULT 0,
    sold_count          BIGINT         NOT NULL DEFAULT 0,
    status              VARCHAR(20)    NOT NULL DEFAULT 'DRAFT',
    created_at          TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE catalog.product_skus (
    id                   UUID PRIMARY KEY,
    product_id           UUID           NOT NULL REFERENCES catalog.products(id),
    sku_code             VARCHAR(60)    NOT NULL UNIQUE, -- VD: VNM-ST-180ML-L4
    plu_code             VARCHAR(10)    NULL UNIQUE,     -- Ma 5 so cho hang can dien tu
    unit_name            VARCHAR(50)    NOT NULL,        -- VD: Loc 4 hop 180ml
    pack_spec            VARCHAR(100),                   -- VD: 4 hop x 180ml
    conversion_factor    NUMERIC(10, 3) NOT NULL CHECK (conversion_factor > 0),
    weight_kg            NUMERIC(10, 3) NOT NULL DEFAULT 0.000,
    list_price           NUMERIC(12, 2) NOT NULL CHECK (list_price >= 0),
    base_price           NUMERIC(12, 2) NOT NULL CHECK (base_price >= 0),
    min_order_qty        NUMERIC(10, 3) NOT NULL DEFAULT 1.000,
    qty_step             NUMERIC(10, 3) NOT NULL DEFAULT 1.000,
    avg_unit_weight_kg   NUMERIC(10, 3) NULL,
    weight_tolerance_pct NUMERIC(5, 2)  NOT NULL DEFAULT 0.00,
    is_default_sku       BOOLEAN        NOT NULL DEFAULT FALSE,
    is_active            BOOLEAN        NOT NULL DEFAULT TRUE
);

CREATE TABLE catalog.sku_barcodes (
    id         UUID PRIMARY KEY,
    sku_id     UUID        NOT NULL REFERENCES catalog.product_skus(id) ON DELETE CASCADE,
    barcode    VARCHAR(32) NOT NULL UNIQUE,
    is_primary BOOLEAN     NOT NULL DEFAULT FALSE
);

CREATE TABLE catalog.store_product_prices (
    id             UUID PRIMARY KEY,
    store_id       UUID           NOT NULL, -- ID-only -> store.stores
    sku_id         UUID           NOT NULL REFERENCES catalog.product_skus(id),
    sale_price     NUMERIC(12, 2) NULL CHECK (sale_price >= 0),
    is_available   BOOLEAN        NOT NULL DEFAULT TRUE,
    effective_from TIMESTAMPTZ    NULL,
    effective_to   TIMESTAMPTZ    NULL,
    updated_at     TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    UNIQUE (store_id, sku_id)
);

CREATE TABLE catalog.product_images (
    id         UUID PRIMARY KEY,
    product_id UUID         NOT NULL REFERENCES catalog.products(id) ON DELETE CASCADE,
    sku_id     UUID         NULL REFERENCES catalog.product_skus(id),
    image_url  VARCHAR(500) NOT NULL,
    alt_text   VARCHAR(200),
    sort_order INT          NOT NULL DEFAULT 0,
    is_primary BOOLEAN      NOT NULL DEFAULT FALSE
);
```

### REST API Contract chính (`catalog`)
| Method | Path | Role | Ghi chú |
|---|---|---|---|
| `GET` | `/api/v1/categories/tree` | Public | Cây danh mục `is_active = true` (cache Redis ở Phase 3) |
| `GET` | `/api/v1/products` | Public | Query: `storeId` (bắt buộc), `categorySlug`, `brandId`, `storageType`, `minPrice`, `maxPrice`, `inStockOnly`, `q`, `sort`, `page`, `size` |
| `GET` | `/api/v1/products/{slug}` | Public | Query: `storeId`; trả chi tiết + tất cả SKU + giá hiệu lực + tồn khả dụng từng SKU |
| `GET` | `/api/v1/products/by-barcode/{barcode}` | `PICKER`, `WAREHOUSE_STAFF` | Tự nhận diện EAN-13 thường hoặc barcode cân tiền tố `20–29` trả `{skuId, parsedWeightKg}` |
| `POST/PUT` | `/api/v1/admin/products` | `ADMIN`, `MARKETING` | Tạo/cập nhật Product & SKU; kiểm tra `conversion_factor > 0` |
| `POST` | `/api/v1/admin/products/{id}/images` | `ADMIN`, `MARKETING` | Validate magic bytes JPEG/PNG/WEBP, max 5MB, qua `FileStorageService` |
| `PUT` | `/api/v1/manager/stores/{storeId}/prices/{skuId}` | `STORE_MANAGER`, `ADMIN` | Ghi đè giá / bật tắt bán tại chi nhánh (ghi `audit_logs` + evict cache) |

---

## 2.2 Giá & Khuyến mãi (`promotion`)

### Mục tiêu & Phạm vi
Cung cấp **Pricing Engine** tách biệt khỏi `OrderService`, hỗ trợ đầy đủ hình thức khuyến mãi siêu thị (giảm giá sản phẩm, xả hàng cận date, giá khung giờ *Happy Hour*, Flash Sale, Combo, Mua X tặng Y, Voucher đơn hàng & Freeship, tiêu điểm Loyalty) kèm giới hạn số lượng và chống lạm dụng.

### Use case chính
1. Tạo chương trình khuyến mãi cấp sản phẩm (`ITEM_DISCOUNT`, `NEAR_EXPIRY_CLEARANCE`, `HAPPY_HOUR`, `FLASH_SALE`, `COMBO`, `BUY_X_GET_Y`).
2. Tạo và phát hành Voucher (`ORDER_PERCENT` có trần `max_discount_amount`, `ORDER_FIXED`, `FREE_SHIPPING`), gắn điều kiện `min_order_amount`, danh mục/chi nhánh áp dụng, hạng thành viên, giới hạn tổng lượt & lượt/user.
3. Chạy `PromotionFacade.calculatePricing(...)` trả chi tiết từng tầng giảm giá và phân bổ *pro-rata* về từng dòng hàng.
4. Claim / Release lượt voucher & điểm Loyalty nguyên tử lúc Checkout / Hủy đơn.

### Quy tắc nghiệp vụ
- `BR-PRO-01` **Pipeline cộng dồn 4 tầng bắt buộc:**
  1. **Tầng 1 (Cấp sản phẩm):** Giá khung giờ / Xả cận date / Flash Sale / Combo / BXGY — mỗi dòng hàng chỉ chọn **1 chương trình lợi nhất** (trừ khi `stackable = true`).
  2. **Tầng 2 (Voucher đơn hàng):** Tối đa **1 voucher** `scope = ORDER`; ngưỡng `min_order_amount` tính trên tổng tiền hàng **sau Tầng 1**.
  3. **Tầng 3 (Voucher vận chuyển):** Tối đa **1 voucher** `scope = SHIPPING` (chỉ giảm trên phí giao hàng, tối đa bằng `shipping_fee`).
  4. **Tầng 4 (Tiêu điểm Loyalty):** Quy đổi `1 điểm = 10 VND`, trần tối đa **20%** giá trị tiền hàng sau Tầng 2. Tiền hàng thanh toán tối thiểu `>= 0 VND`.
- `BR-PRO-02` **Hàng tặng (`BUY_X_GET_Y`):** Sinh thành dòng `order_item` độc lập (`is_gift = true`, `unit_price = 0`), **bắt buộc kiểm & trừ tồn kho thật**, và thể hiện trên HĐĐT là *"Hàng khuyến mãi không thu tiền"* theo Nghị định 123/2020/NĐ-CP.
- `BR-PRO-03` **Chống lạm dụng (Anti-abuse):**
  - Ràng buộc `max_qty_per_order`, `usage_limit_per_user`, `usage_limit_total` (`CHECK used_count <= usage_limit_total`).
  - Voucher `NEW_USER`: kiểm tra user chưa có đơn khác `CANCELLED` **và** kiểm tra trùng SĐT chuẩn hóa (E.164) + rate limit theo IP/device.
  - Chống lách `min_order_amount` (đặt 300k để hưởng mã giảm 50k rồi đòi trả món 250k): hoàn tiền tính trên `actual_line_amount` sau phân bổ *pro-rata* (và nếu trả 1 phần do "đổi ý" làm tổng đơn còn lại `< min_order_amount`, có thể thu hồi phần ưu đãi voucher tương ứng).
- `BR-PRO-04` **Phân bổ *Pro-Rata* không lệch 1 đồng:**
  ```text
  FUNCTION allocateProRata(lines[], totalOrderLevelDiscountVnd):
    totalNet = SUM(line.afterTier1Amount)
    IF totalNet == 0 OR totalOrderLevelDiscountVnd == 0: RETURN all zeros
    runningSum = 0
    FOR i = 0 TO lines.length - 1:
      IF i < lines.length - 1:
        share = FLOOR(totalOrderLevelDiscountVnd * lines[i].afterTier1Amount / totalNet)
        lines[i].allocatedDiscount = share
        runningSum += share
      ELSE:
        // Don toan bo phan du lam tron VND vao dong cuoi
        lines[i].allocatedDiscount = totalOrderLevelDiscountVnd - runningSum
  ```

### Edge cases thực tế
- **Chuyển khung giờ lúc bấm Checkout:** Khách thêm rau xả giá 19h–21h lúc 20:59, bấm đặt lúc 21:01 → Checkout re-price thấy tổng tăng → trả `409 PRICE_CHANGED` kèm `newPricing` để khách đồng ý trước khi trừ tiền.
- **Săn voucher/Flash Sale đồng thời:** Dùng SQL nguyên tử `UPDATE promotion.vouchers SET used_count = used_count + 1 WHERE id = :id AND (usage_limit_total IS NULL OR used_count < usage_limit_total)` (kết hợp Redis Lua Gatekeeper ở Phase 3).
- **Trả hàng combo/BXGY:** Mua 2 tặng 1 nhưng trả 1 sản phẩm chính → hệ thống yêu cầu trả kèm quà tặng hoặc trừ giá trị quà tặng khỏi tiền hoàn.

### State Machine (`Promotion.status`)
`DRAFT → SCHEDULED → ACTIVE ↔ PAUSED → ENDED / CANCELLED`.

### Dữ liệu cốt lõi (Schema `promotion`)
```sql
CREATE TABLE promotion.promotions (
    id                UUID PRIMARY KEY,
    code              VARCHAR(50)    NOT NULL UNIQUE,
    name              VARCHAR(200)   NOT NULL,
    promo_type        VARCHAR(30)    NOT NULL, -- ITEM_DISCOUNT, NEAR_EXPIRY_CLEARANCE, HAPPY_HOUR, FLASH_SALE, COMBO, BUY_X_GET_Y
    discount_type     VARCHAR(20)    NOT NULL, -- PERCENT, FIXED_AMOUNT, FIXED_PRICE
    discount_value    NUMERIC(12, 2) NOT NULL CHECK (discount_value >= 0),
    max_discount      NUMERIC(12, 2) NULL,
    store_id          UUID           NULL,     -- NULL = toan chuoi
    priority          INT            NOT NULL DEFAULT 10,
    stackable         BOOLEAN        NOT NULL DEFAULT FALSE,
    time_window_start TIME           NULL,     -- Dung cho HAPPY_HOUR (VD: 19:00)
    time_window_end   TIME           NULL,     -- VD: 21:00
    quota_total       INT            NULL,
    quota_used        INT            NOT NULL DEFAULT 0 CHECK (quota_used >= 0),
    max_qty_per_user  INT            NULL,
    rules_json        JSONB          NULL,     -- Cau hinh BXGY / Combo / Bac so luong
    starts_at         TIMESTAMPTZ    NOT NULL,
    ends_at           TIMESTAMPTZ    NOT NULL,
    status            VARCHAR(20)    NOT NULL DEFAULT 'DRAFT',
    CHECK (starts_at < ends_at),
    CHECK (quota_total IS NULL OR quota_used <= quota_total)
);

CREATE TABLE promotion.promotion_targets (
    id           UUID PRIMARY KEY,
    promotion_id UUID        NOT NULL REFERENCES promotion.promotions(id) ON DELETE CASCADE,
    target_type  VARCHAR(20) NOT NULL, -- CATEGORY, PRODUCT, SKU, BATCH
    target_id    UUID        NOT NULL
);

CREATE TABLE promotion.vouchers (
    id                   UUID PRIMARY KEY,
    code                 VARCHAR(40)    NOT NULL UNIQUE,
    name                 VARCHAR(200)   NOT NULL,
    scope                VARCHAR(20)    NOT NULL CHECK (scope IN ('ORDER','SHIPPING')),
    discount_type        VARCHAR(20)    NOT NULL CHECK (discount_type IN ('PERCENT','FIXED_AMOUNT')),
    discount_value       NUMERIC(12, 2) NOT NULL CHECK (discount_value > 0),
    max_discount_amount  NUMERIC(12, 2) NULL,
    min_order_amount     NUMERIC(12, 2) NOT NULL DEFAULT 0,
    min_loyalty_tier     VARCHAR(20)    NULL,
    new_user_only        BOOLEAN        NOT NULL DEFAULT FALSE,
    store_id             UUID           NULL,
    usage_limit_total    INT            NULL,
    usage_limit_per_user INT            NOT NULL DEFAULT 1,
    used_count           INT            NOT NULL DEFAULT 0 CHECK (used_count >= 0),
    starts_at            TIMESTAMPTZ    NOT NULL,
    ends_at              TIMESTAMPTZ    NOT NULL,
    is_active            BOOLEAN        NOT NULL DEFAULT TRUE,
    CHECK (usage_limit_total IS NULL OR used_count <= usage_limit_total)
);

CREATE TABLE promotion.voucher_usages (
    id              UUID PRIMARY KEY,
    voucher_id      UUID           NOT NULL REFERENCES promotion.vouchers(id),
    user_id         UUID           NOT NULL,
    order_id        UUID           NOT NULL,
    discount_amount NUMERIC(12, 2) NOT NULL,
    status          VARCHAR(20)    NOT NULL CHECK (status IN ('APPLIED','RELEASED')),
    used_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    UNIQUE (voucher_id, order_id)
);
```

---

## 2.3 Giỏ hàng & Checkout (`cart`)

### Mục tiêu & Phạm vi
Quản lý giỏ hàng theo chi nhánh (`store_id`) cho cả khách vãng lai (`guest_token`) lẫn khách đăng nhập (`user_id`), hỗ trợ lưu chính sách thay thế món (`substitution_policy`), đổi chi nhánh có cảnh báo chênh giá/tồn, merge giỏ khi đăng nhập, kiểm tra tồn khả dụng và tạm tính phí giao hàng trước khi tạo đơn.

### Use case chính
1. Thêm/cập nhật/xóa `cart_items`, nhập ghi chú chọn hàng (*"chọn trái vừa chín"*, *"lấy nạc ít mỡ"*).
2. Chọn `substitution_policy` cấp đơn và ghi đè cấp dòng (`CALL_ME`, `ALLOW_SIMILAR`, `REMOVE_ITEM`).
3. Đổi chi nhánh mua sắm: xem danh sách món thay đổi giá / hết hàng tại chi nhánh mới trước khi xác nhận.
4. Merge Guest Cart vào User Cart sau khi đăng nhập.
5. Gọi `POST /api/v1/cart/preview-checkout`: kiểm tồn realtime, chọn địa chỉ & `delivery_slot`, tính phí ship & Pricing 4 tầng.

### Quy tắc nghiệp vụ
- `BR-CART-01`: Giỏ hàng **không khóa tồn kho** (chỉ gọi `InventoryFacade` đọc tồn khả dụng hiển thị); tồn chỉ khóa khi bấm Checkout.
- `BR-CART-02`: Validate `quantity >= sku.min_order_qty` và `(quantity - min_order_qty) % qty_step == 0`, tối đa `100` dòng/giỏ.
- `BR-CART-03` **Công thức phí vận chuyển minh bạch:**
  `shipping_fee = base_fee(store, ward) + cold_chain_surcharge(nếu giỏ có CHILLED/FROZEN) + heavy_surcharge(nếu tổng weight_kg > 15kg) + slot.extra_fee`.
  Miễn phí `base_fee` nếu tiền hàng sau giảm Tầng 1+2 đạt `free_shipping_min` của khu vực giao.
- `BR-CART-04` **Công khai chính sách trước đặt hàng:** Màn hình Checkout bắt buộc hiển thị tóm tắt/link **Chính sách đồng kiểm khi nhận hàng** & **Chính sách đổi trả hoàn tiền** theo **Nghị định 85/2021/NĐ-CP** (sửa đổi NĐ 52/2013/NĐ-CP).

### Edge cases thực tế
- **Đổi chi nhánh khi giỏ có hàng:** Nếu `storeId` mới khác `cart.store_id`, lần gọi đầu trả `{requiresConfirmation: true, priceChangedItems[], outOfStockItems[]}`; chỉ cập nhật giỏ khi client gửi `confirmSwitch = true`.
- **Merge giỏ khác chi nhánh lúc login:** Trả cờ `storeConflict = true` cho FE hỏi khách (`USE_GUEST` mặc định hoặc `KEEP_USER`); nếu trùng chi nhánh, cộng dồn số lượng và kẹp trần theo tồn khả dụng hiện tại.
- **SKU bị ngừng bán trong lúc nằm giỏ:** Không trả lỗi 500; đánh dấu `itemStatus = UNAVAILABLE` để khách gỡ khỏi giỏ.

### Dữ liệu cốt lõi (Schema `cart`)
```sql
CREATE TABLE cart.carts (
    id                          UUID PRIMARY KEY,
    user_id                     UUID        NULL,
    guest_token                 VARCHAR(80) NULL,
    store_id                    UUID        NOT NULL,
    default_substitution_policy VARCHAR(20) NOT NULL DEFAULT 'CALL_ME'
                                CHECK (default_substitution_policy IN ('CALL_ME','ALLOW_SIMILAR','REMOVE_ITEM')),
    status                      VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
                                CHECK (status IN ('ACTIVE','CHECKED_OUT','MERGED')),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK ((user_id IS NOT NULL) <> (guest_token IS NOT NULL))
);
CREATE UNIQUE INDEX uq_cart_active_user  ON cart.carts(user_id)     WHERE status = 'ACTIVE' AND user_id IS NOT NULL;
CREATE UNIQUE INDEX uq_cart_active_guest ON cart.carts(guest_token) WHERE status = 'ACTIVE' AND guest_token IS NOT NULL;

CREATE TABLE cart.cart_items (
    id                  UUID PRIMARY KEY,
    cart_id             UUID           NOT NULL REFERENCES cart.carts(id) ON DELETE CASCADE,
    product_id          UUID           NOT NULL,
    sku_id              UUID           NOT NULL,
    quantity            NUMERIC(10, 3) NOT NULL CHECK (quantity > 0),
    substitution_policy VARCHAR(20)    NULL CHECK (substitution_policy IN ('CALL_ME','ALLOW_SIMILAR','REMOVE_ITEM')),
    note                VARCHAR(200),
    added_at            TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    UNIQUE (cart_id, sku_id)
);
```

### REST API Contract chính (`cart` & `promotion`)
| Method | Path | Role | Ghi chú |
|---|---|---|---|
| `GET` | `/api/v1/cart` | Public / `CUSTOMER` | Đọc bằng JWT hoặc `X-Guest-Token`, enrich giá & tồn realtime |
| `POST/PATCH/DELETE` | `/api/v1/cart/items/**` | Public / `CUSTOMER` | Validate `min_order_qty`, `qty_step`, cảnh báo nếu vượt tồn |
| `PATCH` | `/api/v1/cart/store` | Public / `CUSTOMER` | Body `{storeId, confirmSwitch}` |
| `POST` | `/api/v1/cart/merge` | `CUSTOMER` | Header `X-Guest-Token`, body `{strategy: USE_GUEST\|KEEP_USER}` |
| `POST` | `/api/v1/cart/preview-checkout` | `CUSTOMER` | Body `{addressId, deliverySlotId, orderVoucherCode, shippingVoucherCode, loyaltyPointsToUse}` |
| `GET` | `/api/v1/vouchers/available` | `CUSTOMER` | Lọc voucher đủ điều kiện theo `storeId` & `subtotal` |
| `POST/PUT` | `/api/v1/admin/promotions/**`, `/api/v1/admin/vouchers/**` | `ADMIN`, `MARKETING` | Quản lý chương trình KM & Voucher |
