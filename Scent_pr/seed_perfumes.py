"""
보유/시향 향수 데이터 삽입 스크립트
- 기존 향수 데이터 전체 삭제 후 재삽입
- 가격, 이미지 경로, 본인 평가는 앱에서 직접 입력
"""
import os, duckdb, sys
sys.stdout.reconfigure(encoding="utf-8")

DB_PATH = os.path.join(os.path.dirname(__file__), "scent_archive.db")
conn = duckdb.connect(DB_PATH)

# ── 1. 기존 향수 데이터 초기화 ────────────────────────────────
conn.execute("DELETE FROM Review")
conn.execute("DELETE FROM Perfume_Note")
conn.execute("DELETE FROM Perfume_Brand")
conn.execute("DELETE FROM Perfume")
print("기존 향수 데이터 삭제 완료")

# ── 2. 누락 브랜드 추가 ──────────────────────────────────────
def upsert_brand(name, country):
    row = conn.execute("SELECT brand_id FROM Brand WHERE brand_name=?", [name]).fetchone()
    if row:
        return int(row[0])
    nid = conn.execute("SELECT COALESCE(MAX(brand_id),0)+1 FROM Brand").fetchone()[0]
    conn.execute("INSERT INTO Brand VALUES (?,?,?)", [nid, name, country])
    print(f"  브랜드 추가: {name}")
    return int(nid)

upsert_brand("이솝",       "Australia")
upsert_brand("캘빈 클라인", "USA")

# ── 3. 헬퍼 ─────────────────────────────────────────────────
def note_id(name):
    row = conn.execute("SELECT note_id FROM Note WHERE note_name=?", [name]).fetchone()
    if not row:
        print(f"  [경고] 노트 없음: {name}")
        return None
    return int(row[0])

def brand_id(name):
    row = conn.execute("SELECT brand_id FROM Brand WHERE brand_name=?", [name]).fetchone()
    if not row:
        raise ValueError(f"브랜드 없음: {name}")
    return int(row[0])

_pid = [0]; _pb = [0]; _pn = [0]

def insert_perfume(name, brand, p_type, gender, possession,
                   top, mid, base):
    _pid[0] += 1; pid = _pid[0]
    conn.execute("INSERT INTO Perfume VALUES (?,?,?,?,?,?,?)",
                 [pid, name, p_type, None, gender, possession, None])

    _pb[0] += 1
    conn.execute("INSERT INTO Perfume_Brand VALUES (?,?,?)",
                 [_pb[0], pid, brand_id(brand)])

    for cls, notes in [("Top", top), ("Mid", mid), ("Base", base)]:
        for n in notes:
            nid = note_id(n)
            if nid:
                _pn[0] += 1
                conn.execute("INSERT INTO Perfume_Note VALUES (?,?,?,?)",
                             [_pn[0], pid, nid, cls])
    print(f"  추가: {name}")

# ── 4. 향수 데이터 ───────────────────────────────────────────
print("\n향수 삽입 시작")

# ── Frédéric Malle ──────────────────────────────────────────
insert_perfume(
    "Portrait of a Lady", "프레데릭 말", "EDP", "유니섹스", "본품",
    top  = ["Cinnamon", "Pink Pepper"],
    mid  = ["Rose", "Patchouli", "Clove"],
    base = ["Sandalwood", "Musk", "Benzoin", "Olibanum"],
)
insert_perfume(
    "Géranium pour Monsieur", "프레데릭 말", "EDP", "남성", "본품",
    top  = ["Geranium", "Mint"],
    mid  = ["Lavender", "Geranium"],
    base = ["Vetiver", "Amber", "Musk"],
)

# ── Le Labo ─────────────────────────────────────────────────
insert_perfume(
    "Baie 19", "르 라보", "EDP", "유니섹스", "없음",
    top  = ["Violet", "Basil"],
    mid  = ["Iris", "Oakmoss"],
    base = ["Musk", "Ambroxan"],
)
insert_perfume(
    "Another 13", "르 라보", "EDP", "유니섹스", "없음",
    top  = ["Ambroxan"],
    mid  = ["Jasmine", "Musk"],
    base = ["Ambroxan", "Oakmoss"],
)
insert_perfume(
    "Santal 33", "르 라보", "EDP", "유니섹스", "없음",
    top  = ["Cardamom", "Iris"],
    mid  = ["Sandalwood", "Cedarwood", "Violet"],
    base = ["Musk", "Leather", "Amber"],
)

# ── Kilian ──────────────────────────────────────────────────
insert_perfume(
    "Angels' Share", "킬리안", "EDP", "유니섹스", "없음",
    top  = ["Cinnamon", "Nutmeg"],
    mid  = ["Vanilla", "Caramel", "Tonka Bean"],
    base = ["Sandalwood", "Oakmoss"],
)

# ── Maison Margiela ─────────────────────────────────────────
insert_perfume(
    "Whispers in the Library", "메종 마르지엘라", "EDT", "유니섹스", "없음",
    top  = ["Aldehyde", "Bergamot"],
    mid  = ["Iris", "Rose"],
    base = ["Sandalwood", "Vetiver", "Musk"],
)
insert_perfume(
    "Replica Fireplace", "메종 마르지엘라", "EDT", "유니섹스", "없음",
    top  = ["Smoky", "Guaiac Wood"],
    mid  = ["Cashmeran", "Wood"],
    base = ["Musk", "Benzoin"],
)
insert_perfume(
    "Replica Jazz Club", "메종 마르지엘라", "EDT", "남성", "본품",
    top  = ["Pink Pepper", "Lemon"],
    mid  = ["Tobacco", "Vetiver"],
    base = ["Vanilla", "Musk", "Tonka Bean"],
)
insert_perfume(
    "Replica Lazy Sunday Morning", "메종 마르지엘라", "EDT", "유니섹스", "없음",
    top  = ["Aldehyde", "Bergamot"],
    mid  = ["Rose", "Iris", "Peony"],
    base = ["Musk", "Sandalwood"],
)

# ── Aesop ────────────────────────────────────────────────────
insert_perfume(
    "Tacit", "이솝", "EDP", "유니섹스", "없음",
    top  = ["Basil", "Lemon"],
    mid  = ["Vetiver", "Cedarwood"],
    base = ["Musk", "Sandalwood"],
)
insert_perfume(
    "Hwyl", "이솝", "EDP", "유니섹스", "없음",
    top  = ["Bergamot", "Cedarwood"],
    mid  = ["Vetiver", "Wood"],
    base = ["Sandalwood", "Musk"],
)

# ── Santa Maria Novella ──────────────────────────────────────
insert_perfume(
    "Alva di Seoul", "산타 마리아 노벨라", "EDP", "유니섹스", "없음",
    top  = ["Bergamot", "Yuzu"],
    mid  = ["Rose", "Magnolia"],
    base = ["Sandalwood", "Musk", "Cedarwood"],
)

# ── Diptyque ─────────────────────────────────────────────────
insert_perfume(
    "Orphéon", "딥티크", "EDP", "유니섹스", "없음",
    top  = ["Bergamot", "Pink Pepper"],
    mid  = ["Rose", "Iris", "Violet"],
    base = ["Sandalwood", "Vetiver", "Musk", "Oakmoss"],
)
insert_perfume(
    "Fleur de Peau", "딥티크", "EDP", "유니섹스", "없음",
    top  = ["Aldehyde", "Musk"],
    mid  = ["Iris", "Rose"],
    base = ["Musk", "Sandalwood", "Ambroxan"],
)

# ── Jo Malone ────────────────────────────────────────────────
insert_perfume(
    "Wood Sage & Sea Salt", "조말론", "Cologne", "유니섹스", "없음",
    top  = ["Sea Salt"],
    mid  = ["Basil", "Wood"],
    base = ["Musk", "Ambroxan"],
)

# ── Calvin Klein ─────────────────────────────────────────────
insert_perfume(
    "CK One", "캘빈 클라인", "EDT", "유니섹스", "본품",
    top  = ["Bergamot", "Lemon", "Mandarin"],
    mid  = ["Jasmine", "Rose", "Violet"],
    base = ["Sandalwood", "Musk", "Amber", "Oakmoss"],
)

# ── Dolce & Gabbana ──────────────────────────────────────────
insert_perfume(
    "Light Blue", "돌체앤가바나", "EDT", "여성", "본품",
    top  = ["Lemon", "Grapefruit"],
    mid  = ["Jasmine", "Rose"],
    base = ["Cedarwood", "Musk", "Amber"],
)

# ── Hermès ───────────────────────────────────────────────────
insert_perfume(
    "Terre d'Hermès", "에르메스", "EDT", "남성", "없음",
    top  = ["Orange", "Grapefruit"],
    mid  = ["Black Pepper", "Geranium", "Vetiver"],
    base = ["Cedarwood", "Benzoin"],
)

conn.close()
print(f"\n완료 — 총 {_pid[0]}개 향수 삽입")
