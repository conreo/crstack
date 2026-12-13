CREATE TABLE subscriptions (
    user_id   INTEGER PRIMARY KEY REFERENCES users(id),
    plan      TEXT NOT NULL CHECK (plan IN ('free', 'pro')),
    renews_on TEXT
);

ALTER TABLE projects ADD COLUMN read_only INTEGER NOT NULL DEFAULT 0;
