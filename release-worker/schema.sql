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
