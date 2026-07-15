-- Restaurant/food profile tables (reference DDL).

CREATE TABLE restaurant_tables (
	id INTEGER NOT NULL, 
	code VARCHAR(16) NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	seats INTEGER NOT NULL, 
	status VARCHAR(16) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE TABLE menu_recipes (
	id INTEGER NOT NULL, 
	menu_item_id INTEGER NOT NULL, 
	ingredient_item_id INTEGER NOT NULL, 
	quantity VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(menu_item_id) REFERENCES items (id), 
	FOREIGN KEY(ingredient_item_id) REFERENCES items (id)
);

CREATE INDEX ix_menu_recipes_menu_item_id ON menu_recipes (menu_item_id);
