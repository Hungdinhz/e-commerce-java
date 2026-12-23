package com.example.e_commerce_java.common.api;

import java.util.List;

public record KeysetPageResponse<T>(
		List<T> items,
		int size,
		String nextCursor,
		boolean hasNext
) {
}
