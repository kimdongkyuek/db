# ============================================================
# db_util.py — DuckDB 연결 유틸리티
# 프로젝트 전체에서 DB 커넥션을 일관되게 관리한다.
# ============================================================

import duckdb
import os
from contextlib import contextmanager

# DB 파일 경로: 프로젝트 루트 디렉토리의 scent_archive.db
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scent_archive.db")

# DB 초기화 여부 플래그 (중복 초기화 방지)
_initialized = False


def _ensure_db():
    """DB 파일이 없으면 init_db.py를 실행하여 스키마와 기초 데이터를 생성한다."""
    global _initialized
    if _initialized:
        return  # 이미 초기화된 경우 스킵
    if not os.path.exists(DB_PATH):
        # DB 파일이 없을 때 init_db.py를 서브프로세스로 실행
        import subprocess, sys
        init_script = os.path.join(os.path.dirname(os.path.dirname(__file__)), "init_db.py")
        subprocess.run([sys.executable, init_script], check=True)
    _initialized = True


@contextmanager
def get_conn():
    """
    DuckDB 커넥션을 열고 작업 완료 후 자동으로 닫는 컨텍스트 매니저.
    with get_conn() as conn: 형태로 사용하며,
    finally 블록에서 반드시 conn.close()를 호출하여 파일 잠금을 해제한다.
    → DBeaver 등 외부 도구와 동시 접근이 가능해진다.
    """
    _ensure_db()
    conn = duckdb.connect(DB_PATH)  # 읽기/쓰기 커넥션 오픈
    try:
        yield conn  # with 블록 내부에서 conn 사용
    finally:
        conn.close()  # 예외 발생 여부와 관계없이 항상 닫음


def get_connection():
    """
    레거시 호환용 함수 — 커넥션 객체를 직접 반환한다.
    사용 후 반드시 .close()를 직접 호출해야 한다.
    새로 작성하는 코드는 get_conn() 컨텍스트 매니저를 사용할 것.
    """
    _ensure_db()
    return duckdb.connect(DB_PATH)
