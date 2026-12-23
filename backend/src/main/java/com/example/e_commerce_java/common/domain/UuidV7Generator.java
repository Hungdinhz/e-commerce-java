package com.example.e_commerce_java.common.domain;

import com.fasterxml.uuid.Generators;
import com.fasterxml.uuid.impl.TimeBasedEpochGenerator;

import java.util.UUID;

/**
 * Generates RFC 9562 time-ordered UUIDv7 identifiers.
 * Monotonically sortable by creation timestamp to avoid PostgreSQL B-Tree index fragmentation.
 */
public final class UuidV7Generator {

	private static final TimeBasedEpochGenerator GENERATOR = Generators.timeBasedEpochGenerator();

	private UuidV7Generator() {
	}

	public static UUID next() {
		return GENERATOR.generate();
	}
}
