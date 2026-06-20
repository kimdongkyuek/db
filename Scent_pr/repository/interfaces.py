# ============================================================
# interfaces.py — Repository 추상 인터페이스 정의
# ABC(Abstract Base Class)를 사용하여 각 테이블별 Repository의
# 계약(Contract)을 정의한다. (ISP / DIP 원칙 적용)
# 구현체는 이 인터페이스를 상속받아 메서드를 오버라이드한다.
# ============================================================

from abc import ABC, abstractmethod
import pandas as pd


# ── 브랜드 Repository 인터페이스 ─────────────────────────────
class IBrandRepository(ABC):
    """Brand 테이블에 대한 CRUD 인터페이스."""

    @abstractmethod
    def save(self, brand_name: str, country: str) -> int: pass        # 새 brand_id 반환

    @abstractmethod
    def find_all(self) -> pd.DataFrame: pass                          # 전체 브랜드 조회

    @abstractmethod
    def find_by_id(self, brand_id: int) -> pd.DataFrame: pass         # ID로 단건 조회

    @abstractmethod
    def update(self, brand_id: int, brand_name: str, country: str) -> bool: pass  # 수정

    @abstractmethod
    def delete(self, brand_id: int) -> bool: pass                     # 삭제


# ── 노트 Repository 인터페이스 ───────────────────────────────
class INoteRepository(ABC):
    """Note 테이블에 대한 CRUD 인터페이스."""

    @abstractmethod
    def save(self, note_name: str) -> int: pass                       # 새 note_id 반환

    @abstractmethod
    def find_all(self) -> pd.DataFrame: pass                          # 전체 노트 조회

    @abstractmethod
    def find_by_name(self, note_name: str) -> pd.DataFrame: pass      # 이름으로 검색

    @abstractmethod
    def update(self, note_id: int, note_name: str) -> bool: pass      # 수정

    @abstractmethod
    def delete(self, note_id: int) -> bool: pass                      # 삭제


# ── 향수 Repository 인터페이스 ───────────────────────────────
class IPerfumeRepository(ABC):
    """Perfume 테이블에 대한 CRUD + 복합 검색 인터페이스."""

    @abstractmethod
    def save(self, name: str, perfume_type: str, price: int, gender: str,
             possession_type: str, imagery_path: str | None) -> int: pass  # 새 perfume_id 반환

    @abstractmethod
    def find_all(self) -> pd.DataFrame: pass                          # 전체 향수 조회 (Brand JOIN)

    @abstractmethod
    def find_by_id(self, perfume_id: int) -> pd.DataFrame: pass       # ID로 단건 조회

    @abstractmethod
    def find_by_name(self, keyword: str) -> pd.DataFrame: pass        # 이름 LIKE 검색

    @abstractmethod
    def update_possession_type(self, perfume_id: int, possession_type: str) -> bool: pass  # 소지 상태 수정

    @abstractmethod
    def delete(self, perfume_id: int) -> bool: pass                   # 연관 데이터 포함 삭제


# ── 리뷰 Repository 인터페이스 ───────────────────────────────
class IReviewRepository(ABC):
    """Review 테이블에 대한 CRUD 인터페이스."""

    @abstractmethod
    def save(self, perfume_id: int, author: str, rating: int, comment: str) -> bool: pass  # 평가 등록

    @abstractmethod
    def find_by_perfume_id(self, perfume_id: int) -> pd.DataFrame: pass  # 향수별 평가 조회

    @abstractmethod
    def update(self, review_id: int, rating: int, comment: str) -> bool: pass  # 평가 수정

    @abstractmethod
    def delete(self, review_id: int) -> bool: pass                    # 평가 삭제


# ── 향수-노트 매핑 Repository 인터페이스 ─────────────────────
class IPerfumeNoteRepository(ABC):
    """Perfume_Note 다대다 관계 테이블 인터페이스."""

    @abstractmethod
    def save(self, perfume_id: int, note_id: int, classification: str) -> bool: pass  # 노트 매핑 추가

    @abstractmethod
    def find_by_perfume_id(self, perfume_id: int) -> pd.DataFrame: pass  # 향수별 노트 조회

    @abstractmethod
    def delete(self, mapping_id: int) -> bool: pass                   # 단건 삭제


# ── 향수-브랜드 매핑 Repository 인터페이스 ───────────────────
class IPerfumeBrandRepository(ABC):
    """Perfume_Brand 다대다 관계 테이블 인터페이스."""

    @abstractmethod
    def save(self, perfume_id: int, brand_id: int) -> bool: pass      # 브랜드 매핑 추가

    @abstractmethod
    def find_by_perfume_id(self, perfume_id: int) -> pd.DataFrame: pass  # 향수별 브랜드 조회

    @abstractmethod
    def delete(self, mapping_id: int) -> bool: pass                   # 단건 삭제
