CREATE TABLE IF NOT EXISTS videos (
    id TEXT PRIMARY KEY,
    original_file_name TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    date TEXT,
    guess_date INTEGER NOT NULL DEFAULT 0,
    platform TEXT NOT NULL DEFAULT 'Not set',
    speakers TEXT NOT NULL DEFAULT '[]',
    fingerprint TEXT NOT NULL DEFAULT '',
    added_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS cues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id TEXT NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    idx INTEGER NOT NULL,
    start_ms INTEGER NOT NULL,
    end_ms INTEGER NOT NULL,
    speaker TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS cues_video_idx ON cues(video_id, idx);

CREATE VIRTUAL TABLE IF NOT EXISTS cues_fts USING fts5(
    text,
    content='cues',
    content_rowid='id',
    tokenize='porter unicode61 remove_diacritics 2'
);

CREATE TRIGGER IF NOT EXISTS cues_ai AFTER INSERT ON cues BEGIN
    INSERT INTO cues_fts(rowid, text) VALUES (new.id, new.text);
END;

CREATE TRIGGER IF NOT EXISTS cues_ad AFTER DELETE ON cues BEGIN
    INSERT INTO cues_fts(cues_fts, rowid, text) VALUES ('delete', old.id, old.text);
END;

CREATE TRIGGER IF NOT EXISTS cues_au AFTER UPDATE ON cues BEGIN
    INSERT INTO cues_fts(cues_fts, rowid, text) VALUES ('delete', old.id, old.text);
    INSERT INTO cues_fts(rowid, text) VALUES (new.id, new.text);
END;

CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    brief TEXT NOT NULL DEFAULT '',
    brief_updated_at REAL
);

CREATE TABLE IF NOT EXISTS cue_topics (
    cue_id INTEGER NOT NULL REFERENCES cues(id) ON DELETE CASCADE,
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    PRIMARY KEY (cue_id, topic_id)
);

CREATE TABLE IF NOT EXISTS qa (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id TEXT NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    question_cue_ids TEXT NOT NULL DEFAULT '[]',
    answer_cue_ids TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    subject TEXT NOT NULL DEFAULT '',
    cat TEXT NOT NULL DEFAULT 'other',
    text TEXT NOT NULL,
    who TEXT NOT NULL DEFAULT '',
    attribute TEXT NOT NULL DEFAULT '',
    value TEXT NOT NULL DEFAULT '',
    source_video_id TEXT REFERENCES videos(id) ON DELETE SET NULL,
    source_cue_ids TEXT NOT NULL DEFAULT '[]',
    source_quote TEXT NOT NULL DEFAULT '',
    date TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    clash TEXT NOT NULL DEFAULT '[]',
    replaced_by TEXT NOT NULL DEFAULT '',
    why TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS voice_versions (
    id TEXT PRIMARY KEY,
    created_at REAL NOT NULL,
    source_video_id TEXT REFERENCES videos(id) ON DELETE SET NULL,
    profile_text TEXT NOT NULL,
    change_note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS names (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    heard TEXT NOT NULL,
    correct_name TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS history (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    query TEXT NOT NULL,
    answer TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS upload_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name TEXT NOT NULL,
    result TEXT NOT NULL,
    created_at REAL NOT NULL
);
