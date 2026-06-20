# ============================================================
# perfume_service.py — 향수 관련 비즈니스 로직 서비스
# Repository 계층과 Controller 계층 사이에서 데이터를 가공한다.
# DI(Dependency Injection) 패턴으로 Repository 구현체를 주입받으며,
# 미지정 시 DuckDB 기본 구현체를 사용한다. (전략 패턴 / DIP 원칙)
# ============================================================

import pandas as pd
from repository.interfaces import (
    IBrandRepository, INoteRepository, IPerfumeRepository,
    IReviewRepository, IPerfumeBrandRepository, IPerfumeNoteRepository,
)
from repository.perfume_repository import PerfumeRepository
from repository.brand_repository import BrandRepository
from repository.note_repository import NoteRepository
from repository.review_repository import ReviewRepository
from repository.perfume_brand_repository import PerfumeBrandRepository
from repository.perfume_note_repository import PerfumeNoteRepository


class PerfumeService:
    """향수 CRUD 및 검색 기능을 담당하는 서비스 클래스."""

    def __init__(
        self,
        perfume_repo: IPerfumeRepository      = None,
        brand_repo:   IBrandRepository        = None,
        note_repo:    INoteRepository         = None,
        review_repo:  IReviewRepository       = None,
        pb_repo:      IPerfumeBrandRepository = None,
        pn_repo:      IPerfumeNoteRepository  = None,
    ):
        # 외부에서 구현체가 주입되지 않으면 DuckDB 기본 구현체를 사용
        self._perfume_repo = perfume_repo or PerfumeRepository()
        self._brand_repo   = brand_repo   or BrandRepository()
        self._note_repo    = note_repo    or NoteRepository()
        self._review_repo  = review_repo  or ReviewRepository()
        self._pb_repo      = pb_repo      or PerfumeBrandRepository()
        self._pn_repo      = pn_repo      or PerfumeNoteRepository()

    # ── 노트 조립 헬퍼 ─────────────────────────────────────────────────
    def _attach_notes(self, df: pd.DataFrame) -> pd.DataFrame:
        """향수 DataFrame에 Top/Mid/Base 노트 리스트 컬럼을 추가한다. [UC 3.1.1 라]
        각 향수의 perfume_id로 Perfume_Note를 조회하여 분류별 노트명 리스트를 매핑한다."""
        result = df.copy()
        top_map: dict = {}
        mid_map: dict = {}
        base_map: dict = {}

        # 각 향수별 노트를 분류(Top/Mid/Base)로 나누어 딕셔너리에 저장
        for pid in result['perfume_id']:
            notes = self._pn_repo.find_by_perfume_id(int(pid))
            top_map[pid]  = list(notes[notes['classification'] == 'Top']['note_name'])
            mid_map[pid]  = list(notes[notes['classification'] == 'Mid']['note_name'])
            base_map[pid] = list(notes[notes['classification'] == 'Base']['note_name'])

        # DataFrame 컬럼으로 매핑 (값이 없으면 빈 리스트로 대체)
        result['top_notes']  = result['perfume_id'].map(top_map).apply(
            lambda x: x if isinstance(x, list) else [])
        result['mid_notes']  = result['perfume_id'].map(mid_map).apply(
            lambda x: x if isinstance(x, list) else [])
        result['base_notes'] = result['perfume_id'].map(base_map).apply(
            lambda x: x if isinstance(x, list) else [])
        return result

    # ── UC 3.1 — 전체 목록 조회 ────────────────────────────────────────

    def get_all_with_brand(self) -> pd.DataFrame:
        """전체 향수 목록을 브랜드명 및 노트 구성과 함께 반환한다. [UC 3.1.1 가]"""
        return self._attach_notes(self._perfume_repo.find_all())

    # ── UC 3.3 — 이름 검색 ─────────────────────────────────────────────

    def search_by_name(self, keyword: str) -> pd.DataFrame:
        """향수명에 키워드가 포함된 향수를 검색하여 노트 구성과 함께 반환한다. [UC 3.1.2 가]"""
        return self._attach_notes(self._perfume_repo.find_by_name(keyword.strip()))

    # ── UC 3.4 — 복합 조건 검색 ────────────────────────────────────────

    def search_complex(
        self,
        top_ids:          list[int],
        mid_ids:          list[int],
        base_ids:         list[int],
        brand_ids:        list[int],
        possession_types: list[str],
        perfume_types:    list[str],
        min_rating:       int | None,
        max_price:        int | None,
    ) -> pd.DataFrame:
        """복합 필터 조건으로 향수를 검색하여 노트 구성과 함께 반환한다. [UC 3.1.3 가~마]"""
        return self._attach_notes(self._perfume_repo.find_by_complex(
            top_ids, mid_ids, base_ids, brand_ids,
            possession_types, perfume_types, min_rating, max_price,
        ))

    # ── UC 3.2 — 등록 ──────────────────────────────────────────────────

    def register_perfume(
        self,
        name:            str,
        perfume_type:    str,
        price:           int,
        gender:          str,
        possession_type: str,
        imagery_path:    str | None,
        brand_id:        int,
        top_note_ids:    list[int],
        mid_note_ids:    list[int],
        base_note_ids:   list[int],
        self_rating:     int | None,
        self_comment:    str,
        other_rating:    int | None,
        other_comment:   str,
    ) -> None:
        """신규 향수를 등록한다. [UC 3.1.4 나~마]
        Perfume 저장 → Perfume_Brand 매핑 → Perfume_Note 매핑 → Review 등록 순서로 처리한다."""
        # 1. 향수 기본 정보 저장, 생성된 perfume_id 획득
        pid = self._perfume_repo.save(name, perfume_type, price, gender,
                                      possession_type, imagery_path)
        # 2. 브랜드 매핑 저장
        self._pb_repo.save(pid, brand_id)

        # 3. Top/Mid/Base 노트 매핑 저장
        for nid in top_note_ids:
            self._pn_repo.save(pid, nid, "Top")
        for nid in mid_note_ids:
            self._pn_repo.save(pid, nid, "Mid")
        for nid in base_note_ids:
            self._pn_repo.save(pid, nid, "Base")

        # 4. 본인/타인 평가 저장 (입력된 경우에만)
        if self_rating:
            self._review_repo.save(pid, "본인", self_rating, self_comment[:50])
        if other_rating:
            self._review_repo.save(pid, "타인", other_rating, other_comment[:50])

    # ── UC 3.5 — 수정 ──────────────────────────────────────────────────

    def update_perfume(
        self,
        perfume_id:      int,
        name:            str,
        perfume_type:    str,
        possession_type: str,
        imagery_path:    str | None,
        brand_id:        int,
        top_note_ids:    list[int],
        mid_note_ids:    list[int],
        base_note_ids:   list[int],
        self_rating:     int | None,
        self_comment:    str,
        other_rating:    int | None,
        other_comment:   str,
    ) -> None:
        """향수 정보를 수정한다. [UC 3.1.5 나~마]
        기본 정보는 UPDATE, 브랜드/노트는 DELETE 후 재INSERT, 평가는 upsert 처리한다."""
        # 1. 향수 기본 정보 수정
        self._perfume_repo.update_full(perfume_id, name, perfume_type,
                                       possession_type, imagery_path)

        # 2. 브랜드 매핑: 기존 삭제 후 재삽입
        self._pb_repo.delete_by_perfume(perfume_id)
        self._pb_repo.save(perfume_id, brand_id)

        # 3. 노트 매핑: 기존 삭제 후 재삽입
        self._pn_repo.delete_by_perfume(perfume_id)
        for nid in top_note_ids:
            self._pn_repo.save(perfume_id, nid, "Top")
        for nid in mid_note_ids:
            self._pn_repo.save(perfume_id, nid, "Mid")
        for nid in base_note_ids:
            self._pn_repo.save(perfume_id, nid, "Base")

        # 4. 본인 평가: 기존 레코드가 있으면 UPDATE, 없으면 INSERT
        if self_rating:
            df = self._review_repo.find_by_perfume_and_author(perfume_id, "본인")
            if not df.empty:
                self._review_repo.update(int(df.iloc[0]['review_id']),
                                         self_rating, self_comment[:50])
            else:
                self._review_repo.save(perfume_id, "본인", self_rating, self_comment[:50])

        # 5. 타인 평가: 기존 레코드가 있으면 UPDATE, 없으면 INSERT
        if other_rating:
            df = self._review_repo.find_by_perfume_and_author(perfume_id, "타인")
            if not df.empty:
                self._review_repo.update(int(df.iloc[0]['review_id']),
                                         other_rating, other_comment[:50])
            else:
                self._review_repo.save(perfume_id, "타인", other_rating, other_comment[:50])

    def delete_perfume(self, perfume_id: int) -> None:
        """향수 및 연관 데이터(노트, 브랜드, 리뷰)를 모두 삭제한다. [UC 3.1.6 가]"""
        self._perfume_repo.delete(perfume_id)

    # ── 브랜드 / 노트 ───────────────────────────────────────────────────

    def get_all_brands(self) -> pd.DataFrame:
        """전체 브랜드 목록을 반환한다."""
        return self._brand_repo.find_all()

    def add_brand(self, brand_name: str, country: str) -> tuple[int, str]:
        """새 브랜드를 추가하고 (brand_id, brand_name) 튜플을 반환한다. [UC 3.1.4 다]"""
        bid = self._brand_repo.save(brand_name, country)
        return (bid, brand_name)

    def get_all_notes(self) -> pd.DataFrame:
        """전체 노트 목록을 반환한다."""
        return self._note_repo.find_all()

    def add_note(self, note_name: str) -> tuple[int, str]:
        """새 노트를 추가하고 (note_id, note_name) 튜플을 반환한다. [UC 3.1.4 라]"""
        nid = self._note_repo.save(note_name)
        return (nid, note_name)

    def get_brand_id_for_perfume(self, perfume_id: int) -> int | None:
        """특정 향수에 연결된 brand_id를 반환한다. 없으면 None."""
        return self._pb_repo.find_brand_id_by_perfume(perfume_id)

    def get_reviews(self, perfume_id: int) -> pd.DataFrame:
        """특정 향수의 전체 평가 목록을 반환한다. [UC 3.1.1 마]"""
        return self._review_repo.find_by_perfume_id(perfume_id)
