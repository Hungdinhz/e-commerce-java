package com.example.e_commerce_java.common.exception;

import lombok.Getter;
import org.springframework.http.HttpStatus;

@Getter
public enum ErrorCode {
	// Generic
	OK(HttpStatus.OK, "OK", "Thành công"),
	VALIDATION_ERROR(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu đầu vào không hợp lệ"),
	BAD_REQUEST(HttpStatus.BAD_REQUEST, "BAD_REQUEST", "Yêu cầu không hợp lệ"),
	UNAUTHORIZED(HttpStatus.UNAUTHORIZED, "UNAUTHORIZED", "Chưa xác thực hoặc phiên đăng nhập đã hết hạn"),
	FORBIDDEN(HttpStatus.FORBIDDEN, "FORBIDDEN", "Bạn không có quyền thực hiện thao tác này"),
	RESOURCE_NOT_FOUND(HttpStatus.NOT_FOUND, "RESOURCE_NOT_FOUND", "Không tìm thấy dữ liệu yêu cầu"),
	CONFLICT(HttpStatus.CONFLICT, "CONFLICT", "Dữ liệu bị xung đột"),
	METHOD_NOT_ALLOWED(HttpStatus.METHOD_NOT_ALLOWED, "METHOD_NOT_ALLOWED", "Phương thức HTTP không được hỗ trợ"),
	TOO_MANY_REQUESTS(HttpStatus.TOO_MANY_REQUESTS, "TOO_MANY_REQUESTS", "Quá nhiều yêu cầu, vui lòng thử lại sau"),
	INTERNAL_ERROR(HttpStatus.INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "Lỗi hệ thống nội bộ"),

	// Identity & Auth
	AUTH_INVALID_CREDENTIALS(HttpStatus.UNAUTHORIZED, "AUTH_INVALID_CREDENTIALS", "Email/SĐT hoặc mật khẩu không đúng"),
	AUTH_TOKEN_REUSED(HttpStatus.UNAUTHORIZED, "AUTH_TOKEN_REUSED", "Phát hiện sử dụng lại refresh token, vui lòng đăng nhập lại"),
	AUTH_STORE_SCOPE_DENIED(HttpStatus.FORBIDDEN, "AUTH_STORE_SCOPE_DENIED", "Không có quyền thao tác ngoài phạm vi chi nhánh được gán"),

	// Store & Delivery Slot
	STORE_SLOT_FULL(HttpStatus.CONFLICT, "STORE_SLOT_FULL", "Khung giờ giao hàng đã đầy hoặc đã quá giờ chốt đơn"),
	STORE_OUT_OF_SERVICE_AREA(HttpStatus.UNPROCESSABLE_CONTENT, "STORE_OUT_OF_SERVICE_AREA", "Địa chỉ nằm ngoài khu vực giao hàng của chi nhánh"),

	// Inventory & FEFO
	INV_INSUFFICIENT_STOCK(HttpStatus.CONFLICT, "INV_INSUFFICIENT_STOCK", "Tồn kho khả dụng không đủ cho số lượng đặt"),
	INV_BATCH_BELOW_SHELF_LIFE(HttpStatus.UNPROCESSABLE_CONTENT, "INV_BATCH_BELOW_SHELF_LIFE", "Lô hàng không đạt ngưỡng hạn sử dụng tối thiểu bán online"),

	// Cart & Promotion
	CART_STORE_MISMATCH(HttpStatus.CONFLICT, "CART_STORE_MISMATCH", "Giỏ hàng đang gắn với chi nhánh khác"),
	PRO_VOUCHER_EXHAUSTED(HttpStatus.CONFLICT, "PRO_VOUCHER_EXHAUSTED", "Mã giảm giá đã hết lượt sử dụng hoặc không hợp lệ"),
	PRO_PRICE_CHANGED(HttpStatus.CONFLICT, "PRO_PRICE_CHANGED", "Giá sản phẩm hoặc khuyến mãi vừa thay đổi, vui lòng xác nhận lại"),

	// Ordering & Payment
	ORD_INVALID_TRANSITION(HttpStatus.CONFLICT, "ORD_INVALID_TRANSITION", "Chuyển đổi trạng thái đơn hàng không hợp lệ"),
	ORD_IDEMPOTENCY_CONFLICT(HttpStatus.CONFLICT, "ORD_IDEMPOTENCY_CONFLICT", "Idempotency-Key đã được dùng cho một yêu cầu khác"),
	PAY_INVALID_SIGNATURE(HttpStatus.BAD_REQUEST, "PAY_INVALID_SIGNATURE", "Chữ ký webhook thanh toán không hợp lệ"),
	PAY_AMOUNT_MISMATCH(HttpStatus.UNPROCESSABLE_CONTENT, "PAY_AMOUNT_MISMATCH", "Số tiền thanh toán không khớp với giá trị đơn hàng"),

	// Procurement, Aftersales & E-Invoice
	PUR_QC_TEMP_EXCEEDED(HttpStatus.UNPROCESSABLE_CONTENT, "PUR_QC_TEMP_EXCEEDED", "Nhiệt độ kiểm tra QC vượt ngưỡng bảo quản cho phép"),
	PUR_THREE_WAY_MISMATCH(HttpStatus.CONFLICT, "PUR_THREE_WAY_MISMATCH", "Đối chiếu 3 chiều PO - GRN - Hóa đơn NCC bị sai lệch"),
	RET_WINDOW_EXPIRED(HttpStatus.UNPROCESSABLE_CONTENT, "RET_WINDOW_EXPIRED", "Đã quá thời hạn yêu cầu đổi trả cho nhóm hàng này"),
	TAX_INVOICE_ALREADY_ISSUED(HttpStatus.CONFLICT, "TAX_INVOICE_ALREADY_ISSUED", "Hóa đơn điện tử đã phát hành, phải lập hóa đơn điều chỉnh");

	private final HttpStatus httpStatus;
	private final String code;
	private final String defaultMessage;

	ErrorCode(HttpStatus httpStatus, String code, String defaultMessage) {
		this.httpStatus = httpStatus;
		this.code = code;
		this.defaultMessage = defaultMessage;
	}
}
