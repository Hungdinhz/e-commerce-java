/**
 * Bounded-context domain modules for the Supermarket E-Commerce Modular Monolith.
 *
 * <p>Module boundary rules (enforced by ArchUnit in Phase 3):
 * <ul>
 *   <li>Each module owns a dedicated PostgreSQL schema and internal structure:
 *       {@code api/}, {@code application/}, {@code domain/}, {@code infrastructure/}.</li>
 *   <li>No cross-module JPA relationships ({@code @ManyToOne}/{@code @OneToMany}) or SQL JOINs;
 *       store UUID references only.</li>
 *   <li>No cross-module {@code Repository} injection or {@code @Entity} leakage;
 *       communicate exclusively via public {@code *Facade} DTO contracts or Domain Events.</li>
 * </ul>
 */
package com.example.e_commerce_java.modules;
