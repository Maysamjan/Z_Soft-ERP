-- Zenith Business ERP core schema (reference DDL, SQLite dialect).
-- Authoritative migration: zenith/core/migrations/core_migrations.py

CREATE TABLE audit_logs (
	id INTEGER NOT NULL, 
	user_id INTEGER, 
	username VARCHAR(64), 
	action VARCHAR(32) NOT NULL, 
	entity VARCHAR(64), 
	entity_id VARCHAR(64), 
	old_values TEXT, 
	new_values TEXT, 
	machine VARCHAR(128), 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);

CREATE INDEX ix_audit_logs_user_id ON audit_logs (user_id);

CREATE INDEX ix_audit_logs_action ON audit_logs (action);

CREATE INDEX ix_audit_logs_entity ON audit_logs (entity);

CREATE TABLE attachments (
	id INTEGER NOT NULL, 
	entity VARCHAR(64) NOT NULL, 
	entity_id VARCHAR(64) NOT NULL, 
	file_name VARCHAR(255) NOT NULL, 
	file_path VARCHAR(512) NOT NULL, 
	mime_type VARCHAR(128), 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE print_templates (
	id INTEGER NOT NULL, 
	code VARCHAR(64) NOT NULL, 
	name VARCHAR(128) NOT NULL, 
	document_kind VARCHAR(64) NOT NULL, 
	paper_size VARCHAR(16) NOT NULL, 
	language VARCHAR(8) NOT NULL, 
	body TEXT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE TABLE report_definitions (
	id INTEGER NOT NULL, 
	code VARCHAR(64) NOT NULL, 
	name VARCHAR(128) NOT NULL, 
	category VARCHAR(64) NOT NULL, 
	required_permission VARCHAR(64), 
	definition TEXT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(64) NOT NULL, 
	full_name VARCHAR(255), 
	password_hash VARCHAR(255) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	is_superadmin BOOLEAN NOT NULL, 
	failed_attempts INTEGER NOT NULL, 
	locked_until DATETIME, 
	last_login_at DATETIME, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (username)
);

CREATE INDEX ix_users_is_deleted ON users (is_deleted);

CREATE TABLE roles (
	id INTEGER NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	description VARCHAR(255), 
	is_system BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE INDEX ix_roles_is_deleted ON roles (is_deleted);

CREATE TABLE permissions (
	id INTEGER NOT NULL, 
	code VARCHAR(64) NOT NULL, 
	description VARCHAR(255), 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE TABLE user_roles (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	role_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_user_role UNIQUE (user_id, role_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(role_id) REFERENCES roles (id)
);

CREATE TABLE role_permissions (
	id INTEGER NOT NULL, 
	role_id INTEGER NOT NULL, 
	permission_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_role_permission UNIQUE (role_id, permission_id), 
	FOREIGN KEY(role_id) REFERENCES roles (id), 
	FOREIGN KEY(permission_id) REFERENCES permissions (id)
);

CREATE TABLE categories (
	id INTEGER NOT NULL, 
	name VARCHAR(128) NOT NULL, 
	parent_id INTEGER, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(parent_id) REFERENCES categories (id)
);

CREATE INDEX ix_categories_is_deleted ON categories (is_deleted);

CREATE TABLE units (
	id INTEGER NOT NULL, 
	code VARCHAR(32) NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	base_unit_id INTEGER, 
	factor VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code), 
	FOREIGN KEY(base_unit_id) REFERENCES units (id)
);

CREATE TABLE items (
	id INTEGER NOT NULL, 
	sku VARCHAR(64), 
	barcode VARCHAR(64), 
	name VARCHAR(255) NOT NULL, 
	category_id INTEGER, 
	unit_id INTEGER, 
	cost_price VARCHAR(40) NOT NULL, 
	sale_price VARCHAR(40) NOT NULL, 
	wholesale_price VARCHAR(40) NOT NULL, 
	is_serialized BOOLEAN NOT NULL, 
	track_stock BOOLEAN NOT NULL, 
	is_service BOOLEAN NOT NULL, 
	reorder_level VARCHAR(40) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(category_id) REFERENCES categories (id), 
	FOREIGN KEY(unit_id) REFERENCES units (id)
);

CREATE INDEX ix_items_is_deleted ON items (is_deleted);

CREATE INDEX ix_items_sku ON items (sku);

CREATE INDEX ix_items_barcode ON items (barcode);

CREATE INDEX ix_items_name ON items (name);

CREATE TABLE item_variants (
	id INTEGER NOT NULL, 
	item_id INTEGER NOT NULL, 
	variant_code VARCHAR(64), 
	barcode VARCHAR(64), 
	name VARCHAR(255), 
	sale_price VARCHAR(40) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(item_id) REFERENCES items (id)
);

CREATE INDEX ix_item_variants_barcode ON item_variants (barcode);

CREATE TABLE item_attributes (
	id INTEGER NOT NULL, 
	item_id INTEGER NOT NULL, 
	"key" VARCHAR(64) NOT NULL, 
	value TEXT, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_item_attribute UNIQUE (item_id, "key"), 
	FOREIGN KEY(item_id) REFERENCES items (id)
);

CREATE TABLE document_types (
	id INTEGER NOT NULL, 
	code VARCHAR(32) NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	affects_stock BOOLEAN NOT NULL, 
	affects_accounting BOOLEAN NOT NULL, 
	affects_cash BOOLEAN NOT NULL, 
	stock_direction INTEGER NOT NULL, 
	account_direction INTEGER NOT NULL, 
	requires_approval BOOLEAN NOT NULL, 
	editable_after_approval BOOLEAN NOT NULL, 
	reverses_on_cancel BOOLEAN NOT NULL, 
	number_sequence VARCHAR(32), 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE TABLE document_statuses (
	id INTEGER NOT NULL, 
	code VARCHAR(32) NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE TABLE documents (
	id INTEGER NOT NULL, 
	business_id INTEGER, 
	branch_id INTEGER, 
	doc_type_code VARCHAR(32) NOT NULL, 
	number VARCHAR(32), 
	status VARCHAR(32) NOT NULL, 
	party_id INTEGER, 
	warehouse_id INTEGER, 
	doc_date DATE NOT NULL, 
	currency VARCHAR(3) NOT NULL, 
	subtotal VARCHAR(40) NOT NULL, 
	discount_total VARCHAR(40) NOT NULL, 
	tax_total VARCHAR(40) NOT NULL, 
	grand_total VARCHAR(40) NOT NULL, 
	paid_total VARCHAR(40) NOT NULL, 
	notes TEXT, 
	created_by INTEGER, 
	approved_by INTEGER, 
	approved_at DATETIME, 
	reversal_of_id INTEGER, 
	extra_data TEXT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(business_id) REFERENCES businesses (id), 
	FOREIGN KEY(branch_id) REFERENCES branches (id), 
	FOREIGN KEY(doc_type_code) REFERENCES document_types (code), 
	FOREIGN KEY(party_id) REFERENCES parties (id), 
	FOREIGN KEY(warehouse_id) REFERENCES warehouses (id), 
	FOREIGN KEY(created_by) REFERENCES users (id), 
	FOREIGN KEY(approved_by) REFERENCES users (id), 
	FOREIGN KEY(reversal_of_id) REFERENCES documents (id)
);

CREATE INDEX ix_documents_status ON documents (status);

CREATE INDEX ix_documents_party_id ON documents (party_id);

CREATE INDEX ix_documents_number ON documents (number);

CREATE INDEX ix_documents_is_deleted ON documents (is_deleted);

CREATE INDEX ix_documents_doc_type_code ON documents (doc_type_code);

CREATE TABLE document_lines (
	id INTEGER NOT NULL, 
	document_id INTEGER NOT NULL, 
	item_id INTEGER, 
	variant_id INTEGER, 
	description VARCHAR(255), 
	quantity VARCHAR(40) NOT NULL, 
	unit_price VARCHAR(40) NOT NULL, 
	discount VARCHAR(40) NOT NULL, 
	tax VARCHAR(40) NOT NULL, 
	line_total VARCHAR(40) NOT NULL, 
	unit_cost VARCHAR(40) NOT NULL, 
	batch_number VARCHAR(64), 
	expiry_date DATE, 
	serial_number VARCHAR(128), 
	extra_data TEXT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(document_id) REFERENCES documents (id), 
	FOREIGN KEY(item_id) REFERENCES items (id), 
	FOREIGN KEY(variant_id) REFERENCES item_variants (id)
);

CREATE INDEX ix_document_lines_document_id ON document_lines (document_id);

CREATE TABLE accounts (
	id INTEGER NOT NULL, 
	code VARCHAR(32) NOT NULL, 
	name VARCHAR(128) NOT NULL, 
	account_type VARCHAR(16) NOT NULL, 
	currency VARCHAR(3) NOT NULL, 
	opening_balance VARCHAR(40) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE INDEX ix_accounts_is_deleted ON accounts (is_deleted);

CREATE TABLE account_transactions (
	id INTEGER NOT NULL, 
	account_id INTEGER NOT NULL, 
	amount VARCHAR(40) NOT NULL, 
	document_id INTEGER, 
	payment_id INTEGER, 
	reason VARCHAR(32) NOT NULL, 
	txn_date DATE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(account_id) REFERENCES accounts (id), 
	FOREIGN KEY(document_id) REFERENCES documents (id), 
	FOREIGN KEY(payment_id) REFERENCES payments (id)
);

CREATE INDEX ix_account_transactions_account_id ON account_transactions (account_id);

CREATE INDEX ix_account_transactions_document_id ON account_transactions (document_id);

CREATE TABLE payments (
	id INTEGER NOT NULL, 
	number VARCHAR(32), 
	direction VARCHAR(16) NOT NULL, 
	party_id INTEGER, 
	account_id INTEGER NOT NULL, 
	document_id INTEGER, 
	amount VARCHAR(40) NOT NULL, 
	currency VARCHAR(3) NOT NULL, 
	method VARCHAR(32) NOT NULL, 
	pay_date DATE NOT NULL, 
	notes TEXT, 
	created_by INTEGER, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(party_id) REFERENCES parties (id), 
	FOREIGN KEY(account_id) REFERENCES accounts (id), 
	FOREIGN KEY(document_id) REFERENCES documents (id), 
	FOREIGN KEY(created_by) REFERENCES users (id)
);

CREATE INDEX ix_payments_number ON payments (number);

CREATE INDEX ix_payments_document_id ON payments (document_id);

CREATE INDEX ix_payments_is_deleted ON payments (is_deleted);

CREATE INDEX ix_payments_party_id ON payments (party_id);

CREATE TABLE expense_categories (
	id INTEGER NOT NULL, 
	name VARCHAR(128) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE expenses (
	id INTEGER NOT NULL, 
	number VARCHAR(32), 
	category_id INTEGER, 
	account_id INTEGER NOT NULL, 
	amount VARCHAR(40) NOT NULL, 
	currency VARCHAR(3) NOT NULL, 
	expense_date DATE NOT NULL, 
	description TEXT, 
	created_by INTEGER, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(category_id) REFERENCES expense_categories (id), 
	FOREIGN KEY(account_id) REFERENCES accounts (id), 
	FOREIGN KEY(created_by) REFERENCES users (id)
);

CREATE INDEX ix_expenses_is_deleted ON expenses (is_deleted);

CREATE INDEX ix_expenses_number ON expenses (number);

CREATE TABLE warehouses (
	id INTEGER NOT NULL, 
	branch_id INTEGER, 
	code VARCHAR(32) NOT NULL, 
	name VARCHAR(128) NOT NULL, 
	is_default BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(branch_id) REFERENCES branches (id), 
	UNIQUE (code)
);

CREATE TABLE stock_transactions (
	id INTEGER NOT NULL, 
	item_id INTEGER NOT NULL, 
	variant_id INTEGER, 
	warehouse_id INTEGER NOT NULL, 
	quantity VARCHAR(40) NOT NULL, 
	unit_cost VARCHAR(40) NOT NULL, 
	document_id INTEGER, 
	reason VARCHAR(32) NOT NULL, 
	batch_number VARCHAR(64), 
	expiry_date DATE, 
	serial_number VARCHAR(128), 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(item_id) REFERENCES items (id), 
	FOREIGN KEY(variant_id) REFERENCES item_variants (id), 
	FOREIGN KEY(warehouse_id) REFERENCES warehouses (id), 
	FOREIGN KEY(document_id) REFERENCES documents (id)
);

CREATE INDEX ix_stock_transactions_item_id ON stock_transactions (item_id);

CREATE INDEX ix_stock_transactions_warehouse_id ON stock_transactions (warehouse_id);

CREATE INDEX ix_stock_transactions_serial_number ON stock_transactions (serial_number);

CREATE INDEX ix_stock_transactions_document_id ON stock_transactions (document_id);

CREATE TABLE businesses (
	id INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	owner_name VARCHAR(255), 
	phone VARCHAR(64), 
	email VARCHAR(128), 
	address VARCHAR(512), 
	logo_path VARCHAR(512), 
	primary_currency VARCHAR(3) NOT NULL, 
	secondary_currency VARCHAR(3), 
	date_system VARCHAR(16) NOT NULL, 
	financial_year_start VARCHAR(16), 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_businesses_is_deleted ON businesses (is_deleted);

CREATE TABLE branches (
	id INTEGER NOT NULL, 
	business_id INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	code VARCHAR(32), 
	phone VARCHAR(64), 
	address VARCHAR(512), 
	is_main BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(business_id) REFERENCES businesses (id)
);

CREATE INDEX ix_branches_is_deleted ON branches (is_deleted);

CREATE TABLE parties (
	id INTEGER NOT NULL, 
	business_id INTEGER, 
	code VARCHAR(32), 
	name VARCHAR(255) NOT NULL, 
	display_name VARCHAR(255), 
	is_organization BOOLEAN NOT NULL, 
	phone VARCHAR(64), 
	email VARCHAR(128), 
	opening_balance VARCHAR(40) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(business_id) REFERENCES businesses (id)
);

CREATE INDEX ix_parties_is_deleted ON parties (is_deleted);

CREATE INDEX ix_parties_name ON parties (name);

CREATE INDEX ix_parties_code ON parties (code);

CREATE TABLE party_roles (
	id INTEGER NOT NULL, 
	party_id INTEGER NOT NULL, 
	role_code VARCHAR(32) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_party_role UNIQUE (party_id, role_code), 
	FOREIGN KEY(party_id) REFERENCES parties (id)
);

CREATE INDEX ix_party_roles_role_code ON party_roles (role_code);

CREATE TABLE party_addresses (
	id INTEGER NOT NULL, 
	party_id INTEGER NOT NULL, 
	label VARCHAR(64), 
	line1 VARCHAR(255), 
	city VARCHAR(128), 
	province VARCHAR(128), 
	is_default BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(party_id) REFERENCES parties (id)
);

CREATE TABLE party_contacts (
	id INTEGER NOT NULL, 
	party_id INTEGER NOT NULL, 
	kind VARCHAR(32) NOT NULL, 
	value VARCHAR(128) NOT NULL, 
	is_primary BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(party_id) REFERENCES parties (id)
);

CREATE TABLE settings (
	id INTEGER NOT NULL, 
	"key" VARCHAR(128) NOT NULL, 
	value TEXT, 
	category VARCHAR(64) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE ("key")
);

CREATE TABLE currencies (
	id INTEGER NOT NULL, 
	code VARCHAR(3) NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	symbol VARCHAR(8), 
	decimal_places INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE TABLE exchange_rates (
	id INTEGER NOT NULL, 
	from_currency VARCHAR(3) NOT NULL, 
	to_currency VARCHAR(3) NOT NULL, 
	rate VARCHAR(40) NOT NULL, 
	rate_date DATE NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_exchange_rate UNIQUE (from_currency, to_currency, rate_date)
);

CREATE TABLE system_versions (
	id INTEGER NOT NULL, 
	component VARCHAR(64) NOT NULL, 
	version VARCHAR(32) NOT NULL, 
	applied_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (component)
);

CREATE TABLE migration_history (
	id INTEGER NOT NULL, 
	group_name VARCHAR(64) NOT NULL, 
	version VARCHAR(32) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	checksum VARCHAR(64), 
	applied_at DATETIME NOT NULL, 
	success BOOLEAN NOT NULL, 
	message TEXT, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_migration_group_version UNIQUE (group_name, version)
);

CREATE INDEX ix_migration_history_group_name ON migration_history (group_name);

CREATE TABLE business_profiles (
	id INTEGER NOT NULL, 
	profile_code VARCHAR(64) NOT NULL, 
	display_name VARCHAR(128) NOT NULL, 
	category VARCHAR(32) NOT NULL, 
	version VARCHAR(32) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (profile_code)
);

CREATE TABLE profile_versions (
	id INTEGER NOT NULL, 
	profile_code VARCHAR(64) NOT NULL, 
	version VARCHAR(32) NOT NULL, 
	applied_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_profile_versions_profile_code ON profile_versions (profile_code);

CREATE TABLE installed_modules (
	id INTEGER NOT NULL, 
	module_code VARCHAR(64) NOT NULL, 
	enabled BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (module_code)
);

CREATE TABLE license_information (
	id INTEGER NOT NULL, 
	license_type VARCHAR(16) NOT NULL, 
	license_key VARCHAR(255), 
	machine_id VARCHAR(128), 
	status VARCHAR(32) NOT NULL, 
	expires_at DATETIME, 
	max_users INTEGER NOT NULL, 
	max_branches INTEGER NOT NULL, 
	allowed_profile VARCHAR(64), 
	allowed_modules TEXT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE backup_history (
	id INTEGER NOT NULL, 
	file_path VARCHAR(512) NOT NULL, 
	size_bytes INTEGER NOT NULL, 
	checksum VARCHAR(64), 
	reason VARCHAR(64) NOT NULL, 
	app_version VARCHAR(32), 
	profile_code VARCHAR(64), 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
