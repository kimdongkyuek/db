# ============================================================
# review_service.py — 평가 관련 비즈니스 로직 서비스
# Review 테이블에 대한 조회 및 등록 기능을 제공한다.
# ============================================================

import pandas as pd
from repository.review_repository import ReviewRepository


class ReviewService:
    """향수 평가(Review) CRUD를 담당하는 서비스 클래스."""

    def __init__(self):
        # ReviewRepository 인스턴스 생성 (DuckDB 기본 구현체 사용)
        self._review_repo = ReviewRepository()

    def get_reviews(self, perfume_id: int) -> pd.DataFrame:
        """특정 향수의 전체 평가 목록을 DataFrame으로 반환한다."""
        return self._review_repo.find_by_perfume_id(perfume_id)

    def add_review(
        self,
        perfume_id: int,
        author:     str,   # '본인' 또는 '타인'
        rating:     int,   # 1 ~ 10
        comment:    str,   # 최대 50자
    ) -> bool:
        """새 평가를 Review 테이블에 등록하고 성공 여부를 반환한다."""
        return self._review_repo.save(perfume_id, author, rating, comment)
