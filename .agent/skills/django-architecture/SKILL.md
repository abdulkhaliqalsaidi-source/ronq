---
name: django-architecture
description: Strict architectural guidelines for Django backend development, covering service/selector separation, Python type hints, naming conventions, and safe database migrations.
---

# Django Architecture Guidelines

## 1. Separation of Concerns (`services.py` & `selectors.py`)
- **Never** place business logic, complex validation, or multi-step mutations inside `views.py`, `serializers.py`, or `models.py`.
- **`services.py`**: All write operations, state mutations, external API calls, and business workflows.
- **`selectors.py`**: All read operations, complex querysets, aggregations, and data retrieval.
- Views/ViewSets must remain thin: parse/validate input, call a service or selector, and return an HTTP response.

## 2. Type Hints & Naming Conventions
- Use Python **Type Hints** on all service functions, selector functions, and helper methods (parameters and return types, e.g., `def create_order(*, user: User, items: list[OrderItemInput]) -> Order:`).
- Use clear, descriptive, domain-specific names for files, classes, and functions (`verb_noun` for services/selectors, e.g., `get_active_products`, `cancel_subscription`).

## 3. Safe Database Migrations
- **Never** edit, delete, or squash already-applied migration files.
- Always generate new migrations for schema changes (`makemigrations`) and review them before committing.
- Use `RunPython` with both forward and reverse functions for data migrations, and keep schema migrations separate from heavy data migrations when possible.
