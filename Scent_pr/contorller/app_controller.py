# ============================================================
# app_controller.py — Flet GUI 컨트롤러 (Facade 패턴)
# 사용자 인터페이스(View)와 서비스 계층(Service)을 연결한다.
# 모든 화면 구성, 이벤트 처리, 다이얼로그 관리를 담당한다.
# ============================================================

import flet as ft
import pandas as _pd
from service.perfume_service import PerfumeService


def _v(val, default=""):
    """DuckDB에서 반환된 pd.NA / None 값을 default로 안전하게 치환한다.
    itertuples()로 접근한 NULL 컬럼은 pd.NA가 되어 bool 평가 시 오류가 발생하므로
    이 함수를 통해 항상 안전한 문자열로 변환한다."""
    try:
        return default if _pd.isna(val) else val
    except (TypeError, ValueError):
        return val if val is not None else default

# ── 전역 상수 정의 ───────────────────────────────────────────
TYPES      = ["Parfum", "EDP", "EDT", "EDC", "Cologne"]   # 향수 유형 목록
POSSESSION = ["본품", "샘플", "없음"]                        # 소지 여부 목록
GENDERS    = ["남성", "여성", "유니섹스"]                     # 성별 목록
AUTHORS    = ["본인", "타인"]                                 # 평가 작성자 유형
RATINGS    = list(range(10, 0, -1))                         # 평점 범위 10~1
PRICES     = [50, 30, 20, 10, 5]                            # 가격 필터 기준 (만원 단위)


# ── UI 헬퍼 함수 ─────────────────────────────────────────────
def _cell(text, width=120):
    """목록 테이블의 단일 셀을 생성하는 헬퍼 함수."""
    return ft.Container(
        ft.Text(str(text), size=12, overflow=ft.TextOverflow.ELLIPSIS),
        width=width, padding=ft.Padding(4, 2, 4, 2),
    )


def _radio_row(values) -> ft.RadioGroup:
    """값 목록으로 가로 배치 RadioGroup을 생성하는 헬퍼 함수."""
    return ft.RadioGroup(
        content=ft.Row([ft.Radio(value=v, label=v) for v in values], wrap=True)
    )


def _cb_group(items: list[tuple]) -> tuple[ft.Column, dict]:
    """(key, label) 튜플 목록으로 체크박스 그룹을 생성한다.
    반환값: (체크박스가 담긴 Column, {key: Checkbox} 딕셔너리)"""
    store: dict = {}
    col = ft.Column(spacing=1)
    for key, label in items:
        cb = ft.Checkbox(label=label, value=False)
        store[key] = cb          # key로 나중에 선택 여부를 조회
        col.controls.append(cb)
    return col, store


# ── 다이얼로그 유틸리티 ──────────────────────────────────────
def _open_dlg(page: ft.Page, dlg: ft.AlertDialog):
    """AlertDialog를 page.overlay에 추가하고 열린 상태로 표시한다."""
    if dlg not in page.overlay:
        page.overlay.append(dlg)
    dlg.open = True
    page.update()


def _close_dlg(page: ft.Page, dlg: ft.AlertDialog):
    """AlertDialog를 닫는다."""
    dlg.open = False
    page.update()


# ════════════════════════════════════════════════════════════
class AppController:
    """애플리케이션 전체 UI를 관리하는 컨트롤러 클래스.
    PerfumeService를 통해 비즈니스 로직을 호출하며,
    Flet 위젯을 조합하여 화면을 구성한다."""

    def __init__(self):
        # PerfumeService 인스턴스 생성 — 내부적으로 모든 Repository가 초기화된다
        self._svc = PerfumeService()

    # ── 추가 다이얼로그 ──────────────────────────────────────
    def _add_dialog(self, page: ft.Page, on_done):  # [UC 3.1.4 가~마]
        """신규 향수 등록 다이얼로그를 생성하고 열린다.
        on_done: 등록 완료 후 목록을 갱신하는 콜백 함수."""
        brands = self._svc.get_all_brands()
        notes  = self._svc.get_all_notes()

        tf_name  = ft.TextField(label="향수명", width=280)
        tf_price = ft.TextField(label="가격(원)", width=130, keyboard_type=ft.KeyboardType.NUMBER)
        tf_img   = ft.TextField(label="이미지 경로 (선택)", width=420)

        type_rg   = _radio_row(TYPES)
        poss_rg   = _radio_row(POSSESSION)
        gender_rg = _radio_row(GENDERS)

        # 브랜드 라디오 — 기존 브랜드 목록에서 선택하거나 신규 추가 가능
        brand_rg = ft.RadioGroup(content=ft.Column(spacing=1))
        new_brand_name    = ft.TextField(label="새 브랜드명", width=180)
        new_brand_country = ft.TextField(label="국가", width=100)
        add_brand_btn     = ft.TextButton("추가")

        def _refresh_brands():
            """브랜드 라디오 목록을 DB에서 다시 불러와 갱신한다."""
            brand_rg.content.controls.clear()
            for b in self._svc.get_all_brands().itertuples(index=False):
                brand_rg.content.controls.append(
                    ft.Radio(value=str(b.brand_id), label=f"{b.brand_id}. {b.brand_name}"))

        def _add_brand(_):
            """신규 브랜드를 Brand 테이블에 INSERT하고 라디오 목록을 갱신한다."""
            if new_brand_name.value.strip():
                bid, _ = self._svc.add_brand(new_brand_name.value.strip(),
                                             new_brand_country.value.strip() or "미입력")
                new_brand_name.value = new_brand_country.value = ""
                _refresh_brands()
                brand_rg.value = str(bid)  # 새로 추가된 브랜드를 자동 선택
                page.update()
        add_brand_btn.on_click = _add_brand
        _refresh_brands()

        # 노트 체크박스 — Top → Mid → Base 단계별 선택 (스테퍼 UI)
        note_cbs: dict[str, dict] = {"Top": {}, "Mid": {}, "Base": {}}
        note_items = [(int(n.note_id), n.note_name) for n in notes.itertuples(index=False)]
        cls_list = ["Top", "Mid", "Base"]
        step = [0]  # 현재 스테퍼 단계를 리스트로 관리 (클로저에서 수정 가능)

        note_panels = []
        note_panel_cols = []
        for cls in cls_list:
            col, store = _cb_group(note_items)
            note_cbs[cls] = store
            note_panel_cols.append(col)
            note_panels.append(
                ft.Container(
                    ft.Column([col], scroll=ft.ScrollMode.AUTO, spacing=1),
                    visible=(cls == "Top"),
                    height=160,
                )
            )

        step_label = ft.Text("1 / 3  —  Top 노트 선택",
                             weight=ft.FontWeight.BOLD, size=13)

        def _go(delta):
            """스테퍼 이동: delta=-1이면 이전, +1이면 다음 단계로 이동한다."""
            step[0] = max(0, min(2, step[0] + delta))
            for i, panel in enumerate(note_panels):
                panel.visible = (i == step[0])  # 현재 단계 패널만 표시
            step_label.value = f"{step[0]+1} / 3  —  {cls_list[step[0]]} 노트 선택"
            page.update()

        tf_note_new = ft.TextField(
            hint_text="새 노트명", width=170, height=34,
            content_padding=ft.Padding(8, 0, 8, 0),
        )
        note_add_msg = ft.Text("", size=11, color=ft.Colors.GREEN_600)

        def _add_note_inline(_):
            """새 노트를 Note 테이블에 INSERT하고 모든 분류의 체크박스 목록에 즉시 반영한다."""
            name = tf_note_new.value.strip()
            if not name:
                return
            nid, nname = self._svc.add_note(name)  # DB에 노트 저장
            tf_note_new.value = ""
            note_add_msg.value = f"✓ '{nname}' 추가됨"
            # Top/Mid/Base 세 패널 모두에 동일한 체크박스 추가
            for cls, inner_col in zip(cls_list, note_panel_cols):
                cb = ft.Checkbox(label=nname, value=False)
                note_cbs[cls][nid] = cb
                inner_col.controls.append(cb)
            page.update()

        note_stepper = ft.Column([
            ft.Row([
                step_label,
                ft.IconButton(ft.Icons.ARROW_BACK_IOS,  on_click=lambda _: _go(-1),
                              tooltip="이전"),
                ft.IconButton(ft.Icons.ARROW_FORWARD_IOS, on_click=lambda _: _go(1),
                              tooltip="다음"),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Container(
                ft.Column(note_panels),
                border=ft.Border.all(1, ft.Colors.GREY_300),
                border_radius=6, padding=6, width=320, height=180,
            ),
        ], spacing=4)

        # 평점
        self_rg    = _radio_row([str(r) for r in RATINGS])
        other_rg   = _radio_row([str(r) for r in RATINGS])
        tf_self_c  = ft.TextField(label="본인 한줄평", width=420, max_length=50)
        tf_other_c = ft.TextField(label="타인 한줄평", width=420, max_length=50)

        status = ft.Text("", color=ft.Colors.RED)  # 유효성 검사 오류 메시지 표시용

        def _submit(_):
            """입력값을 검증하고 PerfumeService.register_perfume()을 호출하여 DB에 저장한다."""
            # 필수 입력값 검증
            if not tf_name.value.strip():
                status.value = "향수명을 입력하세요."; page.update(); return
            try:
                bid = int(brand_rg.value or "0")
                assert bid > 0
            except (ValueError, AssertionError):
                status.value = "브랜드를 선택하세요."; page.update(); return
            try:
                price = int(tf_price.value or "0")
            except ValueError:
                status.value = "가격을 숫자로 입력하세요."; page.update(); return

            # 서비스 계층에 등록 요청 — Perfume, Perfume_Brand, Perfume_Note, Review 순으로 INSERT
            self._svc.register_perfume(
                name=tf_name.value.strip(),
                perfume_type=type_rg.value or TYPES[0],
                price=price,
                gender=gender_rg.value or GENDERS[2],
                possession_type=poss_rg.value or POSSESSION[2],
                imagery_path=tf_img.value or None,
                brand_id=bid,
                top_note_ids=[k for k, cb in note_cbs["Top"].items()  if cb.value],
                mid_note_ids=[k for k, cb in note_cbs["Mid"].items()  if cb.value],
                base_note_ids=[k for k, cb in note_cbs["Base"].items() if cb.value],
                self_rating=int(self_rg.value)   if self_rg.value  else None,
                self_comment=tf_self_c.value,
                other_rating=int(other_rg.value) if other_rg.value else None,
                other_comment=tf_other_c.value,
            )
            page.snack_bar = ft.SnackBar(
                content=ft.Text("등록 완료! 향수가 추가되었습니다."), open=True)
            on_done()
            _close_dlg(page, dlg)

        dlg = ft.AlertDialog(
            title=ft.Text("향수 등록"),
            content=ft.Container(
                ft.Column([
                    ft.Row([tf_name, tf_price]),
                    ft.Text("성별", weight=ft.FontWeight.BOLD), gender_rg,
                    ft.Row([
                        ft.Column([
                            ft.Text("브랜드 선택", weight=ft.FontWeight.BOLD),
                            ft.Container(
                                ft.Column([brand_rg], scroll=ft.ScrollMode.AUTO, spacing=2),
                                width=220, height=180,
                                border=ft.Border.all(1, ft.Colors.GREY_300),
                                border_radius=6, padding=6,
                            ),
                        ]),
                        ft.VerticalDivider(width=12),
                        note_stepper,
                    ], vertical_alignment=ft.CrossAxisAlignment.START),
                    ft.Container(
                        ft.Column([
                            ft.Row([
                                ft.Text("노트 추가", size=12, weight=ft.FontWeight.BOLD),
                                tf_note_new,
                                ft.IconButton(ft.Icons.ADD_CIRCLE_OUTLINE, tooltip="노트 추가",
                                              on_click=_add_note_inline),
                                note_add_msg,
                            ], spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Row([
                                ft.Text("브랜드 추가", size=12, weight=ft.FontWeight.BOLD),
                                new_brand_name, new_brand_country, add_brand_btn,
                            ], spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        ], spacing=4),
                        border=ft.Border.all(1, ft.Colors.GREEN_100),
                        border_radius=8, padding=ft.Padding(10, 6, 10, 6),
                    ),
                    ft.Text("향수 유형", weight=ft.FontWeight.BOLD), type_rg,
                    ft.Text("소지 상태", weight=ft.FontWeight.BOLD), poss_rg,
                    tf_img,
                    ft.Divider(),
                    ft.Text("본인 평점", weight=ft.FontWeight.BOLD),
                    ft.Container(self_rg,
                                 border=ft.Border.all(1, ft.Colors.GREY_200),
                                 border_radius=4, padding=4),
                    tf_self_c,
                    ft.Text("타인 평점", weight=ft.FontWeight.BOLD),
                    ft.Container(other_rg,
                                 border=ft.Border.all(1, ft.Colors.GREY_200),
                                 border_radius=4, padding=4),
                    tf_other_c,
                    status,
                ], scroll=ft.ScrollMode.AUTO, spacing=8),
                width=600, height=500,
            ),
            actions=[
                ft.TextButton("취소", on_click=lambda _: _close_dlg(page, dlg)),
                ft.ElevatedButton("등록", on_click=_submit),
            ],
        )
        _open_dlg(page, dlg)

    # ── 수정 다이얼로그 ──────────────────────────────────────
    def _edit_dialog(self, page: ft.Page, row, on_done):  # [UC 3.1.5 가~마]
        """선택한 향수의 정보를 수정하는 다이얼로그를 열다.
        기존 값을 자동으로 불러와 입력 필드에 채운다.
        row: itertuples()로 반환된 namedtuple (향수 정보 포함)"""
        brands = self._svc.get_all_brands()
        notes  = self._svc.get_all_notes()

        tf_name = ft.TextField(label="향수명", width=280, value=row.name)
        tf_img  = ft.TextField(label="이미지 경로", width=420, value=_v(row.imagery_path))

        type_rg = _radio_row(TYPES)
        type_rg.value = _v(row.type, TYPES[0])

        poss_rg = _radio_row(POSSESSION)
        poss_rg.value = row.possession_type

        # 브랜드 라디오 — 현재 브랜드 선택
        brand_rg = ft.RadioGroup(content=ft.Column(spacing=1))
        for b in brands.itertuples(index=False):
            brand_rg.content.controls.append(
                ft.Radio(value=str(b.brand_id), label=f"{b.brand_id}. {b.brand_name}"))
        current_bid = self._svc.get_brand_id_for_perfume(int(row.perfume_id))
        brand_rg.value = str(current_bid) if current_bid else None

        # 노트 체크박스 — 기존 선택 복원
        note_cbs: dict[str, dict] = {"Top": {}, "Mid": {}, "Base": {}}
        note_items = [(int(n.note_id), n.note_name) for n in notes.itertuples(index=False)]
        cls_list = ["Top", "Mid", "Base"]
        step = [0]

        note_panels = []
        note_panel_cols = []
        for cls in cls_list:
            col, store = _cb_group(note_items)
            note_cbs[cls] = store
            note_panel_cols.append(col)
            note_panels.append(
                ft.Container(
                    ft.Column([col], scroll=ft.ScrollMode.AUTO, spacing=1),
                    visible=(cls == "Top"),
                    height=160,
                )
            )

        # 기존 노트 체크 — DB에서 불러온 노트명 기준으로 체크박스 상태 복원
        note_name_map = {int(n.note_id): n.note_name for n in notes.itertuples(index=False)}
        top_notes  = row.top_notes  if isinstance(row.top_notes,  list) else []
        mid_notes  = row.mid_notes  if isinstance(row.mid_notes,  list) else []
        base_notes = row.base_notes if isinstance(row.base_notes, list) else []
        # 각 노트 ID가 기존 선택 목록에 있으면 체크 표시
        for nid, cb in note_cbs["Top"].items():
            cb.value = note_name_map.get(nid, "") in top_notes
        for nid, cb in note_cbs["Mid"].items():
            cb.value = note_name_map.get(nid, "") in mid_notes
        for nid, cb in note_cbs["Base"].items():
            cb.value = note_name_map.get(nid, "") in base_notes

        step_label = ft.Text("1 / 3  —  Top 노트", weight=ft.FontWeight.BOLD, size=13)

        def _go(delta):
            step[0] = max(0, min(2, step[0] + delta))
            for i, panel in enumerate(note_panels):
                panel.visible = (i == step[0])
            step_label.value = f"{step[0]+1} / 3  —  {cls_list[step[0]]} 노트"
            page.update()

        tf_note_new  = ft.TextField(hint_text="새 노트명", width=170, height=34,
                                    content_padding=ft.Padding(8, 0, 8, 0))
        note_add_msg = ft.Text("", size=11, color=ft.Colors.GREEN_600)

        def _add_note_inline(_):
            name = tf_note_new.value.strip()
            if not name:
                return
            nid, nname = self._svc.add_note(name)
            tf_note_new.value = ""
            note_add_msg.value = f"✓ '{nname}'"
            for cls, inner_col in zip(cls_list, note_panel_cols):
                cb = ft.Checkbox(label=nname, value=False)
                note_cbs[cls][nid] = cb
                inner_col.controls.append(cb)
            page.update()

        note_stepper = ft.Column([
            ft.Row([
                step_label,
                ft.IconButton(ft.Icons.ARROW_BACK_IOS,  on_click=lambda _: _go(-1)),
                ft.IconButton(ft.Icons.ARROW_FORWARD_IOS, on_click=lambda _: _go(1)),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Container(
                ft.Column(note_panels),
                border=ft.Border.all(1, ft.Colors.GREY_300),
                border_radius=6, padding=6, width=320, height=180,
            ),
        ], spacing=4)

        # 평점 — 기존 값 복원
        self_rg    = _radio_row([str(r) for r in RATINGS])
        other_rg   = _radio_row([str(r) for r in RATINGS])
        tf_self_c  = ft.TextField(label="본인 한줄평", width=420, max_length=50)
        tf_other_c = ft.TextField(label="타인 한줄평", width=420, max_length=50)

        for rv in self._svc.get_reviews(int(row.perfume_id)).itertuples(index=False):
            if rv.author == "본인":
                self_rg.value = str(rv.rating)
                tf_self_c.value = _v(rv.comment)
            elif rv.author == "타인":
                other_rg.value = str(rv.rating)
                tf_other_c.value = _v(rv.comment)

        status = ft.Text("", color=ft.Colors.RED)

        def _submit(_):
            if not tf_name.value.strip():
                status.value = "향수명을 입력하세요."; page.update(); return
            try:
                bid = int(brand_rg.value or "0")
                assert bid > 0
            except (ValueError, AssertionError):
                status.value = "브랜드를 선택하세요."; page.update(); return

            self._svc.update_perfume(
                perfume_id=int(row.perfume_id),
                name=tf_name.value.strip(),
                perfume_type=type_rg.value or TYPES[0],
                possession_type=poss_rg.value or POSSESSION[2],
                imagery_path=tf_img.value or None,
                brand_id=bid,
                top_note_ids=[k for k, cb in note_cbs["Top"].items()  if cb.value],
                mid_note_ids=[k for k, cb in note_cbs["Mid"].items()  if cb.value],
                base_note_ids=[k for k, cb in note_cbs["Base"].items() if cb.value],
                self_rating=int(self_rg.value)   if self_rg.value  else None,
                self_comment=tf_self_c.value,
                other_rating=int(other_rg.value) if other_rg.value else None,
                other_comment=tf_other_c.value,
            )
            page.snack_bar = ft.SnackBar(content=ft.Text("수정 완료!"), open=True)
            on_done()
            _close_dlg(page, dlg)

        dlg = ft.AlertDialog(
            title=ft.Text(f"수정 — {row.name}"),
            content=ft.Container(
                ft.Column([
                    tf_name,
                    ft.Row([
                        ft.Column([
                            ft.Text("브랜드 선택", weight=ft.FontWeight.BOLD),
                            ft.Container(
                                ft.Column([brand_rg], scroll=ft.ScrollMode.AUTO, spacing=2),
                                width=220, height=180,
                                border=ft.Border.all(1, ft.Colors.GREY_300),
                                border_radius=6, padding=6,
                            ),
                        ]),
                        ft.VerticalDivider(width=12),
                        note_stepper,
                    ], vertical_alignment=ft.CrossAxisAlignment.START),
                    ft.Text("향수 유형", weight=ft.FontWeight.BOLD), type_rg,
                    ft.Text("소지 상태", weight=ft.FontWeight.BOLD), poss_rg,
                    tf_img,
                    ft.Divider(),
                    ft.Text("본인 평점", weight=ft.FontWeight.BOLD),
                    ft.Container(self_rg,
                                 border=ft.Border.all(1, ft.Colors.GREY_200),
                                 border_radius=4, padding=4),
                    tf_self_c,
                    ft.Text("타인 평점", weight=ft.FontWeight.BOLD),
                    ft.Container(other_rg,
                                 border=ft.Border.all(1, ft.Colors.GREY_200),
                                 border_radius=4, padding=4),
                    tf_other_c,
                    status,
                ], scroll=ft.ScrollMode.AUTO, spacing=8),
                width=620, height=520,
            ),
            actions=[
                ft.TextButton("취소", on_click=lambda _: _close_dlg(page, dlg)),
                ft.ElevatedButton("저장", on_click=_submit),
            ],
        )
        _open_dlg(page, dlg)

    # ── 삭제 확인 다이얼로그 ─────────────────────────────────
    def _delete_dialog(self, page: ft.Page, row, on_done):  # [UC 3.1.6 가]
        """향수 삭제 확인 다이얼로그를 열다.
        확인 시 Perfume_Note → Perfume_Brand → Review → Perfume 순으로 DELETE한다."""
        def _confirm(_):
            # 서비스 계층에 삭제 요청 — 연관 테이블 포함 전체 삭제
            self._svc.delete_perfume(int(row.perfume_id))
            page.snack_bar = ft.SnackBar(
                content=ft.Text(f"'{row.name}' 삭제 완료"), open=True)
            on_done()
            _close_dlg(page, dlg)

        dlg = ft.AlertDialog(
            title=ft.Text("향수 삭제"),
            content=ft.Text(f"'{row.name}' 을(를) 삭제하시겠습니까?"),
            actions=[
                ft.TextButton("취소", on_click=lambda _: _close_dlg(page, dlg)),
                ft.ElevatedButton("삭제", on_click=_confirm,
                                  style=ft.ButtonStyle(color=ft.Colors.RED)),
            ],
        )
        _open_dlg(page, dlg)

    # ── 메인 화면 ────────────────────────────────────────────
    def build_main(self, page: ft.Page) -> ft.Control:
        """메인 화면 전체 레이아웃을 구성하고 반환한다.
        검색창, 필터 패널, 결과 목록, 추가 버튼으로 구성된다."""
        tf_search = ft.TextField(
            hint_text="향수 이름으로 검색...",
            expand=True, height=42,
            border_radius=20,
            content_padding=ft.Padding(16, 0, 16, 0),
            on_submit=lambda e: _do_search(),
        )

        filter_panel = ft.Column(visible=False, spacing=6)

        def _toggle_filter(_):
            filter_panel.visible = not filter_panel.visible
            page.update()

        filter_btn = ft.IconButton(
            icon=ft.Icons.FILTER_LIST,
            tooltip="필터",
            on_click=_toggle_filter,
        )
        search_btn = ft.IconButton(
            icon=ft.Icons.SEARCH,
            tooltip="검색",
            on_click=lambda _: _do_search(),
        )

        # ── 필터 패널 초기 데이터 로드 ──────────────────────
        # 브랜드/노트 목록은 앱 시작 시 한 번 로드 (동적 추가는 별도 처리)
        brands = self._svc.get_all_brands()
        notes  = self._svc.get_all_notes()

        note_top:   dict = {}
        note_mid:   dict = {}
        note_base:  dict = {}
        brand_cbs:  dict = {}
        rating_cbs: dict = {}
        price_cbs:  dict = {}
        poss_cbs:   dict = {}
        type_cbs:   dict = {}

        def _filter_box(title, col, width=150, height=120):
            return ft.Column([
                ft.Text(title, weight=ft.FontWeight.BOLD, size=12),
                ft.Container(
                    ft.Column([col], scroll=ft.ScrollMode.AUTO, spacing=1),
                    width=width, height=height,
                    border=ft.Border.all(1, ft.Colors.GREY_300),
                    border_radius=6, padding=6,
                ),
            ], spacing=2)

        note_items = [(int(n.note_id), n.note_name) for n in notes.itertuples(index=False)]
        top_col,  note_top   = _cb_group(note_items)
        mid_col,  note_mid   = _cb_group(note_items)
        base_col, note_base  = _cb_group(note_items)
        brand_col, brand_cbs = _cb_group(
            [(int(b.brand_id), b.brand_name) for b in brands.itertuples(index=False)]
        )
        rating_col, rating_cbs = _cb_group([(r, str(r)) for r in RATINGS])
        price_col,  price_cbs  = _cb_group([(pv, f"{pv}만원 이하") for pv in PRICES])
        poss_col,   poss_cbs   = _cb_group([(pv, pv) for pv in POSSESSION])
        type_col,   type_cbs   = _cb_group([(tv, tv) for tv in TYPES])

        def _reset_filters(_=None):
            """모든 필터 체크박스와 검색창을 초기화한다."""
            for store in (note_top, note_mid, note_base, brand_cbs,
                          rating_cbs, price_cbs, poss_cbs, type_cbs):
                for cb in store.values():
                    cb.value = False
            tf_search.value = ""
            page.update()

        # ── 노트 / 브랜드 추가 ──────────────────────────────
        tf_new_note = ft.TextField(
            label="새 노트명", width=160, height=38,
            content_padding=ft.Padding(8, 0, 8, 0),
        )
        tf_new_brand   = ft.TextField(
            label="브랜드명", width=140, height=38,
            content_padding=ft.Padding(8, 0, 8, 0),
        )
        tf_new_country = ft.TextField(
            label="국가", width=80, height=38,
            content_padding=ft.Padding(8, 0, 8, 0),
        )

        def _do_add_note(_):
            """필터 패널에서 새 노트를 추가한다.
            Note 테이블에 INSERT 후 Top/Mid/Base 필터 체크박스에 즉시 반영한다."""
            name = tf_new_note.value.strip()
            if not name:
                return
            nid, nname = self._svc.add_note(name)
            tf_new_note.value = ""
            for store, col in [(note_top, top_col), (note_mid, mid_col), (note_base, base_col)]:
                cb = ft.Checkbox(label=nname, value=False)
                store[nid] = cb
                col.controls.append(cb)
            page.snack_bar = ft.SnackBar(
                content=ft.Text(f"노트 '{nname}' 추가됨"), open=True)
            page.update()

        def _do_add_brand(_):
            """필터 패널에서 새 브랜드를 추가한다.
            Brand 테이블에 INSERT 후 브랜드 필터 체크박스에 즉시 반영한다."""
            name = tf_new_brand.value.strip()
            if not name:
                return
            bid, bname = self._svc.add_brand(name, tf_new_country.value.strip() or "미입력")
            tf_new_brand.value = tf_new_country.value = ""
            cb = ft.Checkbox(label=bname, value=False)
            brand_cbs[bid] = cb
            brand_col.controls.append(cb)
            page.snack_bar = ft.SnackBar(
                content=ft.Text(f"브랜드 '{bname}' 추가됨"), open=True)
            page.update()

        add_row = ft.Row([
            ft.Text("노트 추가", size=12, weight=ft.FontWeight.BOLD),
            tf_new_note,
            ft.IconButton(ft.Icons.ADD_CIRCLE_OUTLINE, tooltip="노트 추가",
                          on_click=_do_add_note),
            ft.VerticalDivider(width=14),
            ft.Text("브랜드 추가", size=12, weight=ft.FontWeight.BOLD),
            tf_new_brand, tf_new_country,
            ft.IconButton(ft.Icons.ADD_CIRCLE_OUTLINE, tooltip="브랜드 추가",
                          on_click=_do_add_brand),
        ], spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER)

        filter_panel.controls = [
            ft.Container(
                ft.Row([
                    _filter_box("탑 노트",    top_col,    height=140),
                    _filter_box("미들 노트",  mid_col,    height=140),
                    _filter_box("베이스 노트", base_col,   height=140),
                    _filter_box("브랜드",     brand_col,  width=170, height=140),
                    _filter_box("평점",       rating_col, width=90,  height=140),
                    _filter_box("가격",       price_col,  width=110, height=140),
                    _filter_box("소지",       poss_col,   width=90,  height=140),
                    _filter_box("유형",       type_col,   width=100, height=140),
                ], scroll=ft.ScrollMode.AUTO,
                   vertical_alignment=ft.CrossAxisAlignment.START,
                   spacing=8),
                border=ft.Border.all(1, ft.Colors.BLUE_100),
                border_radius=8, padding=10,
            ),
            ft.Row([
                ft.ElevatedButton("필터 검색", on_click=lambda _: _do_search()),
                ft.TextButton("초기화", on_click=_reset_filters),
            ]),
        ]

        # ── 결과 영역 ───────────────────────────────────────
        result_count = ft.Text("", size=12, color=ft.Colors.GREY_600)  # 검색 결과 건수 표시
        result_col   = ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO, expand=True)

        def _show_detail(row):  # [UC 3.1.1 나~마 / UC 3.1.2 나 / UC 3.1.3 바]
            """향수 상세 정보 다이얼로그를 열다.
            이미지, 노트 구성, 평가 내역을 함께 출력한다."""
            reviews = self._svc.get_reviews(int(row.perfume_id))
            import os as _os, base64 as _b64

            # DB에서 이미지 경로 가져오기 (pd.NA이면 None으로 변환)
            path = row.imagery_path if _pd.notna(row.imagery_path) else None
            img_ctrl: ft.Control
            if path and _os.path.isfile(path):
                try:
                    # 파일 확장자로 MIME 타입 결정
                    ext  = path.rsplit(".", 1)[-1].lower()
                    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg",
                            "png": "image/png",  "gif": "image/gif",
                            "webp": "image/webp"}.get(ext, "image/png")
                    # 이미지 파일을 base64로 인코딩하여 data URI 형식으로 Flet에 전달
                    with open(path, "rb") as f:
                        data = _b64.b64encode(f.read()).decode()
                    img_ctrl = ft.Image(src=f"data:{mime};base64,{data}",
                                        width=220, height=220,
                                        fit="contain", border_radius=8)
                except Exception as _e:
                    # 이미지 로드 실패 시 오류 메시지 표시
                    img_ctrl = ft.Container(
                        ft.Text(str(_e), color=ft.Colors.RED_300, size=10,
                                text_align=ft.TextAlign.CENTER),
                        width=220, height=100, alignment=ft.Alignment(0, 0),
                    )
            else:
                # 경로가 없거나 파일이 존재하지 않는 경우 대체 텍스트 표시
                label = "이미지 없음" if not path else f"파일 없음:\n{path}"
                img_ctrl = ft.Container(
                    ft.Text(label, color=ft.Colors.GREY_400, italic=True, size=11,
                            text_align=ft.TextAlign.CENTER),
                    width=220, height=100,
                    alignment=ft.Alignment(0, 0),
                    border=ft.Border.all(1, ft.Colors.GREY_200),
                    border_radius=8,
                )

            review_rows = [ft.Text("평가 내역", weight=ft.FontWeight.BOLD)]
            for rv in reviews.itertuples(index=False):
                review_rows.append(
                    ft.Text(f"  [{rv.author}] ★{rv.rating}/10  {_v(rv.comment)}", size=12)
                )
            if reviews.empty:
                review_rows.append(
                    ft.Text("  등록된 평가 없음", color=ft.Colors.GREY_400, size=12))

            top_n  = row.top_notes  if isinstance(row.top_notes,  list) else []
            mid_n  = row.mid_notes  if isinstance(row.mid_notes,  list) else []
            base_n = row.base_notes if isinstance(row.base_notes, list) else []

            detail_dlg = ft.AlertDialog(
                title=ft.Text(row.name, size=16, weight=ft.FontWeight.BOLD),
                content=ft.Container(
                    ft.Row([
                        img_ctrl,
                        ft.VerticalDivider(width=16),
                        ft.Column([
                            ft.Text(f"브랜드: {_v(row.brand_name, '-')}"),
                            ft.Text(f"유형: {_v(row.type, '-')}  |  성별: {_v(row.gender, '-')}"),
                            ft.Text(f"가격: {int(row.price):,}원" if _pd.notna(row.price) and row.price else "가격: -"),
                            ft.Text(f"소지: {row.possession_type}"),
                            ft.Divider(height=8),
                            ft.Text("노트 구성", weight=ft.FontWeight.BOLD),
                            ft.Text(f"  Top:  {', '.join(top_n)  or '-'}", size=12),
                            ft.Text(f"  Mid:  {', '.join(mid_n)  or '-'}", size=12),
                            ft.Text(f"  Base: {', '.join(base_n) or '-'}", size=12),
                            ft.Divider(height=8),
                            *review_rows,
                        ], spacing=4, scroll=ft.ScrollMode.AUTO, expand=True),
                    ], vertical_alignment=ft.CrossAxisAlignment.START, spacing=0),
                    width=580, height=340,
                ),
                actions=[
                    ft.TextButton("닫기", on_click=lambda _: _close_dlg(page, detail_dlg))
                ],
            )
            _open_dlg(page, detail_dlg)

        def _build_row(row) -> ft.Control:  # [UC 3.1.1 가]
            """향수 목록의 단일 행(row)을 Flet 컨트롤로 생성한다.
            우클릭 컨텍스트 메뉴(수정/삭제)와 노트 요약 정보를 포함한다."""
            reviews = self._svc.get_reviews(int(row.perfume_id))
            # 평가가 있으면 평균 평점 계산, 없으면 '-' 표시
            avg  = f"★{reviews['rating'].mean():.1f}" if not reviews.empty else "★-"
            top_n  = row.top_notes  if isinstance(row.top_notes,  list) else []
            mid_n  = row.mid_notes  if isinstance(row.mid_notes,  list) else []
            base_n = row.base_notes if isinstance(row.base_notes, list) else []
            top  = ", ".join(top_n[:3])  + ("…" if len(top_n)  > 3 else "")
            mid  = ", ".join(mid_n[:3])  + ("…" if len(mid_n)  > 3 else "")
            base = ", ".join(base_n[:3]) + ("…" if len(base_n) > 3 else "")

            main_row = ft.Row([
                _cell(row.perfume_id, 35),
                ft.Container(
                    ft.TextButton(
                        row.name,
                        on_click=lambda _, cp=row: _show_detail(cp),
                        style=ft.ButtonStyle(padding=ft.Padding(0, 0, 0, 0)),
                    ),
                    width=170,
                ),
                _cell(_v(row.brand_name, "-"), 120),
                _cell(_v(row.type, "-"), 60),
                _cell(_v(row.gender, "-"), 60),
                _cell(f"{int(row.price):,}원" if _pd.notna(row.price) and row.price else "-", 90),
                _cell(row.possession_type, 55),
                _cell(avg, 55),
            ], spacing=0)

            note_row = ft.Row([
                ft.Container(width=35),
                ft.Text(
                    f"T: {top or '-'}  /  M: {mid or '-'}  /  B: {base or '-'}",
                    size=11, color=ft.Colors.GREY_600,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ], spacing=0)

            ctx_menu = ft.PopupMenuButton(
                content=ft.Column([main_row, note_row], spacing=1),
                items=[
                    ft.PopupMenuItem(
                        content="수정",
                        icon=ft.Icons.EDIT,
                        on_click=lambda _, cp=row: self._edit_dialog(page, cp, _do_search),
                    ),
                    ft.PopupMenuItem(
                        content="삭제",
                        icon=ft.Icons.DELETE,
                        on_click=lambda _, cp=row: self._delete_dialog(page, cp, _do_search),
                    ),
                ],
            )
            return ft.Column([ctx_menu, ft.Divider(height=1)], spacing=0)

        def _do_search(_=None):  # [UC 3.1.1 가 / UC 3.1.2 가 / UC 3.1.3 가]
            """검색 실행 함수. 키워드/필터 조건에 따라 적절한 서비스 메서드를 호출한다.
            - 키워드만 있으면: LIKE 검색 [UC 3.1.2]
            - 필터만 있으면: 복합 조건 검색 [UC 3.1.3]
            - 둘 다 있으면: 복합 검색 후 결과를 키워드로 추가 필터링
            - 아무것도 없으면: 전체 목록 조회 [UC 3.1.1]"""
            keyword   = tf_search.value.strip()
            # 각 필터에서 체크된 항목의 키 목록 수집
            top_ids   = [k for k, cb in note_top.items()   if cb.value]
            mid_ids   = [k for k, cb in note_mid.items()   if cb.value]
            base_ids  = [k for k, cb in note_base.items()  if cb.value]
            b_ids     = [k for k, cb in brand_cbs.items()  if cb.value]
            r_vals    = [k for k, cb in rating_cbs.items() if cb.value]
            pv_vals   = [k for k, cb in price_cbs.items()  if cb.value]
            poss_vals = [k for k, cb in poss_cbs.items()   if cb.value]
            type_vals = [k for k, cb in type_cbs.items()   if cb.value]

            has_filter = any([top_ids, mid_ids, base_ids, b_ids,
                              r_vals, pv_vals, poss_vals, type_vals])

            if keyword and not has_filter:
                # 이름 LIKE 검색
                items = self._svc.search_by_name(keyword)
            elif has_filter:
                # 복합 조건 검색 — 평점은 최솟값, 가격은 최댓값을 기준으로 적용
                items = self._svc.search_complex(
                    top_ids, mid_ids, base_ids, b_ids, poss_vals, type_vals,
                    min(r_vals)  if r_vals  else None,
                    max(pv_vals) * 10000 if pv_vals else None,  # 만원 단위를 원 단위로 변환
                )
                if keyword:
                    # 복합 검색 결과에 키워드 필터 추가 적용
                    items = items[items['name'].str.contains(keyword, case=False, na=False)]
            else:
                # 조건 없음: 전체 목록 반환
                items = self._svc.get_all_with_brand()

            result_col.controls.clear()
            result_count.value = f"검색 결과: {len(items)}건  (우클릭→수정/삭제)"
            if items.empty:
                result_col.controls.append(
                    ft.Text("결과가 없습니다.", color=ft.Colors.GREY_500,
                            italic=True, size=13)
                )
            else:
                result_col.controls.append(
                    ft.Row([
                        _cell("ID", 35), _cell("향수명", 170),
                        _cell("브랜드", 130), _cell("유형", 65),
                        _cell("성별", 65), _cell("가격", 90),
                        _cell("소지", 55), _cell("평점", 50),
                    ], spacing=0)
                )
                for row in items.itertuples(index=False):
                    result_col.controls.append(_build_row(row))
            page.update()

        _do_search()  # 앱 시작 시 전체 목록을 즉시 로드

        # ── 하단 추가 버튼 ──────────────────────────────────
        add_btn = ft.ElevatedButton(
            "+ 향수 추가",
            icon=ft.Icons.ADD,
            height=34,
            on_click=lambda _: self._add_dialog(page, _do_search),
            style=ft.ButtonStyle(padding=ft.Padding(12, 0, 12, 0)),
        )

        return ft.Column([
            ft.Row([tf_search, search_btn, filter_btn], spacing=4),
            filter_panel,
            ft.Divider(height=6),
            result_count,
            ft.Container(result_col, expand=True,
                         border=ft.Border.all(1, ft.Colors.GREY_200),
                         border_radius=6, padding=6),
            ft.Row([ft.Container(expand=True), add_btn]),
        ], expand=True, spacing=6)
