import os, duckdb

DB_PATH = os.path.join(os.path.dirname(__file__), "scent_archive.db")

if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
    print(f"기존 DB 삭제: {DB_PATH}")

conn = duckdb.connect(DB_PATH)

for sql in [
    """CREATE TABLE Brand (
        brand_id   INTEGER PRIMARY KEY,
        brand_name VARCHAR  NOT NULL UNIQUE,
        country    VARCHAR(50) NOT NULL
    )""",
    """CREATE TABLE Note (
        note_id   INTEGER PRIMARY KEY,
        note_name VARCHAR(50) NOT NULL UNIQUE
    )""",
    """CREATE TABLE Perfume (
        perfume_id      INTEGER PRIMARY KEY,
        name            VARCHAR(50) NOT NULL,
        type            VARCHAR CHECK (type IN ('Parfum','EDP','EDT','EDC','Cologne')),
        price           INTEGER CHECK (price >= 0),
        gender          VARCHAR(20) CHECK (gender IN ('남성','여성','유니섹스')),
        possession_type VARCHAR(10) CHECK (possession_type IN ('본품','샘플','없음')),
        imagery_path    VARCHAR(255)
    )""",
    """CREATE TABLE Perfume_Brand (
        mapping_id INTEGER PRIMARY KEY,
        perfume_id INTEGER NOT NULL REFERENCES Perfume(perfume_id),
        brand_id   INTEGER NOT NULL REFERENCES Brand(brand_id),
        UNIQUE (perfume_id, brand_id)
    )""",
    """CREATE TABLE Review (
        review_id  INTEGER PRIMARY KEY,
        perfume_id INTEGER NOT NULL REFERENCES Perfume(perfume_id),
        author     VARCHAR(20) CHECK (author IN ('본인','타인')),
        rating     INTEGER CHECK (rating >= 1 AND rating <= 10),
        comment    VARCHAR(50)
    )""",
    """CREATE TABLE Perfume_Note (
        mapping_id     INTEGER PRIMARY KEY,
        perfume_id     INTEGER NOT NULL REFERENCES Perfume(perfume_id),
        note_id        INTEGER NOT NULL REFERENCES Note(note_id),
        classification VARCHAR(10) CHECK (classification IN ('Top','Mid','Base')),
        UNIQUE (perfume_id, note_id, classification)
    )""",
]:
    conn.execute(sql)

# ── 브랜드 (유명 향수 브랜드) ────────────────────────────────
brands = [
    ("에르메스",           "France"),
    ("샤넬",               "France"),
    ("딥티크",             "France"),
    ("프레데릭 말",        "France"),
    ("르 라보",            "USA"),
    ("조말론",             "UK"),
    ("톰포드",             "USA"),
    ("메종 마르지엘라",    "France"),
    ("크리드",             "France"),
    ("바이레도",           "Sweden"),
    ("아쿠아 디 파르마",   "Italy"),
    ("프라다",             "Italy"),
    ("구찌",               "Italy"),
    ("불가리",             "Italy"),
    ("조르지오 아르마니",  "Italy"),
    ("이브 생 로랑",       "France"),
    ("지방시",             "France"),
    ("랑방",               "France"),
    ("클로에",             "France"),
    ("버버리",             "UK"),
    ("나르시소 로드리게스","USA"),
    ("세르주 루텐스",      "France"),
    ("아닉 구딸",          "France"),
    ("킬리안",             "France"),
    ("라르티장 파퓨뫼르",  "France"),
    ("펜할리곤스",         "UK"),
    ("돌체앤가바나",       "Italy"),
    ("베르사체",           "Italy"),
    ("산타 마리아 노벨라", "Italy"),
    ("마리아주 프레르",    "France"),
]
conn.executemany("INSERT INTO Brand VALUES (?,?,?)",
                 [(i+1, n, c) for i, (n, c) in enumerate(brands)])

# ── Note dictionary (72) ──────────────────────────────────────
notes = [
    # Citrus
    "Bergamot","Lemon","Lime","Orange","Grapefruit","Mandarin","Yuzu","Citron",
    # Floral
    "Jasmine","Rose","Lilac","Peony","Iris","Tuberose","Freesia",
    "Lily of the Valley","Geranium","Osmanthus","Violet","Ylang Ylang","Neroli",
    "Orange Blossom","Magnolia","Mimosa","Carnation","Heliotrope",
    # Woody
    "Sandalwood","Cedarwood","Vetiver","Patchouli","Oakmoss","Guaiac Wood",
    "Cashmeran","Wood",
    # Musk / Amber
    "Musk","Amber","Civet","Labdanum","Benzoin","Olibanum",
    # Vanilla / Gourmand
    "Vanilla","Tonka Bean","Coumarin","Caramel","Chocolate","Coffee","Honey",
    # Spicy
    "Nutmeg","Cardamom","Black Pepper","Pink Pepper","Ginger","Clove","Cinnamon","Cumin",
    # Fresh / Aquatic
    "Mint","Eucalyptus","Sea Salt","Aquatic","Ozone","Basil","Lavender",
    # Resinous / Balsamic
    "Frankincense","Myrrh","Elemi","Peru Balsam",
    # Other
    "Leather","Tobacco","Smoky","Aldehyde","Orris Root","Ambroxan",
]
conn.executemany("INSERT INTO Note VALUES (?,?)",
                 [(i+1, n) for i, n in enumerate(notes)])

conn.close()

conn2 = duckdb.connect(DB_PATH, read_only=True)
print(f"DB 생성 완료: {DB_PATH}")
for (t,) in conn2.execute("SHOW TABLES").fetchall():
    cnt = conn2.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t:22s}: {cnt}행")
conn2.close()
