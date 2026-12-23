package com.example.e_commerce_java.common.web;

import com.example.e_commerce_java.common.api.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.time.Clock;
import java.time.Instant;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/system")
@Tag(name = "System", description = "Kiểm tra trạng thái vận hành nền tảng")
public class SystemHealthController {

	private final Clock clock;

	public SystemHealthController(Clock clock) {
		this.clock = clock;
	}

	@GetMapping("/ping")
	@Operation(summary = "Kiểm tra kết nối API", description = "Trả về trạng thái hoạt động cùng chuẩn ApiResponse và X-Trace-Id")
	public ApiResponse<Map<String, Object>> ping() {
		return ApiResponse.ok(Map.of(
				"service", "e-commerce-java",
				"status", "UP",
				"serverTimeUtc", Instant.now(clock)
		));
	}
}
