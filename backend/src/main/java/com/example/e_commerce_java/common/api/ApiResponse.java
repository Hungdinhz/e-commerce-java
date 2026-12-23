package com.example.e_commerce_java.common.api;

import com.example.e_commerce_java.common.exception.ErrorCode;
import com.fasterxml.jackson.annotation.JsonInclude;
import org.slf4j.MDC;

import java.time.Instant;
import java.util.List;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record ApiResponse<T>(
		boolean success,
		String code,
		String message,
		T data,
		List<FieldViolation> errors,
		String traceId,
		Instant timestamp
) {

	public static <T> ApiResponse<T> ok(T data) {
		return ok(data, ErrorCode.OK.getDefaultMessage());
	}

	public static <T> ApiResponse<T> ok(T data, String message) {
		return new ApiResponse<>(
				true,
				ErrorCode.OK.getCode(),
				message,
				data,
				null,
				currentTraceId(),
				Instant.now()
		);
	}

	public static <T> ApiResponse<T> created(T data) {
		return new ApiResponse<>(
				true,
				ErrorCode.OK.getCode(),
				"Tạo mới thành công",
				data,
				null,
				currentTraceId(),
				Instant.now()
		);
	}

	public static ApiResponse<Void> okMessage(String message) {
		return ok(null, message);
	}

	public static ApiResponse<Void> error(ErrorCode errorCode, String message, List<FieldViolation> errors) {
		return new ApiResponse<>(
				false,
				errorCode.getCode(),
				message != null && !message.isBlank() ? message : errorCode.getDefaultMessage(),
				null,
				errors == null || errors.isEmpty() ? null : errors,
				currentTraceId(),
				Instant.now()
		);
	}

	public static ApiResponse<Void> error(ErrorCode errorCode, String message) {
		return error(errorCode, message, null);
	}

	private static String currentTraceId() {
		return MDC.get("traceId");
	}
}
