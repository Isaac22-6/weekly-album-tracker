-- Tables are added as their stories are built (PRD §7).

CREATE TABLE IF NOT EXISTS user (
    id            INTEGER PRIMARY KEY,
    email         TEXT    NOT NULL UNIQUE,  -- trimmed and lowercased
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS list (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES user (id) ON DELETE CASCADE,
    name       TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, name)
);

-- Release data (backlog US2). Filled by `flask import-releases` (decision 0005) or `flask load-releases` (0004).

CREATE TABLE IF NOT EXISTS artist (
    id        INTEGER PRIMARY KEY,
    name      TEXT    NOT NULL UNIQUE,
    photo_url TEXT                      -- shown when a project has no cover yet
);

CREATE TABLE IF NOT EXISTS genre (
    id   INTEGER PRIMARY KEY,
    name TEXT    NOT NULL UNIQUE COLLATE NOCASE
);

CREATE TABLE IF NOT EXISTS project (
    id           INTEGER PRIMARY KEY,
    artist_id    INTEGER NOT NULL REFERENCES artist (id),
    title        TEXT    NOT NULL,
    type         TEXT    NOT NULL CHECK (type IN ('album', 'ep', 'mixtape')),
    release_date TEXT    NOT NULL,  -- YYYY-MM-DD
    cover_url    TEXT,
    link_url     TEXT,               -- where to listen (Deezer for now)
    source       TEXT    NOT NULL DEFAULT 'csv',  -- wikipedia, csv or demo
    UNIQUE (artist_id, title)
);

CREATE INDEX IF NOT EXISTS project_release_date ON project (release_date);

CREATE TABLE IF NOT EXISTS project_genre (
    project_id INTEGER NOT NULL REFERENCES project (id) ON DELETE CASCADE,
    genre_id   INTEGER NOT NULL REFERENCES genre (id),
    PRIMARY KEY (project_id, genre_id)
);
