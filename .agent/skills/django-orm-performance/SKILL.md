---
name: django-orm-performance
description: Strict Django ORM performance and data integrity rules, preventing N+1 queries, enforcing selective field loading, atomic transactions, and proper indexing.
---

# Django ORM & Performance Guidelines

## 1. Prevent N+1 Queries
- Always use `select_related(...)` for single-valued relationships (`ForeignKey`, `OneToOneField`).
- Always use `prefetch_related(...)` (and `Prefetch` objects when filtering/ordering) for multi-valued relationships (`ManyToManyField`, reverse `ForeignKey`).
- Never access related objects inside loops without eager loading them in the queryset first.

## 2. Selective Field Loading
- Use `only(...)` or `defer(...)` when working with model instances that only need a subset of columns (especially when large `TextField`/`JSONField` columns exist).
- Use `values(...)` or `values_list(...)` for read-only lists, aggregations, or exports where full model instances are unnecessary.

## 3. Transactions & Indexing
- Wrap all multi-step write operations that require data consistency in `transaction.atomic()`.
- Add `db_index=True` (or `Meta.indexes`) on fields frequently used in `filter()`, `exclude()`, `order_by()`, or `search`.
