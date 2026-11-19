---
name: django-drf-api
description: Strict Django REST Framework (DRF) API design rules covering explicit serializer fields, standardized error responses, HTTP status codes, pagination, and filtering.
---

# Django DRF API Guidelines

## 1. Explicit Serializer Fields
- Always declare `fields = [...]` explicitly in every `ModelSerializer`.
- **Never** use `fields = '__all__'` or `exclude = [...]` to prevent accidental data exposure.
- Mark computed or server-managed fields as `read_only_fields`.

## 2. Standardized Error Responses & HTTP Status Codes
- Return a consistent, unified error structure across all endpoints (e.g., `{"error": {"code": "...", "message": "...", "details": ...}}`).
- Use accurate HTTP status codes (`200 OK`, `201 Created`, `204 No Content`, `400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `409 Conflict`, `422 Unprocessable Entity`).

## 3. Pagination & Filtering
- Enable **Pagination** on all list endpoints; never return unbounded querysets.
- Support explicit **Filtering**, **Searching**, and **Ordering** (e.g., via `django-filter` / `FilterSet`) on list views/viewsets.
