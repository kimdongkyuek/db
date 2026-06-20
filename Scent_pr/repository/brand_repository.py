# ============================================================
# brand_repository.py — Brand 테이블 DuckDB 구현체
# IBrandRepository 인터페이스를 상속하여 실제 SQL을 수행한다.
# ============================================================

import pandas as pd
from util.db_util import get_conn
from repository.interfaces import IBrandRepository


class BrandRepository(IBrandRepository):
    """Brand 테이블에 대한 DuckDB 기반 CRUD 구현체."""

    def save(self, brand_name: str, country: str) -> int:
        """새 브랜드를 Brand 테이블에 INSERT하고 생성된 brand_id를 반환한다. [UC 3.1.4 다]"""
        with get_conn() as conn:
            # 현재 최대 brand_id + 1을 새 ID로 사용 (AUTO INCREMENT 대체)
            next_id = conn.execute(
                "SELECT COALESCE(MAX(brand_id),0)+1 FROM Brand"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO Brand VALUES (?,?,?)",
                [next_id, brand_name, country],
            )
        return int(next_id)

    def find_all(self) -> pd.DataFrame:
        """Brand 테이블의 전체 레코드를 brand_id 오름차순으로 반환한다."""
        with get_conn() as conn:
            return conn.execute(
                "SELECT brand_id, brand_name, country FROM Brand ORDER BY brand_id"
            ).df()

    def find_by_id(self, brand_id: int) -> pd.DataFrame:
        """특정 brand_id에 해당하는 브랜드 정보를 반환한다."""
        with get_conn() as conn:
            return conn.execute(
                "SELECT brand_id, brand_name, country FROM Brand WHERE brand_id=?",
                [brand_id],
            ).df()

    def update(self, brand_id: int, brand_name: str, country: str) -> bool:
        """brand_id에 해당하는 브랜드의 이름과 국가 정보를 수정한다."""
        with get_conn() as conn:
            conn.execute(
                "UPDATE Brand SET brand_name=?, country=? WHERE brand_id=?",
                [brand_name, country, brand_id],
            )
        return True

    def delete(self, brand_id: int) -> bool:
        """brand_id에 해당하는 브랜드를 Brand 테이블에서 삭제한다."""
        with get_conn() as conn:
            conn.execute("DELETE FROM Brand WHERE brand_id=?", [brand_id])
        return True
