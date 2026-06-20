# ============================================================
# perfume_brand_repository.py — Perfume_Brand 테이블 DuckDB 구현체
# 향수(Perfume)와 브랜드(Brand) 간의 다대다 관계를 관리한다.
# ============================================================

import pandas as pd
from util.db_util import get_conn
from repository.interfaces import IPerfumeBrandRepository


class PerfumeBrandRepository(IPerfumeBrandRepository):
    """Perfume_Brand 매핑 테이블에 대한 DuckDB 기반 구현체."""

    def save(self, perfume_id: int, brand_id: int) -> bool:
        """향수-브랜드 매핑을 Perfume_Brand 테이블에 INSERT한다. [UC 3.1.4 다 / UC 3.1.5 다]"""
        with get_conn() as conn:
            # 현재 최대 mapping_id + 1을 새 ID로 사용
            next_id = conn.execute(
                "SELECT COALESCE(MAX(mapping_id),0)+1 FROM Perfume_Brand"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO Perfume_Brand VALUES (?,?,?)",
                [next_id, perfume_id, brand_id],
            )
        return True

    def find_by_perfume_id(self, perfume_id: int) -> pd.DataFrame:
        """특정 향수의 브랜드 매핑 레코드를 반환한다."""
        with get_conn() as conn:
            return conn.execute(
                "SELECT mapping_id, perfume_id, brand_id "
                "FROM Perfume_Brand WHERE perfume_id=?",
                [perfume_id],
            ).df()

    def delete(self, mapping_id: int) -> bool:
        """mapping_id로 특정 매핑 레코드를 삭제한다."""
        with get_conn() as conn:
            conn.execute("DELETE FROM Perfume_Brand WHERE mapping_id=?", [mapping_id])
        return True

    def find_brand_id_by_perfume(self, perfume_id: int) -> int | None:
        """특정 향수에 연결된 brand_id를 반환한다. [UC 3.1.5 가]
        수정 다이얼로그에서 기존 브랜드 선택값 복원에 사용된다."""
        with get_conn() as conn:
            row = conn.execute(
                "SELECT brand_id FROM Perfume_Brand WHERE perfume_id=?",
                [perfume_id],
            ).fetchone()
        return int(row[0]) if row else None  # 매핑 없으면 None 반환

    def delete_by_perfume(self, perfume_id: int) -> bool:
        """특정 향수에 연결된 모든 브랜드 매핑을 삭제한다. [UC 3.1.5 다]
        향수 수정 시 기존 매핑을 초기화하고 재삽입하는 데 사용된다."""
        with get_conn() as conn:
            conn.execute("DELETE FROM Perfume_Brand WHERE perfume_id=?", [perfume_id])
        return True
