package com.example.e_commerce_java.common.exception;

import com.example.e_commerce_java.common.api.FieldViolation;
import lombok.Getter;

import java.util.List;

@Getter
public class BusinessException extends RuntimeException {

	private final ErrorCode errorCode;
	private final List<FieldViolation> violations;

	public BusinessException(ErrorCode errorCode) {
		super(errorCode.getDefaultMessage());
		this.errorCode = errorCode;
		this.violations = List.of();
	}

	public BusinessException(ErrorCode errorCode, String message) {
		super(message);
		this.errorCode = errorCode;
		this.violations = List.of();
	}

	public BusinessException(ErrorCode errorCode, String message, List<FieldViolation> violations) {
		super(message);
		this.errorCode = errorCode;
		this.violations = violations == null ? List.of() : List.copyOf(violations);
	}
}
