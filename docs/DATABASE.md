# Database

## Shared-core tables (41)

Versioning & modules: `system_versions`, `migration_history`,
`business_profiles`, `profile_versions`, `installed_modules`,
`license_information`, `backup_history`.

Organization & access: `businesses`, `branches`, `users`, `roles`,
`permissions`, `user_roles`, `role_permissions`.

Settings & i18n: `settings`, `currencies`, `exchange_rates`.

Audit & output: `audit_logs`, `attachments`, `print_templates`,
`report_definitions`.

Commerce: `parties`, `party_roles`, `party_addresses`, `party_contacts`,
`categories`, `units`, `items`, `item_variants`, `item_attributes`,
`warehouses`, `stock_transactions`, `document_types`, `document_statuses`,
`documents`, `document_lines`, `accounts`, `account_transactions`, `payments`,
`expense_categories`, `expenses`.

Profile-specific tables (created only when the relevant profile is installed):
`restaurant_tables`, `menu_recipes` (food); `academic_years`,
`academic_classes`, `enrollments`, `attendance_records`, `exams`,
`exam_results` (education).

## Universal Party system

A single `parties` row can hold several `party_roles` (CUSTOMER, SUPPLIER,
EMPLOYEE, STUDENT, TEACHER, PARENT, TECHNICIAN, DRIVER, ...). One person can be
both a customer and a supplier; a teacher can also be an employee. Role-specific
academic detail lives in dedicated tables, not in a giant parties table.

## Universal Document engine

`document_types` is data-driven and defines posting behaviour per type:

| Column | Meaning |
|--------|---------|
| `affects_stock` / `stock_direction` | Does it move stock, and which way (+1/−1) |
| `affects_accounting` / `account_direction` | Party ledger impact |
| `affects_cash` | Cash/bank impact |
| `requires_approval` | Draft must be approved before posting |
| `editable_after_approval` | Locking rule |
| `reverses_on_cancel` | Cancellation creates reversing movements |
| `number_sequence` | Human number prefix |

Supported types: SALE, PURCHASE, SALE_RETURN, PURCHASE_RETURN, QUOTATION,
SALES_ORDER, PURCHASE_ORDER, RECEIPT, PAYMENT, EXPENSE, INCOME, STOCK_TRANSFER,
STOCK_ADJUSTMENT, SERVICE_ORDER, REPAIR_ORDER, FOOD_ORDER.

## Inventory ledger

Stock on hand is derived from signed `stock_transactions` rows (never a mutable
balance column), keeping inventory auditable. Batch/expiry, serial/IMEI and
variant columns support the specialised retail profiles.

## Money

Stored via the `Money` type → always `Decimal` in Python. Fixed-point string on
SQLite (avoids `REAL` precision loss), native `NUMERIC` elsewhere. **No floating
point is used for money anywhere.**

## Keys, constraints, soft delete, timestamps

Integer surrogate PKs, foreign keys throughout (SQLite `PRAGMA foreign_keys=ON`),
unique constraints on natural keys, indexes on lookup columns,
`created_at`/`updated_at` timestamps and `is_deleted`/`deleted_at` soft-delete
columns on mutable business entities.
