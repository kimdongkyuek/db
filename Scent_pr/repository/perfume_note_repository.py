# ============================================================
# perfume_note_repository.py — Perfume_Note 테이블 DuckDB 구현체
# 향수(Perfume)와 노트(Note) 간의 다대다 관계를 관리한다.
# classification 컬럼으로 Top/Mid/Base 조향 위치를 구분한다.
# ============================================================

import pandas as pd
from util.db_util import get_conn
from repository.interfaces import IPerfumeNoteRepository


class PerfumeNoteRepository(IPerfumeNoteRepository):
    """Perfume_Note 매핑 테이블에 대한 DuckDB 기반 구현체."""

    def save(self, perfume_id: int, note_id: int, classification: str) -> bool:
        """향수-노트 매핑을 Perfume_Note 테이블에 INSERT한다. [UC 3.1.4 라 / UC 3.1.5 라]
        classification은 'Top', 'Mid', 'Base' 중 하나이다."""
        with get_conn() as conn:
            # 현재 최대 mapping_id + 1을 새 ID로 사용
            next_id = conn.execute(
                "SELECT COALESCE(MAX(mapping_id),0)+1 FROM Perfume_Note"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO Perfume_Note VALUES (?,?,?,?)",
                [next_id, perfume_id, note_id, classification],
            )
        return True

    def find_by_perfume_id(self, perfume_id: int) -> pd.DataFrame:
        """특정 향수의 전체 노트 구성을 조회한다. [UC 3.1.1 라]
        Perfume_Note와 Note 테이블을 JOIN하여 note_name까지 함께 반환한다."""
        with get_conn() as conn:
            return conn.execute(
                "SELECT pn.note_id, n.note_name, pn.classification "
                "FROM Perfume_Note pn JOIN Note n ON pn.note_id = n.note_id "
                "WHERE pn.perfume_id=? ORDER BY pn.classification",  # Top→Mid→Base 알파벳 순
                [perfume_id],
            ).df()

    def delete(self, mapping_id: int) -> bool:
        """mapping_id로 특정 노트 매핑 레코드를 삭제한다."""
        with get_conn() as conn:
            conn.execute("DELETE FROM Perfume_Note WHERE mapping_id=?", [mapping_id])
        return True

    def delete_by_perfume(self, perfume_id: int) -> bool:
        """특정 향수에 연결된 모든 노트 매핑을 삭제한다. [UC 3.1.5 라]
        향수 수정 시 노트 구성을 초기화하고 재삽입하는 데 사용된다."""
        with get_conn() as conn:
            conn.execute("DELETE FROM Perfume_Note WHERE perfume_id=?", [perfume_id])
        return True
