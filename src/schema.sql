
CREATE TABLE IF NOT EXISTS plant_specimens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    scientific_name TEXT NOT NULL,
    family TEXT NOT NULL,
    object_type TEXT NOT NULL,
    collection_info TEXT NOT NULL,

    catalog_number TEXT NOT NULL,
    barcode TEXT NOT NULL UNIQUE
);

CREATE INDEX IF NOT EXISTS idx_scientific_name
ON plant_specimens(scientific_name);

CREATE INDEX IF NOT EXISTS idx_family
ON plant_specimens(family);
