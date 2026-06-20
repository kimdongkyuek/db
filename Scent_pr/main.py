# ============================================================
# main.py — 애플리케이션 진입점
# Flet 프레임워크를 사용하여 데스크톱 GUI 앱을 실행한다.
# ============================================================

import sys, os
# 프로젝트 루트를 모듈 탐색 경로에 추가 (상대 임포트 허용)
sys.path.insert(0, os.path.dirname(__file__))

import flet as ft
from contorller.app_controller import AppController


def main(page: ft.Page) -> None:
    """Flet이 호출하는 메인 함수 — 페이지 설정 후 UI를 구성한다."""

    # 창 제목 설정
    page.title = "My Scent Archive"

    # 초기 창 크기 설정 (픽셀 단위)
    page.window_width  = 980
    page.window_height = 720

    # 페이지 전체 여백
    page.padding = 16

    # 컨트롤러 인스턴스 생성 (서비스/레포지토리 초기화 포함)
    ctrl = AppController()

    # 페이지에 헤더와 메인 UI 추가
    page.add(
        ft.Text("My Scent Archive", size=22, weight=ft.FontWeight.BOLD),  # 앱 제목
        ft.Text("20230138 김동혁 | 데이터베이스 Term Project",
                size=12, color=ft.Colors.GREY_600),                        # 부제목
        ft.Divider(height=6),                                              # 구분선
        ctrl.build_main(page),                                             # 메인 컨텐츠
    )


# Flet 앱 실행 — target에 main 함수를 전달
ft.app(target=main)
