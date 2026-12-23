package com.example.e_commerce_java.common.exception;

public class ResourceNotFoundException extends BusinessException {

	public ResourceNotFoundException(String resourceName, Object identifier) {
		super(ErrorCode.RESOURCE_NOT_FOUND, "Không tìm thấy " + resourceName + " với mã: " + identifier);
	}

	public ResourceNotFoundException(String message) {
		super(ErrorCode.RESOURCE_NOT_FOUND, message);
	}
}
