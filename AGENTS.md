# AI Agent Instructions for e-commerce-java

## Workspace overview
- This repository contains a Java backend in `backend/`.
- The backend is a Spring Boot application under `backend/src/main/java/com/example/e_commerce_java/`.
- Key backend packages:
  - `config` — application configuration, including security.
  - `controller` — HTTP controllers.
  - `dto` — request/response and transfer objects.
  - `entity` — JPA entities.
  - `exception` — exception handling.
  - `repository` — Spring Data JPA repositories.
  - `security` — authentication and authorization support.
  - `service` — business logic.
  - `util` — helper utilities.

## Build and test commands
- Use the Maven wrapper from `backend/`:
  - Windows: `backend\mvnw.cmd test` or `backend\mvnw.cmd spring-boot:run`
  - Unix/macOS: `backend/mvnw test` or `backend/mvnw spring-boot:run`
- The project uses Java 25 and Spring Boot 4.
- Tests use H2 in-memory database; runtime configuration targets PostgreSQL.

## Important configuration
- `backend/src/main/resources/application.yaml`:
  - server port: `8082`
  - datasource: PostgreSQL at `jdbc:postgresql://localhost:5432/e-commerce`
  - JPA `ddl-auto: update`
  - SQL logging enabled
- `backend/pom.xml` includes dependencies for Spring Data JPA, Spring Security, validation, web MVC, PostgreSQL, Lombok, and JWT.

## Development notes for AI
- Prefer code changes in the backend module unless the task explicitly spans the repository root.
- Respect Spring Boot configuration and bean wiring conventions.
- The current security config permits all requests and uses default form login.
- Avoid introducing major architectural changes without user confirmation.
- If adding new persistence entities or repositories, follow the existing package layout.

## Useful references
- Backend module README: `backend/README.md`
- Maven project file: `backend/pom.xml`
- Main application class: `backend/src/main/java/com/example/e_commerce_java/ECommerceJavaApplication.java`
- Security config: `backend/src/main/java/com/example/e_commerce_java/config/SecurityConfig.java`

## Suggested follow-up customizations
- Create a dedicated agent or skill for backend coding tasks, especially for Spring Boot APIs and persistence.
