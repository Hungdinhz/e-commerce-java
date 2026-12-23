package com.example.e_commerce_java.common.api;

import com.fasterxml.jackson.annotation.JsonInclude;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record FieldViolation(
		String field,
		String message,
		Object rejectedValue
) {
}
