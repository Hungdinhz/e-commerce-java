package com.example.e_commerce_java.config;

import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.SecurityRequirement;
import io.swagger.v3.oas.models.security.SecurityScheme;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class OpenApiConfig {

	public static final String BEARER_AUTH = "bearerAuth";

	@Bean
	OpenAPI supermarketOpenApi() {
		return new OpenAPI()
				.info(new Info()
						.title("Supermarket E-Commerce Omnichannel API")
						.version("v1")
						.description("Modular Monolith API (Spring Boot 4.0.6, Java 25, PostgreSQL 16 schemas)"))
				.addSecurityItem(new SecurityRequirement().addList(BEARER_AUTH))
				.components(new Components()
						.addSecuritySchemes(BEARER_AUTH, new SecurityScheme()
								.name(BEARER_AUTH)
								.type(SecurityScheme.Type.HTTP)
								.scheme("bearer")
								.bearerFormat("JWT")
								.description("Access Token JWT ký RS256 (sẽ kích hoạt ở Phase 1)")));
	}
}
