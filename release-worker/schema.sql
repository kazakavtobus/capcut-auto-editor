CREATE TABLE IF NOT EXISTS releases (
 message_id INTEGER PRIMARY KEY,
 title TEXT NOT NULL,
 release_date TEXT NOT NULL,
 thread_id INTEGER,
 source_update INTEGER NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','working','done','cancelled')),
 notified INTEGER NOT NULL DEFAULT 0,
 lease_until INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS releases_due ON releases(notified,release_date,status);

CREATE TABLE IF NOT EXISTS release_aliases (
 message_id INTEGER PRIMARY KEY,
 release_id INTEGER NOT NULL REFERENCES releases(message_id)
);
CREATE INDEX IF NOT EXISTS release_aliases_target ON release_aliases(release_id);

CREATE TABLE IF NOT EXISTS release_album_items (
 message_id INTEGER PRIMARY KEY,
 group_id TEXT NOT NULL,
 title TEXT NOT NULL,
 thread_id INTEGER,
 explicit_date TEXT,
 source_update INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS release_album_items_group ON release_album_items(group_id);

CREATE TABLE IF NOT EXISTS release_album_notices (
 group_id TEXT PRIMARY KEY,
 items_json TEXT NOT NULL,
 notice_id INTEGER
);
