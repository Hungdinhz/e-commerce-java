# AI Agent Instructions for e-commerce-java

## Workspace overview
- This repository contains a Java backend in `backend/`, a Next.js 16 frontend in `frontend/`, and the system architecture & business blueprint in `docs/blueprint/`.
- The backend is a Spring Boot 4.0.6 (Java 25) **Modular Monolith** under `backend/src/main/java/com/example/e_commerce_java/` designed for gradual extraction to microservices.
- Target backend package layout (Package-by-Feature):
  - `common/` — shared API envelopes (`ApiResponse`, `PageResponse`), exceptions (`ErrorCode`, `GlobalExceptionHandler`), `BaseAuditEntity`, `UuidV7Generator`, `FileStorageService`, and Transactional Outbox primitives.
  - `config/` — application configuration (Security RS256 + JWKS, OpenAPI, Clock, JPA Auditing, Redis, Kafka).
  - `modules/<domain>/` — bounded-context modules (`identity`, `store`, `catalog`, `promotion`, `cart`, `ordering`, `payment`, `inventory`, `procurement`, `fulfillment`, `aftersales`, `support`, `einvoice`, `reporting`, `notification`), each structured internally as:
    - `api/` — HTTP controllers and Java `record` DTOs.
    - `application/` — transactional services, **public `*Facade`** cross-module APIs, scheduled jobs, and event listeners.
    - `domain/` — JPA entities, enums, domain events, and pure domain services.
    - `infrastructure/` — Spring Data JPA repositories and external gateway/storage adapters.
  - *(Note: Legacy empty layer folders `controller/`, `dto/`, `entity/`, `exception/`, `repository/`, `security/`, `service/`, `util/` exist from initial scaffolding and are superseded by `common/` + `modules/<domain>/` starting in Phase 0.)*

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
- Prefer code changes in the backend module unless the task explicitly spans the repository root or `frontend/`.
- Respect Spring Boot configuration and bean wiring conventions.
- The current security config permits all requests and uses default form login (planned migration to `spring-boot-starter-oauth2-resource-server` RS256 + JWKS in Phase 1).
- Avoid introducing major architectural changes without user confirmation.
- **Module boundary rules (Modular Monolith):**
  - Each module owns its dedicated PostgreSQL schema (`identity`, `store`, `catalog`, `promotion`, `cart`, `ordering`, `payment`, `inventory`, `procurement`, `fulfillment`, `aftersales`, `support`, `einvoice`, `reporting`, `notification`, plus `shared`).
  - Do NOT create JPA relationships (`@ManyToOne`/`@OneToMany`) or SQL `JOIN`/foreign keys across modules — store `UUID` references only.
  - Do NOT inject another module's `Repository` or expose `@Entity` across module boundaries — communicate via public `*Facade` DTO contracts or Domain Events (Outbox/Kafka).

## Useful references
- Master Blueprint (Markdown): `docs/README.md` and `docs/blueprint/00-overview-assumptions-actors-moscow.md` .. `08-roadmap-and-risks.md`
- Master Blueprint (Word): `docs/word/Supermarket-Ecommerce-Blueprint-v1.docx`
- Backend module README: `backend/README.md`
- Maven project file: `backend/pom.xml`
- Main application class: `backend/src/main/java/com/example/e_commerce_java/ECommerceJavaApplication.java`
- Security config: `backend/src/main/java/com/example/e_commerce_java/config/SecurityConfig.java`

## Suggested follow-up customizations
- Create a dedicated agent or skill for backend coding tasks, especially for Spring Boot APIs and persistence.
