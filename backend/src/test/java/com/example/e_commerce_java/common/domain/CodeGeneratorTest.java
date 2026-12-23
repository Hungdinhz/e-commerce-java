package com.example.e_commerce_java.common.domain;

import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class CodeGeneratorTest {

	@Test
	void formatsPrefixAndVietnamBusinessDate() {
		// 2026-12-20T18:30:00Z == 2026-12-21T01:30:00+07:00 in Asia/Ho_Chi_Minh
		Clock fixedUtc = Clock.fixed(Instant.parse("2026-12-20T18:30:00Z"), ZoneOffset.UTC);
		CodeGenerator generator = new CodeGenerator(fixedUtc);

		String code = generator.nextCode("ord");

		assertThat(code).matches("^ORD-20261221-[23456789ABCDEFGHJKMNPQRSTUVWXYZ]{6}$");
	}

	@Test
	void rejectsInvalidArguments() {
		CodeGenerator generator = new CodeGenerator(Clock.systemUTC());

		assertThatThrownBy(() -> generator.nextCode("  "))
				.isInstanceOf(IllegalArgumentException.class);
		assertThatThrownBy(() -> generator.nextCode("PO", 3))
				.isInstanceOf(IllegalArgumentException.class);
	}
}
