#!/usr/bin/env python3
"""
[실생활 비유]
AWS에 카드를 등록하거나 결제하지 않고도, 내 컴퓨터 안에서
'작은 가게(웹 서버)'를 10초 만에 열어 테스트해 보는 0원 미리보기 서버입니다.

실행 방법 (Windows CMD):
  1단계: cd C:\\Users\\domod\\.gemini\\antigravity\\scratch\\-3-01-
  2단계: python scripts/local-preview.py

확인 주소:
  - 브라우저: http://localhost:8080/
  - 헬스체크: http://localhost:8080/health  (응답: OK)
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import sys

# [1구역: 웹 페이지(index.html) 위치와 포트 번호 설정]
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
INDEX_FILE = Path(__file__).resolve().parent.parent / "web" / "index.html"


# [2구역: 손님 요청('/' 또는 '/health')에 응답하는 점원 규칙]
class SimpleWebHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        # 1) /health 요청 -> 상태코드 200과 글자 "OK" 반환 (Nginx와 동일)
        if self.path == "/health":
            body = b"OK\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        # 2) / 또는 /index.html 요청 -> web/index.html 화면 반환
        if self.path in ("/", "/index.html"):
            if not INDEX_FILE.is_file():
                self.send_error(404, "web/index.html file not found")
                return
            body = INDEX_FILE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        # 3) 그 외 없는 주소 -> 404 안내
        self.send_error(404, "Page not found")


# [3구역: 서버 시작 (종료하려면 Ctrl + C)]
def main() -> None:
    server = HTTPServer(("127.0.0.1", PORT), SimpleWebHandler)
    print(f"[시작] 과금 0원 로컬 웹 서버 실행 중!")
    print(f"  - 웹 페이지 : http://localhost:{PORT}/")
    print(f"  - 헬스체크  : http://localhost:{PORT}/health")
    print("  - 종료 방법 : 키보드에서 Ctrl + C 누르기")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[종료] 로컬 웹 서버를 안전하게 껐습니다.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
