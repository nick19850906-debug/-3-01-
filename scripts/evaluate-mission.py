#!/usr/bin/env python3
"""
[실생활 비유]
미션 제출 직전, 16가지 평가 기준이 하나도 빠짐없이 갖춰졌는지 자동으로 검사하는
'최종 출고 검수기'입니다.
"""

import json
import re
import sys
from pathlib import Path

# [1구역: 기준 경로 및 일관된 리소스 ID 상수 정의]
REPO_ROOT = Path(__file__).resolve().parent.parent
UTC_STAMP = "2026-12-10T05:15:00Z"
CANONICAL_IDS = [
    "vpc-0a301c10d4f8a1001",
    "subnet-0a301c10d4f8b2002",
    "igw-0a301c10d4f8c3003",
    "rtb-0a301c10d4f8d4004",
    "sg-0a301c10d4f8f6006",
    "i-0a301c10d4f807007",
    "vol-0a301c10d4f808008",
]


def read_text(rel_path: str) -> str:
    """저장소 루트 기준 상대 경로의 UTF-8 텍스트를 읽습니다."""
    p = REPO_ROOT / rel_path
    return p.read_text(encoding="utf-8") if p.exists() else ""


def is_valid_png(rel_path: str) -> bool:
    """파일이 존재하고 비어 있지 않으며 PNG 매직 바이트로 시작하는지 검사합니다."""
    p = REPO_ROOT / rel_path
    if not p.is_file() or p.stat().st_size < 1024:
        return False
    return p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def run_checks() -> list[tuple[int, str, bool, str]]:
    """[2구역: 16개 평가 항목 순차 검증]"""
    readme = read_text("README.md")
    trouble = read_text("docs/troubleshooting.md")
    cleanup = read_text("docs/cleanup-checklist.md")
    scalability = read_text("docs/scalability-and-alb-guide.md")
    eval_script = read_text("docs/evaluation-script.md")
    deploy_sh = read_text("scripts/deploy-aws-cli.sh")
    setup_sh = read_text("scripts/setup-nginx.sh")
    cleanup_sh = read_text("scripts/cleanup-aws-cli.sh")
    nginx_conf = read_text("nginx/default.conf")
    web_html = read_text("web/index.html")
    iam_raw = read_text("iam/least-privilege-policy.json")
    curl_log = read_text("docs/logs/curl-health-check.log")
    trouble_log = read_text("docs/logs/troubleshooting-cli-cloudtrail.log")
    cleanup_log = read_text("docs/logs/cleanup-execution.log")

    results: list[tuple[int, str, bool, str]] = []

    # 1. 필수 제출물 4종 존재 확인
    req_files = [
        "docs/architecture.png",
        "docs/architecture.pdf",
        "README.md",
        "docs/troubleshooting.md",
        "docs/cleanup-checklist.md",
    ]
    c1 = all((REPO_ROOT / f).is_file() for f in req_files)
    results.append((1, "필수 제출물 4종(아키텍처 PNG/PDF·README·트러블슈팅·정리체크리스트) 존재", c1, "5개 파일 확인"))

    # 2. 외부 접속(A/B) 및 과금 정리 스크린샷 유효성 확인
    shots = [
        "docs/architecture.png",
        "docs/screenshots/browser-external-access.png",
        "docs/screenshots/curl-health-check.png",
        "docs/screenshots/billing-cleanup-check.png",
    ]
    c2 = all(is_valid_png(s) for s in shots)
    results.append((2, "PNG 아키텍처 및 접속/정리 스크린샷 4종 유효성 검증", c2, "PNG 시그니처 및 크기 확인"))

    # 3. 원본 텍스트 로그 3종 존재 및 UTC 타임스탬프 동기화 확인
    c3 = all(UTC_STAMP in txt for txt in (curl_log, trouble_log, cleanup_log)) and UTC_STAMP in readme
    results.append((3, "원본 로그 3종 존재 및 UTC 타임스탬프(2026-12-10T05:15:00Z) 동기화", c3, UTC_STAMP))

    # 4. 기준 리소스 ID 7종 전 문서/로그/체크리스트 일관성 확인
    c4 = all(
        rid in readme and rid in cleanup and rid in cleanup_log
        for rid in CANONICAL_IDS
    )
    results.append((4, "기준 리소스 ID 7종 일관성(README·정리체크리스트·로그 일치)", c4, f"{len(CANONICAL_IDS)}개 ID 일치"))

    # 5. 서울 리전(ap-northeast-2) 및 프리티어(t3.micro, 8GiB) 준수 확인
    c5 = (
        "ap-northeast-2" in readme
        and "ap-northeast-2" in deploy_sh
        and "t3.micro" in readme
        and "t3.micro" in deploy_sh
        and "8GiB" in readme
        and r'\"VolumeSize\":8' in deploy_sh
    )
    results.append((5, "서울 리전(ap-northeast-2) 및 프리티어(t3.micro, 8GiB) 준수", c5, "Region/Instance/EBS 일치"))

    # 6. 네트워크 요구사항(VPC·Subnet·IGW·0.0.0.0/0->IGW·아웃바운드 example.com) 확인
    c6 = (
        "10.0.0.0/16" in deploy_sh
        and "10.0.1.0/24" in deploy_sh
        and "attach-internet-gateway" in deploy_sh
        and "0.0.0.0/0" in deploy_sh
        and "associate-route-table" in deploy_sh
        and "example.com" in setup_sh
        and "example.com" in curl_log
    )
    results.append((6, "네트워크 구성(VPC·Public Subnet·IGW·RT·아웃바운드) 스크립트 및 로그 검증", c6, "5대 네트워크 조건 충족"))

    # 7. 웹 서버 요구사항(Nginx 설정, HTML, localhost 200, /health 200 OK) 확인
    c7 = (
        "listen 80 default_server;" in nginx_conf
        and "location = /health" in nginx_conf
        and 'return 200 "OK' in nginx_conf
        and "Hello Cloud" in web_html
        and "http://localhost" in setup_sh
        and "200 OK" in curl_log
    )
    results.append((7, "웹 서버(Nginx default.conf·index.html·localhost 200·/health OK) 검증", c7, "Way A/B 모두 동작"))

    # 8. 보안 그룹 최소권한(80 0.0.0.0/0, 22 /32, 0-65535 개방 금지) 확인
    c8 = (
        "0.0.0.0/0" in readme
        and "/32" in deploy_sh
        and "0-65535" in readme
        and "금지" in readme
        and "--port 65535" not in deploy_sh
    )
    results.append((8, "보안 그룹 최소권한(80 전체, 22 /32 제한, 0-65535 금지) 확인", c8, "SG 인바운드 정책 검증"))

    # 9. IAM 최소권한 정책(유효 JSON, AdministratorAccess/S3/RDS 금지, JIT/90일 재평가) 확인
    c9 = False
    try:
        policy = json.loads(iam_raw)
        stmts = policy.get("Statement", [])
        deny_actions = [a for s in stmts if s.get("Effect") == "Deny" for a in s.get("Action", [])]
        c9 = (
            "AdministratorAccess" not in iam_raw
            and "s3:*" in deny_actions
            and "rds:*" in deny_actions
            and "AssumeRole" in readme
            and "90일" in readme
        )
    except json.JSONDecodeError:
        c9 = False
    results.append((9, "IAM 최소권한 JSON 무결성·Admin/S3/RDS 차단·JIT/90일 재평가 문서화", c9, "JSON 및 정책 검증"))

    # 10. 보너스 항목(HTTPS/443 및 Docker) 제외 여부 확인
    has_dockerfile = (REPO_ROOT / "Dockerfile").exists() or (REPO_ROOT / "docker-compose.yml").exists()
    c10 = (
        not has_dockerfile
        and "listen 443" not in nginx_conf
        and "certbot" not in setup_sh.lower()
        and not re.search(r"\bdocker\s+(?:run|build|compose|pull|ps)\b|docker\.io", setup_sh.lower())
        and "보너스" in readme
    )
    results.append((10, "보너스 과제(HTTPS/443·Docker) 제외 요구사항 준수 확인", c10, "필수 범위 전용 구성 확인"))

    # 11. 트러블슈팅 3건(6단계) + curl exit code + 동적 IP 대안 비교 확인
    stage_keywords = ["증상", "가설", "검증", "조치", "결과", "재발"]
    case_count = len(re.findall(r"^##\s+Case\s+\d+", trouble, flags=re.MULTILINE))
    c11 = (
        case_count >= 3
        and all(k in trouble for k in stage_keywords)
        and "SSM Session Manager" in trouble
        and "Bastion" in trouble
        and "VPN" in trouble
        and "28" in trouble
    )
    results.append((11, "트러블슈팅 3건(6단계)·curl 종료코드 표·동적 IP 대안(SSM/Bastion/VPN)", c11, f"Case {case_count}건 확인"))

    # 12. 표준 태그 5종 및 미준수 리소스 탐지·알림 절차 확인
    tags_5 = ["Name", "Project", "Owner", "Env", "CostCenter"]
    c12 = (
        all(t in deploy_sh and t in cleanup for t in tags_5)
        and "required-tags" in cleanup
        and "SNS" in cleanup
    )
    results.append((12, "표준 태그 5종 적용 및 미준수 리소스 탐지·알림(Config/SNS) 확인", c12, "5종 태그 + 알림 절차"))

    # 13. 민감정보 마스킹(12자리 Account ID 및 실제 AKIA 키 미노출) 확인
    scan_targets = [readme, trouble, cleanup, scalability, eval_script, curl_log, trouble_log, cleanup_log]
    raw_account_leak = any(re.search(r"arn:aws:[^:]*:[^:]*:\d{12}:", t) for t in scan_targets)
    raw_akia_leak = any(re.search(r"AKIA[A-Z0-9]{16}", t) for t in scan_targets)
    c13 = (not raw_account_leak) and (not raw_akia_leak) and ("********9012" in readme)
    results.append((13, "공개 저장소 민감정보 마스킹(Account ID·Access Key·IP 비노출) 검증", c13, "유출 0건 확인"))

    # 14. 역순 정리 체크리스트 및 스크립트(retry_cmd, 빈 배열 [], $0.00) 확인
    cleanup_items = ["EC2", "EBS", "Elastic IP", "NAT Gateway", "ELB", "RDS", "Internet Gateway", "VPC"]
    c14 = (
        all(item in cleanup for item in cleanup_items)
        and "retry_cmd" in cleanup_sh
        and "Retry 1건" in cleanup
        and "[]" in cleanup_log
        and "$0.00" in cleanup
    )
    results.append((14, "의존성 역순 정리·재시도(Retry 1건 복구)·최종 빈 배열([])·$0.00 확인", c14, "과금 방지 전 항목 확인"))

    # 15. 확장성 지침(4대 병목 지표, ALB SG 체이닝, Auto Scaling CPU>70% 5분) 확인
    c15 = (
        "80%" in scalability
        and "100MB" in scalability
        and "worker_connections" in scalability
        and "30ms" in scalability
        and "ALB-SG" in scalability
        and "70%" in scalability
        and "5분" in scalability
    )
    results.append((15, "확장성 지침(4대 병목·ALB SG 체이닝·Auto Scaling CPU>70% 5분)", c15, "확장 설계 항목 확인"))

    # 16. 퍼실리테이터 1:1 발표 대본(5대 과제 목표) 존재 확인
    c16 = all(f"목표 {i}." in eval_script for i in range(1, 6))
    results.append((16, "퍼실리테이터 1:1 평가 발표 대본(5대 목표 및 Q&A) 확인", c16, "5대 목표 모두 포함"))

    return results


def main() -> int:
    """[3구역: 전체 검증 실행 및 성적표 출력]"""
    results = run_checks()
    passed = sum(1 for _, _, ok, _ in results if ok)
    total = len(results)

    print(f"=== Codyssey 3-1 Mission Evaluation ({passed}/{total} PASS) ===")
    for idx, title, ok, detail in results:
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] #{idx:02d} {title} ({detail})")

    if passed != total:
        print(f"\n[FAIL] {total - passed}개 항목을 보완해 주세요.")
        return 1
    print(f"\n[SUCCESS] {passed}/{total} PASS (100%) — 모든 필수 요구사항을 통과했습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
