# ============================================================
# review_repository.py — Review 테이블 DuckDB 구현체
# IReviewRepository 인터페이스를 상속하여 실제 SQL을 수행한다.
# ============================================================

import pandas as pd
from util.db_util import get_conn
from repository.interfaces import IReviewRepository


class ReviewRepository(IReviewRepository):
    """Review 테이블에 대한 DuckDB 기반 CRUD 구현체."""

    def save(self, perfume_id: int, author: str, rating: int, comment: str) -> bool:
        """새 평가를 Review 테이블에 INSERT한다. [UC 3.1.4 마 / UC 3.1.5 마]
        author는 '본인' 또는 '타인' 중 하나이며, rating은 1~10 범위이다."""
        with get_conn() as conn:
            # 현재 최대 review_id + 1을 새 ID로 사용
            next_id = conn.execute(
                "SELECT COALESCE(MAX(review_id),0)+1 FROM Review"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO Review VALUES (?,?,?,?,?)",
                [next_id, perfume_id, author, rating, comment],
            )
        return True

    def find_by_perfume_id(self, perfume_id: int) -> pd.DataFrame:
        """특정 향수의 전체 평가 목록을 review_id 오름차순으로 반환한다. [UC 3.1.1 마]"""
        with get_conn() as conn:
            return conn.execute(
                "SELECT review_id, perfume_id, author, rating, comment "
                "FROM Review WHERE perfume_id=? ORDER BY review_id",
                [perfume_id],
            ).df()

    def update(self, review_id: int, rating: int, comment: str) -> bool:
        """review_id에 해당하는 평가의 평점과 한줄평을 수정한다. [UC 3.1.5 마]"""
        with get_conn() as conn:
            conn.execute(
                "UPDATE Review SET rating=?, comment=? WHERE review_id=?",
                [rating, comment, review_id],
            )
        return True

    def delete(self, review_id: int) -> bool:
        """review_id에 해당하는 평가를 Review 테이블에서 삭제한다."""
        with get_conn() as conn:
            conn.execute("DELETE FROM Review WHERE review_id=?", [review_id])
        return True

    def find_by_perfume_and_author(self, perfume_id: int, author: str) -> pd.DataFrame:
        """특정 향수의 특정 작성자(본인/타인) 평가를 조회한다. [UC 3.1.5 마]
        수정 시 기존 평가 존재 여부 확인(upsert 로직)에 사용된다."""
        with get_conn() as conn:
            return conn.execute(
                "SELECT review_id, perfume_id, author, rating, comment "
                "FROM Review WHERE perfume_id=? AND author=? LIMIT 1",
                [perfume_id, author],
            ).df()
