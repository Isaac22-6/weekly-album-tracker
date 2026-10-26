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
    id                 INTEGER PRIMARY KEY,
    name               TEXT    NOT NULL UNIQUE,
    photo_url          TEXT,    -- shown when a project has no cover yet
    description        TEXT,    -- short summary from Wikipedia (backlog US6)
    description_url    TEXT,    -- the Wikipedia page it came from, for the credit
    deezer_id          INTEGER,
    profile_checked_at TEXT     -- when we last looked for a description and discography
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

-- Saved projects (backlog US4). A project appears at most once in a given list.

CREATE TABLE IF NOT EXISTS list_entry (
    list_id    INTEGER NOT NULL REFERENCES list (id) ON DELETE CASCADE,
    project_id INTEGER NOT NULL REFERENCES project (id) ON DELETE CASCADE,
    saved_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (list_id, project_id)
);

-- An artist's earlier releases (backlog US6). Kept apart from `project` so they never show up in a week.

CREATE TABLE IF NOT EXISTS artist_release (
    artist_id    INTEGER NOT NULL REFERENCES artist (id) ON DELETE CASCADE,
    title        TEXT    NOT NULL,
    type         TEXT    NOT NULL CHECK (type IN ('album', 'ep', 'mixtape')),
    release_date TEXT    NOT NULL,  -- YYYY-MM-DD
    cover_url    TEXT,
    PRIMARY KEY (artist_id, title)
);
