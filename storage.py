import json
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("NETWORK_ASSISTANT_DB", ROOT / "data" / "network.sqlite3"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, ip TEXT NOT NULL UNIQUE,
    segment TEXT NOT NULL, owner TEXT NOT NULL, role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documents (
    file TEXT PRIMARY KEY, markdown TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS access_rules (
    source_ip TEXT NOT NULL REFERENCES assets(ip),
    destination_ip TEXT NOT NULL REFERENCES assets(ip),
    document TEXT NOT NULL REFERENCES documents(file),
    heading TEXT NOT NULL,
    PRIMARY KEY (source_ip, destination_ip)
);
"""

DEMO_RULES = [
    ("192.0.2.1", "198.51.100.20", "access.md", "Шлюз офиса и хранилище"),
    ("198.51.100.20", "192.0.2.1", "access.md", "Хранилище и шлюз офиса"),
    ("203.0.113.10", "198.51.100.20", "access.md", "Гостевой Wi-Fi и хранилище"),
    ("198.51.100.30", "192.0.2.53", "access.md", "Мониторинг и офисный DNS"),
]


@contextmanager
def connect():
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            yield db


def initialize():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript(SCHEMA)
        db.execute("BEGIN IMMEDIATE")
        if db.execute("PRAGMA user_version").fetchone()[0] >= 1:
            return
        assets = json.loads((ROOT / "assets.json").read_text(encoding="utf-8"))
        db.executemany(
            "INSERT INTO assets VALUES (:id, :name, :ip, :segment, :owner, :role)",
            assets,
        )
        db.executemany("INSERT INTO documents VALUES (?, ?)", [
            (path.name, path.read_text(encoding="utf-8"))
            for path in sorted((ROOT / "knowledge").glob("*.md"))
        ])
        db.executemany("INSERT INTO access_rules VALUES (?, ?, ?, ?)", DEMO_RULES)
        db.execute("PRAGMA user_version = 1")


def extract_sections(file, markdown):
    intro, *blocks = re.split(r"^## ", markdown, flags=re.MULTILINE)
    for index, block in enumerate(blocks, 1):
        title, _, content = block.partition("\n")
        yield {
            "id": f"{Path(file).stem}-{index}",
            "file": file,
            "document": intro.strip().removeprefix("# "),
            "title": title.strip(),
            "content": content.strip(),
        }
