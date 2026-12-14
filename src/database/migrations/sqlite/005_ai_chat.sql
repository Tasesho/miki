CREATE TABLE IF NOT EXISTS bot_status (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    current_month INTEGER NOT NULL,
    current_year INTEGER NOT NULL,
    requests_used INTEGER NOT NULL DEFAULT 0,
    monthly_limit INTEGER NOT NULL DEFAULT 14900,
    last_reset TEXT NOT NULL
);
