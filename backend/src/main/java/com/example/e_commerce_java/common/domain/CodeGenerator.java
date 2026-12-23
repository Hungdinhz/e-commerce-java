package com.example.e_commerce_java.common.domain;

import com.example.e_commerce_java.config.ClockConfig;
import org.springframework.stereotype.Component;

import java.security.SecureRandom;
import java.time.Clock;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.Objects;

/**
 * Generates human-readable unique business document codes such as
 * ORD-20261220-7K4M9P, PO-20261220-3N8Q2X, GRN-..., RTV-..., PL-..., RET-..., TCK-..., REM-...
 */
@Component
public class CodeGenerator {

	private static final DateTimeFormatter DATE_FMT = DateTimeFormatter.BASIC_ISO_DATE;
	// Crockford-inspired uppercase alphabet excluding ambiguous characters (0, O, 1, I, L)
	private static final char[] ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ".toCharArray();
	private static final int DEFAULT_SUFFIX_LENGTH = 6;

	private final Clock clock;
	private final SecureRandom random = new SecureRandom();

	public CodeGenerator(Clock clock) {
		this.clock = Objects.requireNonNull(clock, "clock must not be null");
	}

	public String nextCode(String prefix) {
		return nextCode(prefix, DEFAULT_SUFFIX_LENGTH);
	}

	public String nextCode(String prefix, int suffixLength) {
		if (prefix == null || prefix.isBlank()) {
			throw new IllegalArgumentException("prefix must not be blank");
		}
		if (suffixLength < 4 || suffixLength > 16) {
			throw new IllegalArgumentException("suffixLength must be between 4 and 16");
		}
		String datePart = LocalDate.now(clock.withZone(ClockConfig.BUSINESS_ZONE)).format(DATE_FMT);
		StringBuilder sb = new StringBuilder(prefix.length() + 1 + datePart.length() + 1 + suffixLength);
		sb.append(prefix.trim().toUpperCase()).append('-').append(datePart).append('-');
		for (int i = 0; i < suffixLength; i++) {
			sb.append(ALPHABET[random.nextInt(ALPHABET.length)]);
		}
		return sb.toString();
	}
}
