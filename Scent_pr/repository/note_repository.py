# ============================================================
# note_repository.py — Note 테이블 DuckDB 구현체
# INoteRepository 인터페이스를 상속하여 실제 SQL을 수행한다.
# ============================================================

import pandas as pd
from util.db_util import get_conn
from repository.interfaces import INoteRepository


class NoteRepository(INoteRepository):
    """Note 테이블에 대한 DuckDB 기반 CRUD 구현체."""

    def save(self, note_name: str) -> int:
        """새 노트를 Note 테이블에 INSERT하고 생성된 note_id를 반환한다. [UC 3.1.4 라]"""
        with get_conn() as conn:
            # 현재 최대 note_id + 1을 새 ID로 사용
            next_id = conn.execute(
                "SELECT COALESCE(MAX(note_id),0)+1 FROM Note"
            ).fetchone()[0]
            conn.execute("INSERT INTO Note VALUES (?,?)", [next_id, note_name])
        return int(next_id)

    def find_all(self) -> pd.DataFrame:
        """Note 테이블의 전체 레코드를 note_id 오름차순으로 반환한다."""
        with get_conn() as conn:
            return conn.execute(
                "SELECT note_id, note_name FROM Note ORDER BY note_id"
            ).df()

    def find_by_name(self, note_name: str) -> pd.DataFrame:
        """note_name에 키워드가 포함된 노트를 LIKE 검색으로 반환한다."""
        with get_conn() as conn:
            return conn.execute(
                "SELECT note_id, note_name FROM Note WHERE note_name LIKE ?",
                [f"%{note_name}%"],
            ).df()

    def update(self, note_id: int, note_name: str) -> bool:
        """note_id에 해당하는 노트의 이름을 수정한다."""
        with get_conn() as conn:
            conn.execute(
                "UPDATE Note SET note_name=? WHERE note_id=?",
                [note_name, note_id],
            )
        return True

    def delete(self, note_id: int) -> bool:
        """note_id에 해당하는 노트를 Note 테이블에서 삭제한다."""
        with get_conn() as conn:
            conn.execute("DELETE FROM Note WHERE note_id=?", [note_id])
        return True
