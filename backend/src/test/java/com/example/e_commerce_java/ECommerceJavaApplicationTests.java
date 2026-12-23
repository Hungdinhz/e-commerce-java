package com.example.e_commerce_java;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class ECommerceJavaApplicationTests {

	@Autowired
	private JdbcTemplate jdbcTemplate;

	@Test
	void contextLoadsAndFlywayInitializesAllSixteenSchemas() {
		List<String> schemas = jdbcTemplate.queryForList(
				"SELECT LOWER(SCHEMA_NAME) FROM INFORMATION_SCHEMA.SCHEMATA",
				String.class
		);

		assertThat(schemas).contains(
				"shared",
				"identity",
				"store",
				"catalog",
				"promotion",
				"cart",
				"ordering",
				"payment",
				"inventory",
				"procurement",
				"fulfillment",
				"aftersales",
				"support",
				"einvoice",
				"reporting",
				"notification"
		);
	}
}
