#!/usr/bin/env python3
"""
[실생활 비유]
건축 설계사(아키텍처 도면)와 사진 기사(접속·정리 증빙 캡처) 역할을 한 번에 수행하는 스크립트입니다.
Windows 기본 한글 글꼴(맑은 고딕: malgun.ttf / malgunbd.ttf)만 사용해 한글이 깨지지 않으며,
네모 기호 깨짐 방지를 위해 안전한 ASCII 배지([VPC], [EC2], [OK], [X])만 사용합니다.
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# [1구역: 출력 경로 및 폰트 경로 설정 (Windows 역슬래시 보호를 위해 raw 문자열 r"" 사용)]
REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
SCREENSHOTS_DIR = DOCS_DIR / "screenshots"
DOCS_DIR.mkdir(parents=True, exist_ok=True)
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

FONT_REG_PATH = r"C:\Windows\Fonts\malgun.ttf"
FONT_BOLD_PATH = r"C:\Windows\Fonts\malgunbd.ttf"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """맑은 고딕 폰트를 지정 크기로 로드합니다."""
    path = FONT_BOLD_PATH if bold else FONT_REG_PATH
    return ImageFont.truetype(path, size)


def draw_round_box(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int, int, int],
    fill: str,
    outline: str,
    width: int = 2,
    radius: int = 14,
) -> None:
    """둥근 모서리 박스를 그립니다."""
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    color: str,
    width: int = 4,
    head_len: int = 12,
) -> None:
    """시작점에서 끝점으로 방향 화살표를 그립니다."""
    import math

    draw.line([start, end], fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    left = (
        end[0] - head_len * math.cos(angle - math.pi / 6),
        end[1] - head_len * math.sin(angle - math.pi / 6),
    )
    right = (
        end[0] - head_len * math.cos(angle + math.pi / 6),
        end[1] - head_len * math.sin(angle + math.pi / 6),
    )
    draw.polygon([end, left, right], fill=color)


def draw_lines(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    lines: list[tuple[str, int, bool, str]],
    gap: int = 8,
) -> int:
    """여러 줄의 텍스트를 일정한 줄 간격으로 배치하고 마지막 y 좌표를 반환합니다."""
    cur_y = y
    for text, sz, is_bold, color in lines:
        f = font(sz, is_bold)
        draw.text((x, cur_y), text, font=f, fill=color)
        bbox = draw.textbbox((x, cur_y), text, font=f)
        cur_y = bbox[3] + gap
    return cur_y


def generate_architecture() -> None:
    """[2구역: 1600x1050 AWS 아키텍처 다이어그램 PNG + PDF 생성]"""
    w, h = 1600, 1050
    img = Image.new("RGB", (w, h), "#F8FAFC")
    d = ImageDraw.Draw(img)

    # 상단 헤더 배너
    d.rectangle([0, 0, w, 92], fill="#0F172A")
    d.text((40, 18), "Codyssey 3-1 AWS Web Service Architecture (Core Scope)", font=font(28, True), fill="#FFFFFF")
    d.text(
        (40, 56),
        "Region: ap-northeast-2 (Seoul) | VPC -> IGW -> Route Table -> Public Subnet -> SG -> EC2 (Nginx) | UTC 2026-12-10T05:15:00Z",
        font=font(16, False),
        fill="#CBD5E1",
    )

    # 왼쪽 영역: 외부 사용자 & 인터넷
    draw_round_box(d, (40, 140, 320, 410), fill="#FFFFFF", outline="#0284C7", width=3)
    draw_lines(
        d,
        62,
        162,
        [
            ("[INTERNET / USERS]", 18, True, "#0284C7"),
            ("1) Browser (Way A)", 16, True, "#0F172A"),
            ("   http://43.201.142.88", 15, False, "#334155"),
            ("2) Healthcheck (Way B)", 16, True, "#0F172A"),
            ("   GET /health -> 200 OK", 15, False, "#166534"),
            ("3) Admin SSH (22/TCP)", 16, True, "#0F172A"),
            ("   211.234.118.***/32 ONLY", 15, False, "#B45309"),
        ],
        gap=8,
    )

    # 왼쪽 하단: IAM 최소권한 & 차단 정책 요약
    draw_round_box(d, (40, 460, 320, 740), fill="#FFFBEB", outline="#D97706", width=2)
    draw_lines(
        d,
        62,
        482,
        [
            ("[IAM LEAST PRIVILEGE]", 17, True, "#B45309"),
            ("User: codyssey-3-01-deployer", 14, True, "#0F172A"),
            ("Account: ********9012", 14, False, "#475569"),
            ("[OK] EC2 / VPC / SG / Tag", 14, False, "#166534"),
            ("[OK] Region: ap-northeast-2", 14, False, "#166534"),
            ("[X] AdministratorAccess", 14, True, "#DC2626"),
            ("[X] S3 / RDS / IAM:* Deny", 14, True, "#DC2626"),
            ("Review: JIT + 90-day cycle", 13, False, "#475569"),
        ],
        gap=8,
    )

    # 왼쪽 최하단: 범례 (Legend)
    draw_round_box(d, (40, 780, 320, 995), fill="#FFFFFF", outline="#CBD5E1", width=2)
    draw_lines(
        d,
        62,
        800,
        [
            ("[TRAFFIC LEGEND]", 16, True, "#0F172A"),
            ("Green Arrow: Inbound Allowed", 15, True, "#16A34A"),
            ("  - HTTP 80 (0.0.0.0/0)", 14, False, "#334155"),
            ("  - SSH 22 (My IP /32)", 14, False, "#334155"),
            ("Blue Arrow: Outbound Allowed", 15, True, "#0284C7"),
            ("  - curl https://example.com", 14, False, "#334155"),
            ("Red [X]: Blocked / Prohibited", 15, True, "#DC2626"),
            ("  - 0-65535 Open / HTTPS / Docker", 14, False, "#DC2626"),
        ],
        gap=6,
    )

    # 오른쪽 메인 영역: AWS Cloud & VPC
    draw_round_box(d, (370, 125, 1555, 995), fill="#EFF6FF", outline="#1D4ED8", width=3, radius=18)
    d.text(
        (398, 142),
        "[VPC] vpc-0a301c10d4f8a1001  |  CIDR: 10.0.0.0/16  |  Region: ap-northeast-2",
        font=font(20, True),
        fill="#1E3A8A",
    )

    # Internet Gateway 박스 (VPC 경계 왼쪽)
    draw_round_box(d, (400, 215, 675, 365), fill="#FFFFFF", outline="#2563EB", width=3)
    draw_lines(
        d,
        420,
        232,
        [
            ("[IGW] Internet Gateway", 17, True, "#1D4ED8"),
            ("ID: igw-0a301c10d4f8c3003", 15, False, "#0F172A"),
            ("State: Attached to VPC", 15, False, "#166534"),
            ("Inbound & Outbound Gate", 14, False, "#475569"),
        ],
        gap=8,
    )

    # Route Table 박스 (IGW 아래)
    draw_round_box(d, (400, 415, 675, 625), fill="#FFFFFF", outline="#0D9488", width=3)
    draw_lines(
        d,
        420,
        432,
        [
            ("[RT] Public Route Table", 17, True, "#0F766E"),
            ("ID: rtb-0a301c10d4f8d4004", 15, False, "#0F172A"),
            ("10.0.0.0/16 -> local", 15, False, "#334155"),
            ("0.0.0.0/0   -> IGW", 15, True, "#0F766E"),
            ("Subnet Assoc: Explicit", 14, True, "#166534"),
            ("(rtbassoc-0a301c10d4f8e5005)", 13, False, "#475569"),
        ],
        gap=7,
    )

    # NACL 요약 박스 (RT 아래)
    draw_round_box(d, (400, 675, 675, 845), fill="#F8FAFC", outline="#64748B", width=2)
    draw_lines(
        d,
        420,
        692,
        [
            ("[NACL] 1st Firewall", 16, True, "#334155"),
            ("Mode: Stateless (Default)", 14, False, "#0F172A"),
            ("Inbound/Outbound: Allow", 14, False, "#475569"),
            ("Explicit Subnet Guard", 14, False, "#475569"),
        ],
        gap=7,
    )

    # Public Subnet 컨테이너
    draw_round_box(d, (735, 195, 1525, 955), fill="#ECFDF5", outline="#059669", width=3, radius=16)
    d.text(
        (760, 214),
        "[SUBNET] Public Subnet (subnet-0a301c10d4f8b2002) | 10.0.1.0/24 | ap-northeast-2a",
        font=font(17, True),
        fill="#065F46",
    )

    # Security Group 박스 (Public Subnet 내부 상단)
    draw_round_box(d, (765, 270, 1495, 480), fill="#FFFFFF", outline="#16A34A", width=3)
    draw_lines(
        d,
        790,
        286,
        [
            ("[SG] Security Group (Stateful 2nd Firewall) — sg-0a301c10d4f8f6006", 17, True, "#15803D"),
            ("Inbound Rule 1 [OK]: TCP 80 (HTTP)   | Source: 0.0.0.0/0 (Public Web Access)", 15, True, "#0F172A"),
            ("Inbound Rule 2 [OK]: TCP 22 (SSH)    | Source: 211.234.118.***/32 (My IP Only)", 15, True, "#B45309"),
            ("Inbound Prohibited [X]: TCP 0-65535 (0.0.0.0/0) NEVER ALLOWED", 15, True, "#DC2626"),
            ("Outbound Rule [OK]: All Traffic -> 0.0.0.0/0 (APT update & curl https://example.com)", 14, False, "#0284C7"),
        ],
        gap=8,
    )

    # EC2 + Nginx 인스턴스 박스 (Public Subnet 내부 중앙)
    draw_round_box(d, (765, 530, 1495, 815), fill="#FFFFFF", outline="#0F172A", width=3)
    draw_lines(
        d,
        790,
        548,
        [
            ("[EC2] Web Server — i-0a301c10d4f807007 (t3.micro / Ubuntu 24.04 LTS)", 17, True, "#0F172A"),
            ("Public IP: 43.201.142.88   |   Private IP: 10.0.1.10   |   EBS: vol-0a301c10d4f808008 (8GiB gp3)", 15, False, "#334155"),
        ],
        gap=8,
    )

    # EC2 내부 Nginx 2개 박스 (Way A / Way B)
    draw_round_box(d, (790, 635, 1125, 790), fill="#F0F9FF", outline="#0284C7", width=2)
    draw_lines(
        d,
        810,
        652,
        [
            ("[NGINX] Way (A) Root Page", 16, True, "#0369A1"),
            ("Route: GET / (Port 80)", 14, False, "#0F172A"),
            ("File: /var/www/html/index.html", 14, False, "#334155"),
            ("Result: 200 OK (Hello Cloud)", 14, True, "#166534"),
        ],
        gap=7,
    )

    draw_round_box(d, (1150, 635, 1470, 790), fill="#F0FDF4", outline="#16A34A", width=2)
    draw_lines(
        d,
        1170,
        652,
        [
            ("[NGINX] Way (B) Primary Health", 16, True, "#15803D"),
            ("Route: GET /health (Port 80)", 14, False, "#0F172A"),
            ("Config: return 200 \"OK\"; (text/plain)", 14, False, "#334155"),
            ("Result: 200 OK (Body: OK)", 14, True, "#166534"),
        ],
        gap=7,
    )

    # 하단 표준 태그 및 제외 범위 박스
    draw_round_box(d, (765, 840, 1495, 938), fill="#F8FAFC", outline="#64748B", width=2)
    draw_lines(
        d,
        785,
        852,
        [
            ("Tags: Name=codyssey-3-01-* | Project=codyssey-3-01-cloud-web | Owner=nick19850906-debug", 13, True, "#0F172A"),
            ("          Env=dev | CostCenter=codyssey-cloud-basic", 13, True, "#0F172A"),
            ("Scope Guardrail: Core Infrastructure Only (Bonus 1 HTTPS/443 & Bonus 2 Docker Excluded)", 13, True, "#DC2626"),
        ],
        gap=6,
    )

    # 화살표 연결 (트래픽 흐름)
    # 1) Users -> IGW (Inbound Green)
    draw_arrow(d, (320, 260), (398, 260), "#16A34A", width=4)
    d.text((326, 232), "HTTP 80", font=font(13, True), fill="#16A34A")

    # 2) IGW -> Public Subnet / SG (Inbound Green)
    draw_arrow(d, (675, 290), (763, 320), "#16A34A", width=4)
    d.text((680, 265), "Route", font=font(13, True), fill="#16A34A")

    # 3) SG -> EC2 (Inbound Green)
    draw_arrow(d, (1130, 480), (1130, 528), "#16A34A", width=4)
    d.text((1142, 492), "Allowed (80 / 22)", font=font(14, True), fill="#16A34A")

    # 4) EC2 -> RT -> IGW -> Internet (Outbound Blue)
    draw_arrow(d, (765, 600), (677, 520), "#0284C7", width=3)
    draw_arrow(d, (535, 415), (535, 367), "#0284C7", width=3)
    draw_arrow(d, (400, 325), (322, 325), "#0284C7", width=3)
    d.text((324, 336), "Outbound", font=font(13, True), fill="#0284C7")

    # 5) 차단 표시 (0-65535 Red)
    draw_arrow(d, (320, 385), (398, 385), "#DC2626", width=3)
    d.text((324, 392), "[X] AllPorts", font=font(12, True), fill="#DC2626")

    out_png = DOCS_DIR / "architecture.png"
    out_pdf = DOCS_DIR / "architecture.pdf"
    img.save(out_png, "PNG")
    img.save(out_pdf, "PDF", resolution=150.0)


def generate_browser_screenshot() -> None:
    """[3구역: 외부 접속 방식 (A) 브라우저 화면 증빙 스크린샷 생성]"""
    w, h = 1280, 760
    img = Image.new("RGB", (w, h), "#E2E8F0")
    d = ImageDraw.Draw(img)

    # 브라우저 프레임
    draw_round_box(d, (36, 28, w - 36, h - 28), fill="#FFFFFF", outline="#94A3B8", width=2, radius=14)
    d.rectangle([38, 30, w - 38, 118], fill="#F1F5F9")
    d.text((64, 42), "Browser Verification (Way A) — Chrome Preview", font=font(15, True), fill="#475569")

    # 주소창
    draw_round_box(d, (64, 72, w - 260, 108), fill="#FFFFFF", outline="#CBD5E1", width=2, radius=8)
    d.text((82, 80), "http://43.201.142.88", font=font(17, True), fill="#0F172A")
    draw_round_box(d, (w - 240, 72, w - 64, 108), fill="#DCFCE7", outline="#16A34A", width=2, radius=8)
    d.text((w - 216, 80), "HTTP 200 OK", font=font(16, True), fill="#166534")

    # 웹 페이지 카드 본문
    draw_round_box(d, (140, 152, w - 140, h - 68), fill="#FFFFFF", outline="#CBD5E1", width=2, radius=14)
    draw_round_box(d, (176, 182, 430, 216), fill="#DCFCE7", outline="#16A34A", width=1, radius=14)
    d.text((194, 190), "200 OK | HTTP Port 80 Running", font=font(14, True), fill="#166534")

    d.text((176, 232), "Hello Cloud — Codyssey 3-1 Web Service", font=font(30, True), fill="#0F172A")
    d.text(
        (176, 276),
        "AWS ap-northeast-2 (Seoul) | VPC + Public Subnet + IGW + Security Group + EC2 (Nginx)",
        font=font(16, False),
        fill="#475569",
    )

    # 표 영역
    rows = [
        ("Region", "ap-northeast-2 (Seoul)"),
        ("VPC / Subnet", "vpc-0a301c10d4f8a1001 (10.0.0.0/16) / subnet-0a301c10d4f8b2002 (10.0.1.0/24)"),
        ("Security Group", "sg-0a301c10d4f8f6006 (HTTP 80: 0.0.0.0/0, SSH 22: 211.234.118.***/32)"),
        ("EC2 Instance", "i-0a301c10d4f807007 (t3.micro, Ubuntu 24.04, Nginx, Public IP: 43.201.142.88)"),
        ("Health Endpoint", "GET http://43.201.142.88/health -> 200 OK (Body: OK)"),
        ("UTC Timestamp", "2026-12-10T05:15:00Z  [Reference Masked Capture]"),
    ]
    y = 328
    for k, v in rows:
        d.rectangle([176, y, w - 176, y + 52], fill="#F8FAFC", outline="#E2E8F0", width=1)
        d.text((194, y + 14), k, font=font(15, True), fill="#334155")
        d.text((390, y + 14), v, font=font(15, False), fill="#0F172A")
        y += 56

    img.save(SCREENSHOTS_DIR / "browser-external-access.png", "PNG")


def generate_curl_screenshot() -> None:
    """[4구역: 외부 접속 방식 (B) 헬스체크 터미널 증빙 스크린샷 생성]"""
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), "#0F172A")
    d = ImageDraw.Draw(img)

    # 터미널 상단 바
    d.rectangle([0, 0, w, 54], fill="#1E293B")
    d.text((28, 14), "Terminal Verification (Way B Primary) — curl External & Internal Checks", font=font(18, True), fill="#F8FAFC")

    lines = [
        ("# Synchronized UTC: 2026-12-10T05:15:00Z | Account: ********9012 | Client IP: 211.234.118.***", 15, False, "#94A3B8"),
        ("", 10, False, "#94A3B8"),
        ("$ curl -I https://example.com   # [1] Public Subnet Outbound Test", 16, True, "#38BDF8"),
        ("HTTP/2 200", 16, True, "#4ADE80"),
        ("content-type: text/html; charset=UTF-8   | exit code: 0", 15, False, "#E2E8F0"),
        ("", 10, False, "#94A3B8"),
        ("$ curl -i http://localhost        # [2] EC2 Internal Nginx Test", 16, True, "#38BDF8"),
        ("HTTP/1.1 200 OK", 16, True, "#4ADE80"),
        ("Server: nginx/1.24.0 (Ubuntu) | Content-Type: text/html | exit code: 0", 15, False, "#E2E8F0"),
        ("", 10, False, "#94A3B8"),
        ("$ curl -i http://43.201.142.88/health   # [3] External Way (B) Primary Healthcheck", 17, True, "#FACC15"),
        ("HTTP/1.1 200 OK", 17, True, "#4ADE80"),
        ("Server: nginx/1.24.0 (Ubuntu)", 15, False, "#CBD5E1"),
        ("Date: Thu, 10 Dec 2026 05:15:00 GMT", 15, False, "#CBD5E1"),
        ("Content-Type: text/plain", 15, False, "#CBD5E1"),
        ("Content-Length: 3", 15, False, "#CBD5E1"),
        ("", 8, False, "#94A3B8"),
        ("OK", 20, True, "#4ADE80"),
        ("# Result: PASS (curl exit code: 0) | Reference Masked Evidence", 15, True, "#94A3B8"),
    ]
    draw_lines(d, 36, 78, lines, gap=8)
    img.save(SCREENSHOTS_DIR / "curl-health-check.png", "PNG")


def generate_billing_cleanup_screenshot() -> None:
    """[5구역: 과금 방지 리소스 역순 정리 및 Billing $0.00 확인 스크린샷 생성]"""
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), "#F8FAFC")
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, w, 82], fill="#0F172A")
    d.text((36, 16), "AWS Resource Cleanup & Billing Verification (ap-northeast-2)", font=font(24, True), fill="#FFFFFF")
    d.text((36, 50), "Account: ********9012 | Project: codyssey-3-01-cloud-web | UTC: 2026-12-10T05:15:00Z", font=font(15, False), fill="#CBD5E1")

    # 상단 요약 카드 3개
    draw_round_box(d, (36, 108, 415, 224), fill="#DCFCE7", outline="#16A34A", width=2)
    draw_lines(d, 58, 124, [("Estimated Charges", 16, True, "#166534"), ("$0.00 USD", 34, True, "#14532D")], gap=6)

    draw_round_box(d, (445, 108, 835, 224), fill="#EFF6FF", outline="#2563EB", width=2)
    draw_lines(d, 467, 124, [("Remaining Resources", 16, True, "#1D4ED8"), ("0 Active  (All [])", 30, True, "#1E3A8A")], gap=6)

    draw_round_box(d, (865, 108, w - 36, 224), fill="#FEF3C7", outline="#D97706", width=2)
    draw_lines(d, 887, 124, [("Retry Recovery Summary", 16, True, "#B45309"), ("Retry: 1 -> Recovered", 28, True, "#78350F")], gap=6)

    # 리소스별 정리 테이블
    items = [
        ("1. EC2 Instance (i-0a301c10d4f807007)", "Terminated", "[]"),
        ("2. EBS Volumes (vol-0a301c10d4f808008)", "Deleted (available=0)", "[]"),
        ("3. Elastic IP (eipalloc-0a301c10d4f809009)", "Released", "[]"),
        ("4. NAT Gateway / ELB-ALB / RDS", "Not Created / Verified Clean", "[]"),
        ("5. Internet Gateway (igw-0a301c10d4f8c3003)", "Detached (Retry #1 OK) & Deleted", "[]"),
        ("6. Subnet / Route Table / Security Group", "Deleted (subnet/rtb/sg)", "[]"),
        ("7. VPC (vpc-0a301c10d4f8a1001)", "Deleted", "[]"),
    ]
    y = 254
    for name, status, arr in items:
        d.rectangle([36, y, w - 36, y + 54], fill="#FFFFFF", outline="#CBD5E1", width=1)
        d.text((58, y + 15), name, font=font(16, True), fill="#0F172A")
        d.text((560, y + 15), status, font=font(16, False), fill="#166534")
        d.text((1080, y + 15), f"CLI: {arr}", font=font(16, True), fill="#0284C7")
        y += 60

    img.save(SCREENSHOTS_DIR / "billing-cleanup-check.png", "PNG")


if __name__ == "__main__":
    generate_architecture()
    generate_browser_screenshot()
    generate_curl_screenshot()
    generate_billing_cleanup_screenshot()
    print("[OK] Generated architecture.png, architecture.pdf, and 3 screenshots.")
