package com.example.e_commerce_java.common.web;

import com.example.e_commerce_java.common.exception.BusinessException;
import com.example.e_commerce_java.common.exception.ErrorCode;
import com.example.e_commerce_java.common.exception.GlobalExceptionHandler;
import com.example.e_commerce_java.config.ClockConfig;
import com.example.e_commerce_java.config.SecurityConfig;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(controllers = {SystemHealthController.class, GlobalExceptionHandlerTest.ProbeController.class})
@Import({
		SecurityConfig.class,
		ClockConfig.class,
		TraceIdFilter.class,
		GlobalExceptionHandler.class,
		GlobalExceptionHandlerTest.ProbeController.class
})
class GlobalExceptionHandlerTest {

	@Autowired
	private MockMvc mockMvc;

	@Test
	void pingReturnsApiResponseAndPropagatesTraceId() throws Exception {
		mockMvc.perform(get("/api/v1/system/ping").header("X-Trace-Id", "trace-phase0-001"))
				.andExpect(status().isOk())
				.andExpect(header().string("X-Trace-Id", "trace-phase0-001"))
				.andExpect(jsonPath("$.success").value(true))
				.andExpect(jsonPath("$.code").value("OK"))
				.andExpect(jsonPath("$.traceId").value("trace-phase0-001"))
				.andExpect(jsonPath("$.data.status").value("UP"));
	}

	@Test
	void businessExceptionMapsToErrorCodeAndHttpStatus() throws Exception {
		mockMvc.perform(get("/api/v1/test-probe/stock-error"))
				.andExpect(status().isConflict())
				.andExpect(header().exists("X-Trace-Id"))
				.andExpect(jsonPath("$.success").value(false))
				.andExpect(jsonPath("$.code").value("INV_INSUFFICIENT_STOCK"))
				.andExpect(jsonPath("$.message").value("Chỉ còn 2 lon"));
	}

	@Test
	void validationErrorReturnsFieldViolations() throws Exception {
		mockMvc.perform(post("/api/v1/test-probe/validate")
						.contentType(MediaType.APPLICATION_JSON)
						.content("{\"name\":\"\"}"))
				.andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.success").value(false))
				.andExpect(jsonPath("$.code").value("VALIDATION_ERROR"))
				.andExpect(jsonPath("$.errors[0].field").value("name"));
	}

	@Test
	void unknownPathReturns404ApiResponse() throws Exception {
		mockMvc.perform(get("/api/v1/does-not-exist"))
				.andExpect(status().isNotFound())
				.andExpect(jsonPath("$.success").value(false))
				.andExpect(jsonPath("$.code").value("RESOURCE_NOT_FOUND"));
	}

	@RestController
	@RequestMapping("/api/v1/test-probe")
	static class ProbeController {
		@GetMapping("/stock-error")
		void stockError() {
			throw new BusinessException(ErrorCode.INV_INSUFFICIENT_STOCK, "Chỉ còn 2 lon");
		}

		@PostMapping("/validate")
		void validate(@Valid @RequestBody ProbePayload payload) {
		}
	}

	record ProbePayload(@NotBlank(message = "Tên không được để trống") String name) {
	}
}
