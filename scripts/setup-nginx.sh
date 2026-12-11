#!/usr/bin/env bash
# ==============================================================================
# EC2 내부 Nginx 설치 및 웹 화면 적용 스크립트
#
# [실생활 비유]
# 서버(EC2)에 점원(Nginx)을 설치하고, 안내 간판(index.html)과 창구 규칙(default.conf)을
# 복사한 뒤 정상 동작(200 OK)하는지 확인합니다.
# ==============================================================================

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# [1구역: Nginx 설치 및 실행]
sudo apt-get update -y
sudo apt-get install -y nginx
sudo systemctl enable --now nginx

# [2구역: 내 웹 페이지와 설정 파일 복사]
sudo cp "${REPO_ROOT}/web/index.html" /var/www/html/index.html
sudo cp "${REPO_ROOT}/nginx/default.conf" /etc/nginx/sites-available/default
sudo nginx -t
sudo systemctl reload nginx

# [3구역: 정상 응답 확인]
echo "웹 화면 상태코드: $(curl -s -o /dev/null -w '%{http_code}' http://localhost)"
echo "헬스체크 응답:    $(curl -s http://localhost/health)"
