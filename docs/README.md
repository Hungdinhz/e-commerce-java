# Tài Liệu Thiết Kế Hệ Thống Supermarket E-Commerce Omnichannel

Thư mục này chứa trọn bộ **Master Blueprint nghiệp vụ & kỹ thuật** (bản Markdown chia theo từng miền nghiệp vụ + 9 sơ đồ PNG tiếng Việt + file Word `.docx`) cho dự án `e-commerce-java`.

## 1. File Word tổng hợp (đọc / in offline)

- **[Supermarket-Ecommerce-Blueprint-v1.docx](word/Supermarket-Ecommerce-Blueprint-v1.docx)** — Bản Word hoàn chỉnh gồm trang bìa, mục lục tự động, 9 chương chi tiết và 9 sơ đồ PNG tiếng Việt (200 DPI).
  - *Mẹo xem trong Microsoft Word:* bấm chuột phải vào khung **Mục lục** → chọn **Update Field → Update entire table** (hoặc `Ctrl+A` rồi `F9`) để Word tự cập nhật số trang.

## 2. Bộ tài liệu Markdown theo nghiệp vụ (`docs/blueprint/`)

| Chương | Tài liệu | Phạm vi chính |
|---|---|---|
| **00** | [00-overview-assumptions-actors-moscow.md](blueprint/00-overview-assumptions-actors-moscow.md) | Giả định, đồng bộ hiện trạng repo, 11 ADR, 10 Actors & quyền, MoSCoW 4 Phase |
| **01** | [01-modules-catalog-promotion-cart.md](blueprint/01-modules-catalog-promotion-cart.md) | Danh mục đa ĐVT/VAT/giá chi nhánh (`catalog`), Pricing 4 tầng/Pro-rata (`promotion`), Giỏ hàng & Phí ship (`cart`) |
| **02** | [02-modules-payment-ordering-fulfillment.md](blueprint/02-modules-payment-ordering-fulfillment.md) | Thanh toán COD/VNPay/MoMo/NĐ 52 (`payment`), Đơn hàng & State Machine (`ordering`), Chi nhánh/PickList FEFO/Đối soát COD (`store`, `fulfillment`) |
| **03** | [03-modules-inventory-procurement.md](blueprint/03-modules-inventory-procurement.md) | Kho 2 tầng FEFO/Kiểm kê/Điều chuyển/Hao hụt (`inventory`), Mua hàng PR/PO/GRN+QC/RTV/Công nợ AP 3-Way Match (`procurement`) |
| **04** | [04-modules-aftersales-loyalty-support-einvoice-reporting-rbac.md](blueprint/04-modules-aftersales-loyalty-support-einvoice-reporting-rbac.md) | Đổi trả tươi sống vs đồ khô (`aftersales`), Loyalty & Địa chỉ 2 cấp VN 2025, CSKH SLA (`support`), HĐĐT NĐ 70/2025 & Kế toán (`einvoice`), Báo cáo (`reporting`), RBAC & Audit Log (`identity`) |
| **05** | [05-e2e-business-flows.md](blueprint/05-e2e-business-flows.md) | Trọn bộ **7 luồng nghiệp vụ End-to-End** (sơ đồ Mermaid + nhánh ngoại lệ) |
| **06** | [06-postgresql-data-model.md](blueprint/06-postgresql-data-model.md) | ERD tổng thể, quy hoạch **16 PostgreSQL Schemas** (~59 bảng), ràng buộc, index & Flyway `V1`–`V11` |
| **07** | [07-technical-architecture-redis-kafka-microservices.md](blueprint/07-technical-architecture-redis-kafka-microservices.md) | Modular Monolith & ArchUnit, tách Microservices 6 đợt, Kafka 15 events + Outbox + DLT, Redis 6 cases + Lua Flash Sale, 5 bài toán khó, API map, Docker Compose profiles & Phi chức năng |
| **08** | [08-roadmap-and-risks.md](blueprint/08-roadmap-and-risks.md) | Lộ trình **Phase 0–4** cho 1 developer solo (~15–18h/tuần), checklist `- [ ]`, bảng Mock/Cắt bỏ, Seed Data siêu thị & **12 rủi ro thực chiến** |

## 3. Tự động tái tạo Sơ đồ PNG & File Word

Mỗi khi bạn chỉnh sửa nội dung trong `docs/blueprint/*.md`, chạy 2 lệnh sau từ thư mục gốc repo (yêu cầu Python 3.10+ đã cài `python-docx`, `matplotlib`, `Pillow`):

```powershell
python docs/scripts/render_diagrams.py
python docs/scripts/build_docx.py
```

- Script vẽ 9 sơ đồ PNG: [docs/scripts/render_diagrams.py](scripts/render_diagrams.py) → xuất vào `docs/word/diagrams/`.
- Script biên dịch Word: [docs/scripts/build_docx.py](scripts/build_docx.py) → xuất vào `docs/word/Supermarket-Ecommerce-Blueprint-v1.docx`.

## 4. Tài liệu tham khảo lịch sử

- [supermarket-ecommerce-development-plan (1).md](supermarket-ecommerce-development-plan%20%281%29.md) — Bản phác thảo ban đầu (giữ lại để tham khảo lịch sử; các thiết kế chuẩn mới nhất đã được đồng bộ trong `docs/blueprint/`).
