import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from app.config import AWS_REGIONS, Settings, get_settings
from app.schemas import ResearchDepth, ResearchResponse, SourceLibraryItem


def get_region_name(region_code: str) -> str:
    """Return human-readable AWS region label for a known region code."""
    for region in AWS_REGIONS:
        if region["code"] == region_code:
            return region["name"]
    return region_code


class ResearchRepository(Protocol):
    """Storage interface allowing clean future migration from SQLite to AWS RDS."""

    def save_entry(self, entry: ResearchResponse) -> ResearchResponse: ...
    def list_entries(self, search: str = "", saved_only: bool = False) -> list[ResearchResponse]: ...
    def get_entry(self, item_id: str) -> ResearchResponse | None: ...
    def set_saved(self, item_id: str, saved: bool) -> ResearchResponse | None: ...
    def delete_entry(self, item_id: str) -> bool: ...
    def clear_entries(self, saved_only: bool | None = None) -> int: ...
    def list_sources_library(self) -> list[SourceLibraryItem]: ...
    def get_preferences(self, settings: Settings) -> dict[str, object]: ...
    def update_preferences(self, updates: dict[str, object], settings: Settings) -> dict[str, object]: ...
    def health_check(self) -> bool: ...


class SQLiteResearchRepository:
    """Persistent SQLite storage for research history, saved items, and app preferences."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS research_entries (
                    id TEXT PRIMARY KEY,
                    question TEXT NOT NULL,
                    depth TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    aws_region TEXT NOT NULL,
                    is_saved INTEGER NOT NULL DEFAULT 0,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS app_preferences (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def health_check(self) -> bool:
        try:
            with self._connect() as conn:
                conn.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False

    def save_entry(self, entry: ResearchResponse) -> ResearchResponse:
        payload = entry.model_dump(mode="json")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO research_entries (
                    id, question, depth, mode, aws_region, is_saved, payload_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    is_saved = excluded.is_saved,
                    payload_json = excluded.payload_json
                """,
                (
                    entry.id,
                    entry.question,
                    entry.depth.value,
                    entry.mode,
                    entry.aws_region,
                    1 if entry.is_saved else 0,
                    json.dumps(payload),
                    entry.generated_at.isoformat(),
                ),
            )
            conn.commit()
        return entry

    def _deserialize_row(self, row: sqlite3.Row) -> ResearchResponse:
        data = json.loads(row["payload_json"])
        data["is_saved"] = bool(row["is_saved"])
        return ResearchResponse.model_validate(data)

    def list_entries(self, search: str = "", saved_only: bool = False) -> list[ResearchResponse]:
        clauses: list[str] = []
        params: list[object] = []
        if saved_only:
            clauses.append("is_saved = 1")
        if search.strip():
            clauses.append("(LOWER(question) LIKE ? OR LOWER(aws_region) LIKE ?)")
            pattern = f"%{search.strip().lower()}%"
            params.extend([pattern, pattern])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = f"SELECT payload_json, is_saved FROM research_entries {where_sql} ORDER BY created_at DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._deserialize_row(row) for row in rows]

    def get_entry(self, item_id: str) -> ResearchResponse | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json, is_saved FROM research_entries WHERE id = ?",
                (item_id,),
            ).fetchone()
        return self._deserialize_row(row) if row else None

    def set_saved(self, item_id: str, saved: bool) -> ResearchResponse | None:
        entry = self.get_entry(item_id)
        if not entry:
            return None
        entry.is_saved = saved
        return self.save_entry(entry)

    def delete_entry(self, item_id: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM research_entries WHERE id = ?", (item_id,))
            conn.commit()
            return cursor.rowcount > 0

    def clear_entries(self, saved_only: bool | None = None) -> int:
        with self._connect() as conn:
            if saved_only is True:
                cursor = conn.execute("DELETE FROM research_entries WHERE is_saved = 1")
            elif saved_only is False:
                cursor = conn.execute("DELETE FROM research_entries WHERE is_saved = 0")
            else:
                cursor = conn.execute("DELETE FROM research_entries")
            conn.commit()
            return cursor.rowcount

    def list_sources_library(self) -> list[SourceLibraryItem]:
        entries = self.list_entries()
        aggregated: dict[str, dict[str, object]] = {}

        for entry in entries:
            for src in entry.sources:
                key = f"{src.url}|{src.title}"
                if key not in aggregated:
                    aggregated[key] = {
                        "title": src.title,
                        "url": src.url,
                        "publisher": src.publisher,
                        "published_date": src.published_date,
                        "source_type": src.source_type,
                        "is_simulated": src.is_simulated,
                        "snippet": src.snippet,
                        "referenced_in_count": 1,
                        "last_seen_at": entry.generated_at,
                    }
                else:
                    aggregated[key]["referenced_in_count"] = (
                        int(aggregated[key]["referenced_in_count"]) + 1
                    )
                    if entry.generated_at > aggregated[key]["last_seen_at"]:  # type: ignore[operator]
                        aggregated[key]["last_seen_at"] = entry.generated_at

        items = [SourceLibraryItem(**record) for record in aggregated.values()]
        items.sort(key=lambda item: (not item.is_simulated, item.last_seen_at), reverse=True)
        return items

    def get_preferences(self, settings: Settings) -> dict[str, object]:
        defaults: dict[str, object] = {
            "selected_aws_region": settings.aws_region,
            "ai_provider": settings.ai_mode,
            "default_depth": ResearchDepth.standard.value,
            "enable_web_sources": settings.enable_web_sources,
            "enable_wikimedia_images": settings.enable_wikimedia_images,
            "theme": "midnight",
        }
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value_json FROM app_preferences").fetchall()
        for row in rows:
            defaults[row["key"]] = json.loads(row["value_json"])
        return defaults

    def update_preferences(
        self, updates: dict[str, object], settings: Settings
    ) -> dict[str, object]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            for key, value in updates.items():
                if value is None:
                    continue
                conn.execute(
                    """
                    INSERT INTO app_preferences (key, value_json, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                        value_json = excluded.value_json,
                        updated_at = excluded.updated_at
                    """,
                    (key, json.dumps(value), now),
                )
            conn.commit()
        return self.get_preferences(settings)


_repository_cache: dict[str, SQLiteResearchRepository] = {}


def get_repository(settings: Settings | None = None) -> SQLiteResearchRepository:
    """Return a repository instance keyed by resolved SQLite file path."""
    active = settings or get_settings()
    db_path = active.resolved_sqlite_path
    key = str(db_path)
    if key not in _repository_cache:
        _repository_cache[key] = SQLiteResearchRepository(db_path)
    return _repository_cache[key]
