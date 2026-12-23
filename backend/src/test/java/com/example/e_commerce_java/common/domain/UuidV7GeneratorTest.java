package com.example.e_commerce_java.common.domain;

import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

class UuidV7GeneratorTest {

	@Test
	void generatesUniqueVersion7Uuids() {
		int count = 1_000;
		Set<UUID> generated = new HashSet<>(count);
		for (int i = 0; i < count; i++) {
			UUID id = UuidV7Generator.next();
			assertThat(id.version()).isEqualTo(7);
			assertThat(id.variant()).isEqualTo(2);
			generated.add(id);
		}
		assertThat(generated).hasSize(count);
	}

	@Test
	void generatesTimeOrderedUuidsAcrossMilliseconds() throws InterruptedException {
		UUID earlier = UuidV7Generator.next();
		Thread.sleep(5);
		UUID later = UuidV7Generator.next();

		assertThat(later.toString()).isGreaterThan(earlier.toString());
	}
}
