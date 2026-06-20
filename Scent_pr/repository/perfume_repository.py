# ============================================================
# perfume_repository.py — Perfume 테이블 DuckDB 구현체
# IPerfumeRepository 인터페이스를 상속하여 실제 SQL을 수행한다.
# 기본 CRUD 외에 복합 조건 검색(find_by_complex)과
# 전체 정보 수정(update_full)을 추가로 구현한다.
# ============================================================

import pandas as pd
from util.db_util import get_conn
from repository.interfaces import IPerfumeRepository


class PerfumeRepository(IPerfumeRepository):
    """Perfume 테이블에 대한 DuckDB 기반 CRUD 구현체."""

    # ── Interface methods ──────────────────────────────────────────────

    def save(self, name: str, perfume_type: str, price: int, gender: str,
             possession_type: str, imagery_path: str | None) -> int:
        """새 향수를 Perfume 테이블에 INSERT하고 생성된 perfume_id를 반환한다. [UC 3.1.4 나]"""
        with get_conn() as conn:
            # 현재 최대 perfume_id + 1을 새 ID로 사용 (AUTO INCREMENT 대체)
            next_id = conn.execute(
                "SELECT COALESCE(MAX(perfume_id),0)+1 FROM Perfume"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO Perfume VALUES (?,?,?,?,?,?,?)",
                [next_id, name, perfume_type, price, gender, possession_type, imagery_path],
            )
        return int(next_id)

    def find_all(self) -> pd.DataFrame:
        """전체 향수 목록을 Brand 테이블과 INNER JOIN하여 반환한다. [UC 3.1.1 가]
        Perfume → Perfume_Brand → Brand 순으로 3-way JOIN 수행."""
        with get_conn() as conn:
            return conn.execute("""
                SELECT p.perfume_id, p.name, p.type, p.price, p.gender,
                       p.possession_type, p.imagery_path, b.brand_name
                FROM   Perfume p
                INNER  JOIN Perfume_Brand pb ON p.perfume_id = pb.perfume_id
                INNER  JOIN Brand b          ON pb.brand_id  = b.brand_id
                ORDER  BY p.perfume_id
            """).df()

    def find_by_id(self, perfume_id: int) -> pd.DataFrame:
        """특정 perfume_id의 향수를 Brand 정보와 함께 반환한다."""
        with get_conn() as conn:
            return conn.execute("""
                SELECT p.perfume_id, p.name, p.type, p.price, p.gender,
                       p.possession_type, p.imagery_path, b.brand_name
                FROM   Perfume p
                LEFT   JOIN Perfume_Brand pb ON p.perfume_id = pb.perfume_id
                LEFT   JOIN Brand b          ON pb.brand_id  = b.brand_id
                WHERE  p.perfume_id=?
            """, [perfume_id]).df()

    def find_by_name(self, keyword: str) -> pd.DataFrame:
        """향수명에 키워드가 포함된 향수를 LIKE 검색으로 반환한다. [UC 3.1.2 가]
        Brand 테이블을 LEFT JOIN하여 브랜드명도 함께 출력한다."""
        with get_conn() as conn:
            return conn.execute("""
                SELECT p.perfume_id, p.name, p.type, p.price, p.gender,
                       p.possession_type, p.imagery_path, b.brand_name
                FROM   Perfume p
                LEFT   JOIN Perfume_Brand pb ON p.perfume_id = pb.perfume_id
                LEFT   JOIN Brand b          ON pb.brand_id  = b.brand_id
                WHERE  p.name LIKE ?
                ORDER  BY p.perfume_id
            """, [f"%{keyword}%"]).df()

    def update_possession_type(self, perfume_id: int, possession_type: str) -> bool:
        """특정 향수의 소지 여부(possession_type)만 업데이트한다."""
        with get_conn() as conn:
            conn.execute(
                "UPDATE Perfume SET possession_type=? WHERE perfume_id=?",
                [possession_type, perfume_id],
            )
        return True

    def delete(self, perfume_id: int) -> bool:
        """향수 및 연관된 모든 데이터를 삭제한다. [UC 3.1.6 가]
        외래키 제약으로 인해 자식 테이블(Perfume_Note, Perfume_Brand, Review)을
        먼저 삭제한 후 Perfume 테이블에서 삭제한다."""
        with get_conn() as conn:
            conn.execute("DELETE FROM Perfume_Note  WHERE perfume_id=?", [perfume_id])
            conn.execute("DELETE FROM Perfume_Brand WHERE perfume_id=?", [perfume_id])
            conn.execute("DELETE FROM Review        WHERE perfume_id=?", [perfume_id])
            conn.execute("DELETE FROM Perfume       WHERE perfume_id=?", [perfume_id])
        return True

    # ── Extra methods (UC 3.4, 3.5) ───────────────────────────────────

    def find_by_complex(
        self,
        top_note_ids:     list[int],
        mid_note_ids:     list[int],
        base_note_ids:    list[int],
        brand_ids:        list[int],
        possession_types: list[str],
        perfume_types:    list[str],
        min_rating:       int | None,
        max_price:        int | None,
    ) -> pd.DataFrame:
        """사용자가 설정한 복합 필터 조건으로 향수를 검색한다. [UC 3.1.3 나~마]
        조건이 없는 항목은 WHERE 절에서 제외되며,
        조건별로 동적 SQL을 생성하여 쿼리를 실행한다.
        평점 조건은 GROUP BY 후 HAVING AVG(rating)으로 처리한다."""
        conditions: list[str] = []
        params: list = []

        # 노트 조건: 각 분류(Top/Mid/Base)별 서브쿼리로 필터링
        for cls, ids in [("Top", top_note_ids), ("Mid", mid_note_ids), ("Base", base_note_ids)]:
            if ids:
                ph = ",".join(["?"] * len(ids))  # 파라미터 플레이스홀더 생성
                conditions.append(
                    f"p.perfume_id IN (SELECT perfume_id FROM Perfume_Note "
                    f"WHERE classification='{cls}' AND note_id IN ({ph}))"
                )
                params.extend(ids)

        # 브랜드 조건: Perfume_Brand 서브쿼리로 필터링
        if brand_ids:
            ph = ",".join(["?"] * len(brand_ids))
            conditions.append(
                f"p.perfume_id IN (SELECT perfume_id FROM Perfume_Brand WHERE brand_id IN ({ph}))"
            )
            params.extend(brand_ids)

        # 소지 여부 조건: IN 절 사용
        if possession_types:
            ph = ",".join(["?"] * len(possession_types))
            conditions.append(f"p.possession_type IN ({ph})")
            params.extend(possession_types)

        # 향수 유형 조건: IN 절 사용
        if perfume_types:
            ph = ",".join(["?"] * len(perfume_types))
            conditions.append(f"p.type IN ({ph})")
            params.extend(perfume_types)

        # 최대 가격 조건
        if max_price is not None:
            conditions.append("p.price <= ?")
            params.append(max_price)

        # WHERE 절 조립 (조건 없으면 빈 문자열)
        where  = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        # 평점 조건은 집계 함수이므로 HAVING 절 사용
        having = f"HAVING AVG(r.rating) >= {min_rating}" if min_rating is not None else ""

        with get_conn() as conn:
            return conn.execute(f"""
                SELECT p.perfume_id, p.name, p.type, p.price, p.gender,
                       p.possession_type, p.imagery_path, b.brand_name
                FROM   Perfume p
                LEFT   JOIN Perfume_Brand pb ON p.perfume_id = pb.perfume_id
                LEFT   JOIN Brand b          ON pb.brand_id  = b.brand_id
                LEFT   JOIN Review r         ON p.perfume_id = r.perfume_id
                {where}
                GROUP  BY p.perfume_id, p.name, p.type, p.price, p.gender,
                          p.possession_type, p.imagery_path, b.brand_name
                {having}
                ORDER  BY p.perfume_id
            """, params).df()

    def update_full(self, perfume_id: int, name: str, perfume_type: str,
                    possession_type: str, imagery_path: str | None) -> bool:
        """향수의 기본 정보(이름, 유형, 소지 여부, 이미지 경로)를 전체 수정한다. [UC 3.1.5 나]"""
        with get_conn() as conn:
            conn.execute(
                "UPDATE Perfume SET name=?, type=?, possession_type=?, imagery_path=? "
                "WHERE perfume_id=?",
                [name, perfume_type, possession_type, imagery_path, perfume_id],
            )
        return True
