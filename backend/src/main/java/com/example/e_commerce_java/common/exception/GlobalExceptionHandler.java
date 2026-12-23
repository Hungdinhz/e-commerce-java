package com.example.e_commerce_java.common.exception;

import com.example.e_commerce_java.common.api.ApiResponse;
import com.example.e_commerce_java.common.api.FieldViolation;
import jakarta.validation.ConstraintViolationException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingRequestHeaderException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

import java.util.List;

@Slf4j
@RestControllerAdvice
public class GlobalExceptionHandler {

	@ExceptionHandler(BusinessException.class)
	public ResponseEntity<ApiResponse<Void>> handleBusinessException(BusinessException ex) {
		ErrorCode code = ex.getErrorCode();
		log.warn("Business error [{}]: {}", code.getCode(), ex.getMessage());
		return ResponseEntity
				.status(code.getHttpStatus())
				.body(ApiResponse.error(code, ex.getMessage(), ex.getViolations()));
	}

	@ExceptionHandler(MethodArgumentNotValidException.class)
	public ResponseEntity<ApiResponse<Void>> handleValidation(MethodArgumentNotValidException ex) {
		List<FieldViolation> violations = ex.getBindingResult().getFieldErrors().stream()
				.map(err -> new FieldViolation(err.getField(), err.getDefaultMessage(), err.getRejectedValue()))
				.toList();
		return ResponseEntity
				.status(ErrorCode.VALIDATION_ERROR.getHttpStatus())
				.body(ApiResponse.error(ErrorCode.VALIDATION_ERROR, ErrorCode.VALIDATION_ERROR.getDefaultMessage(), violations));
	}

	@ExceptionHandler(ConstraintViolationException.class)
	public ResponseEntity<ApiResponse<Void>> handleConstraintViolation(ConstraintViolationException ex) {
		List<FieldViolation> violations = ex.getConstraintViolations().stream()
				.map(v -> new FieldViolation(v.getPropertyPath().toString(), v.getMessage(), v.getInvalidValue()))
				.toList();
		return ResponseEntity
				.status(ErrorCode.VALIDATION_ERROR.getHttpStatus())
				.body(ApiResponse.error(ErrorCode.VALIDATION_ERROR, ErrorCode.VALIDATION_ERROR.getDefaultMessage(), violations));
	}

	@ExceptionHandler({
			HttpMessageNotReadableException.class,
			MethodArgumentTypeMismatchException.class,
			MissingRequestHeaderException.class,
			IllegalArgumentException.class
	})
	public ResponseEntity<ApiResponse<Void>> handleBadRequest(Exception ex) {
		log.warn("Bad request: {}", ex.getMessage());
		return ResponseEntity
				.status(ErrorCode.BAD_REQUEST.getHttpStatus())
				.body(ApiResponse.error(ErrorCode.BAD_REQUEST, ex.getMessage()));
	}

	@ExceptionHandler(AuthenticationException.class)
	public ResponseEntity<ApiResponse<Void>> handleAuthentication(AuthenticationException ex) {
		return ResponseEntity
				.status(ErrorCode.UNAUTHORIZED.getHttpStatus())
				.body(ApiResponse.error(ErrorCode.UNAUTHORIZED, ErrorCode.UNAUTHORIZED.getDefaultMessage()));
	}

	@ExceptionHandler(AccessDeniedException.class)
	public ResponseEntity<ApiResponse<Void>> handleAccessDenied(AccessDeniedException ex) {
		return ResponseEntity
				.status(ErrorCode.FORBIDDEN.getHttpStatus())
				.body(ApiResponse.error(ErrorCode.FORBIDDEN, ErrorCode.FORBIDDEN.getDefaultMessage()));
	}

	@ExceptionHandler(NoResourceFoundException.class)
	public ResponseEntity<ApiResponse<Void>> handleNotFound(NoResourceFoundException ex) {
		return ResponseEntity
				.status(ErrorCode.RESOURCE_NOT_FOUND.getHttpStatus())
				.body(ApiResponse.error(ErrorCode.RESOURCE_NOT_FOUND, "Đường dẫn không tồn tại: /" + ex.getResourcePath()));
	}

	@ExceptionHandler(HttpRequestMethodNotSupportedException.class)
	public ResponseEntity<ApiResponse<Void>> handleMethodNotAllowed(HttpRequestMethodNotSupportedException ex) {
		return ResponseEntity
				.status(ErrorCode.METHOD_NOT_ALLOWED.getHttpStatus())
				.body(ApiResponse.error(ErrorCode.METHOD_NOT_ALLOWED, ex.getMessage()));
	}

	@ExceptionHandler(Exception.class)
	public ResponseEntity<ApiResponse<Void>> handleUnexpected(Exception ex) {
		log.error("Unhandled exception", ex);
		return ResponseEntity
				.status(ErrorCode.INTERNAL_ERROR.getHttpStatus())
				.body(ApiResponse.error(ErrorCode.INTERNAL_ERROR, ErrorCode.INTERNAL_ERROR.getDefaultMessage()));
	}
}
