---
name: django-security
description: Strict Django & DRF security rules enforcing explicit authentication/permissions, object-level authorization (IDOR prevention), and SQL injection protection.
---

# Django Security Guidelines

## 1. Explicit Authentication & Permissions
- Explicitly define `authentication_classes` and `permission_classes` on every `APIView`, `GenericAPIView`, or `ViewSet`.
- Never rely solely on implicit global defaults for sensitive endpoints; make access intent explicit (e.g., `IsAuthenticated`, `AllowAny` only when intentionally public).

## 2. Object-Level Permissions (Prevent IDOR)
- Always verify object ownership or tenant/role authorization before reading, updating, or deleting a resource.
- Scope querysets to `request.user` where applicable and enforce `check_object_permissions(request, obj)` to prevent Insecure Direct Object Reference (IDOR) vulnerabilities.

## 3. SQL Injection Prevention
- **Never** pass raw user input directly into `raw()`, `extra()`, or `cursor.execute()` using string formatting/f-strings.
- Use the Django ORM parameterized queries; if raw SQL is strictly unavoidable, use parameterized placeholders (`%s` with params list/tuple).
