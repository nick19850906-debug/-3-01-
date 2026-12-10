#!/usr/bin/env bash
# ==============================================================================
# EC2 내부 Nginx 웹 서버 설치 및 내/외부 검증 스크립트 (보너스 HTTPS/Docker 제외)
#
# [실생활 비유]
# 새로 지은 가게 건물(EC2) 안으로 들어가서:
# 1) 바깥 도로로 전화가 잘 터지는지(아웃바운드 curl https://example.com) 확인하고,
# 2) 점원(Nginx)을 채용(설치)한 뒤 안내 화면(index.html)과 창구 규칙(default.conf)을 배치하고,
# 3) 가게 안(localhost)에서 정상 응답(200 OK)이 나오는지 최종 리허설하는 스크립트입니다.
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=== [1구역] Public Subnet 아웃바운드 인터넷 통신 확인 ==="
# -f: HTTP 오류 시 실패 종료 / -s: 진행바 숨김 / -S: 오류만 출력 / -I: 헤더만 조회(HEAD)
curl -fsSI https://example.com | head -n 5

echo "=== [2구역] Nginx 설치 및 서비스 자동 시작 등록 ==="
sudo apt-get update -y
sudo apt-get install -y nginx
# --now: 부팅 시 자동 실행(enable)과 지금 당장 실행(start)을 동시에 처리
sudo systemctl enable --now nginx

echo "=== [3구역] 정적 페이지(web/index.html) 및 Nginx 설정(nginx/default.conf) 반영 ==="
sudo cp "${REPO_ROOT}/web/index.html" /var/www/html/index.html
sudo cp "${REPO_ROOT}/nginx/default.conf" /etc/nginx/sites-available/default

# nginx -t: 설정 파일에 오타나 문법 오류가 없는지 적용 전에 미리 문법 검사
sudo nginx -t
sudo systemctl reload nginx

echo "=== [4구역] EC2 내부 검증 (localhost 200 OK 및 /health 200 OK 확인) ==="
# -o /dev/null: 본문 버림 / -w "%{http_code}": HTTP 상태코드 숫자만 출력
ROOT_CODE=$(curl -fsS -o /dev/null -w "%{http_code}" http://localhost)
HEALTH_BODY=$(curl -fsS http://localhost/health)
echo "http://localhost -> HTTP ${ROOT_CODE}"
echo "http://localhost/health -> ${HEALTH_BODY}"

if [[ "${ROOT_CODE}" != "200" ]] || [[ "${HEALTH_BODY}" != "OK" ]]; then
  echo "[ERROR] 내부 웹 서버 검증 실패 (ROOT_CODE=${ROOT_CODE}, HEALTH_BODY=${HEALTH_BODY})" >&2
  exit 1
fi

echo "[PASS] EC2 내부 웹 서버 검증 완료!"
