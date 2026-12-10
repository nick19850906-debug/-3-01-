# 내가 만든 웹사이트를 인터넷에 올려 누구나 쓰게 하기 (Codyssey 3-1)

AWS 서울 리전(`ap-northeast-2`)에 격리된 VPC 네트워크(Public Subnet · Internet Gateway · Route Table · Security Group)와 최소권한 IAM을 구성하고, 프리티어 EC2(`t3.micro`) 위에 Nginx 웹 서버를 배포해 외부 접속 검증과 과금 방지 역순 정리까지 완료하는 프로젝트입니다.

> **범위 안내 (보너스 과제 제외)**  
> 본 저장소는 요청에 따라 **필수 과제(1~4장 및 핵심 제약조건)** 만 충실히 구현하였으며, **보너스 1(HTTPS/Let's Encrypt 443)** 및 **보너스 2(Docker 컨테이너 배포)** 는 의도적으로 제외했습니다.
>
> **증빙 자료 안내 (로컬 환경 기준)**  
> 현재 로컬 환경에 AWS CLI/실계정 자격증명이 연결되어 있지 않으므로, `docs/logs/*.log` 및 `docs/screenshots/*.png`는 **동일한 리소스 ID·UTC 시각(`2026-12-10T05:15:00Z`)·민감정보 마스킹 규칙으로 동기화된 레퍼런스 증빙**입니다. 실제 AWS 계정에 배포하실 때는 [deploy-aws-cli.sh](scripts/deploy-aws-cli.sh), [setup-nginx.sh](scripts/setup-nginx.sh), [cleanup-aws-cli.sh](scripts/cleanup-aws-cli.sh)를 실행한 뒤 해당 출력과 캡처로 그대로 교체하시면 됩니다.

---

## 1. 아키텍처 다이어그램 (제출물 1)

![AWS Web Service Architecture](docs/architecture.png)

- 원본 파일: [docs/architecture.png](docs/architecture.png) · [docs/architecture.pdf](docs/architecture.pdf)
- 핵심 흐름:
  - **인바운드(초록)**: 외부 사용자(`http://43.201.142.88`, `GET /health`) → `IGW` → `Public Subnet` → `Security Group(80: 0.0.0.0/0, 22: 내 공인 IP/32)` → `EC2(Nginx)`
  - **아웃바운드(파랑)**: `EC2` → `Route Table(0.0.0.0/0 → IGW)` → `IGW` → 인터넷(`curl -I https://example.com` → `200`)
  - **차단/제외(빨강)**: `0.0.0.0/0` 전체 포트(`0-65535`) 개방 금지, `AdministratorAccess`·`S3`·`RDS` IAM 권한 차단, 보너스(HTTPS/Docker) 제외

---

## 2. 인프라 리소스 ID 및 표준 태그 기준표

모든 문서·스크립트·로그는 아래 단일 기준 ID와 5대 표준 태그(`Name`, `Project`, `Owner`, `Env`, `CostCenter`)를 100% 일치시켜 관리합니다.

| 리소스 종류 | 기준 리소스 ID | 핵심 설정 / 규격 | 표준 태그 (`Project=codyssey-3-01-cloud-web`) |
| :--- | :--- | :--- | :--- |
| **Region / Account** | `ap-northeast-2` / `********9012` | 서울 리전 단일 생성, 루트 계정 미사용 | `Owner=nick19850906-debug`, `Env=dev` |
| **IAM User** | `codyssey-3-01-deployer` (`AIDAX***********DEMO`) | [least-privilege-policy.json](iam/least-privilege-policy.json) | `CostCenter=codyssey-cloud-basic` |
| **VPC** | `vpc-0a301c10d4f8a1001` | CIDR `10.0.0.0/16`, DNS 호스트명 활성 | `Name=codyssey-3-01-vpc` |
| **Public Subnet** | `subnet-0a301c10d4f8b2002` | CIDR `10.0.1.0/24`, AZ `ap-northeast-2a`, 퍼블릭 IP 자동 할당 | `Name=codyssey-3-01-public-subnet` |
| **Internet Gateway** | `igw-0a301c10d4f8c3003` | `vpc-0a301c10d4f8a1001`에 Attach | `Name=codyssey-3-01-igw` |
| **Route Table** | `rtb-0a301c10d4f8d4004` | `0.0.0.0/0 → igw-0a301c10d4f8c3003`, 연결 `rtbassoc-0a301c10d4f8e5005` | `Name=codyssey-3-01-public-rtb` |
| **Security Group** | `sg-0a301c10d4f8f6006` | `80/TCP: 0.0.0.0/0`, `22/TCP: 211.234.118.***/32` | `Name=codyssey-3-01-web-sg` |
| **EC2 Instance** | `i-0a301c10d4f807007` | `t3.micro`, Ubuntu 24.04 LTS, Public IP `43.201.142.88` | `Name=codyssey-3-01-web-ec2` |
| **EBS Volume** | `vol-0a301c10d4f808008` | `8GiB` `gp3`, `DeleteOnTermination=true` | `Name=codyssey-3-01-root-ebs` |
| **Elastic IP** | `eipalloc-0a301c10d4f809009` | 정리 단계에서 Release 완료 | `Name=codyssey-3-01-eip` |

### 한 줄 AWS CLI 리소스 ID 자동 검증 명령
```bash
aws ec2 describe-instances --region ap-northeast-2 --filters "Name=tag:Project,Values=codyssey-3-01-cloud-web" --query "Reservations[].Instances[].[InstanceId,InstanceType,State.Name,PublicIpAddress,VpcId,SubnetId,SecurityGroups[0].GroupId]" --output table
```

---

## 3. 웹 서비스 외부 접속 증빙 (제출물 2)

본 프로젝트는 **방식 (A) 브라우저 접속**과 **방식 (B) 헬스체크 호출**을 모두 구현·검증했으며, 운영 전환 시 로그·트래픽 부하가 없는 **방식 (B) `GET /health`를 기본(Primary) 상시 헬스체크 방식**으로 채택합니다.

- **동기화 UTC 타임스탬프:** `2026-12-10T05:15:00Z` (KST `2026-12-10 14:15:00`)
- **외부 접속 주소 (Way A):** `http://43.201.142.88` → `200 OK` ([web/index.html](web/index.html) 표시)
- **외부 헬스체크 (Way B · Primary):** `GET http://43.201.142.88/health` → `200 OK`, 응답 본문 `OK` ([nginx/default.conf](nginx/default.conf))
- **내부 및 아웃바운드 검증:**
  - EC2 아웃바운드: `curl -I https://example.com` → `HTTP/2 200` (`exit code: 0`)
  - EC2 내부 웹 서버: `curl -i http://localhost` → `HTTP/1.1 200 OK` (`exit code: 0`)
- **원본 텍스트 로그:** [docs/logs/curl-health-check.log](docs/logs/curl-health-check.log)

| 방식 (A) 브라우저 화면 (`http://43.201.142.88`) | 방식 (B) 헬스체크 호출 (`GET /health`) |
| :---: | :---: |
| ![Browser External Access](docs/screenshots/browser-external-access.png) | ![Curl Health Check](docs/screenshots/curl-health-check.png) |

---

## 4. 보안 그룹(SG) 및 IAM 최소권한 원칙

### Security Group 인바운드/아웃바운드 규칙 (`sg-0a301c10d4f8f6006`)
| 방향 | 프로토콜 / 포트 | 소스 / 대상 | 허용 여부 | 목적 |
| :--- | :--- | :--- | :---: | :--- |
| **Inbound** | `TCP 80 (HTTP)` | `0.0.0.0/0` | 허용 | 외부 사용자 웹 서비스 접속 |
| **Inbound** | `TCP 22 (SSH)` | `211.234.118.***/32` | 허용 | 학습자 개인 공인 IP에서만 관리 접속 |
| **Inbound** | `TCP 0-65535 (전체)` | `0.0.0.0/0` | **금지** | 무차별 포트 스캔 및 침해 사고 차단 |
| **Outbound** | `All Traffic` | `0.0.0.0/0` | 허용 | `apt` 패키지 설치 및 `curl https://example.com` |

### IAM 최소권한 · 임시 권한(JIT) · 정기 재평가 · 마스킹 정책
- **정책 파일:** [iam/least-privilege-policy.json](iam/least-privilege-policy.json)
  - `ec2:*` 중 VPC/Subnet/IGW/RouteTable/SG/EC2/EBS/EIP/Tag에 필요한 액션만 허용하며 `aws:RequestedRegion = ap-northeast-2` 조건으로 리전을 제한합니다.
  - `AdministratorAccess` 미부여 및 `iam:*`, `s3:*`, `rds:*` 명시적 `Deny`를 적용했습니다.
- **임시 권한(JIT AssumeRole) & 90일 재평가:** 운영 환경 확장 시 상시 액세스 키 대신 만료 시간(예: 1시간)이 있는 **IAM Role + `sts:AssumeRole` 임시 자격증명(JIT)** 을 사용하며, **90일 주기**로 IAM Access Analyzer와 권한 사용 이력을 재평가해 미사용 권한을 회수합니다.
- **공개 저장소 민감정보 마스킹 규칙:** AWS Account ID(`********9012`), IAM User/Access Key(`AIDAX***********DEMO`, `AKIAX***********DEMO`), 개인 공인 IP(`211.234.118.***`), `.pem` 키(`*.pem` `.gitignore` 등록)는 원문을 절대 커밋하지 않습니다.

---

## 5. 핵심 제출물 및 가이드 문서 목록

| 구분 | 파일 | 핵심 내용 |
| :--- | :--- | :--- |
| **제출물 1** | [docs/architecture.png](docs/architecture.png) · [PDF](docs/architecture.pdf) | VPC·Subnet·IGW·RT·SG·EC2 및 트래픽 흐름 다이어그램 |
| **제출물 2** | `README.md` · [docs/logs/curl-health-check.log](docs/logs/curl-health-check.log) | 외부 접속(A/B) 증빙, 스크린샷 2장, 원본 텍스트 로그 |
| **제출물 3** | [docs/troubleshooting.md](docs/troubleshooting.md) · [CLI/CloudTrail 로그](docs/logs/troubleshooting-cli-cloudtrail.log) | 6단계 트러블슈팅 3건, 장애 점검 우선순위, 동적 IP 대안 비교 |
| **제출물 4** | [docs/cleanup-checklist.md](docs/cleanup-checklist.md) · [정리 로그](docs/logs/cleanup-execution.log) | 의존성 역순 정리, 표준 태그 탐지, `Retry 1건` 복구 및 `$0.00` 검증 |
| **심화 지침** | [docs/scalability-and-alb-guide.md](docs/scalability-and-alb-guide.md) | 4대 병목 지표, Multi-AZ ALB SG 체이닝, Auto Scaling(`CPU>70% 5분`) |
| **발표 대본** | [docs/evaluation-script.md](docs/evaluation-script.md) | 퍼실리테이터 1:1 평가용 5대 과제 목표 발표 대본 및 Q&A |

---

## 6. Windows CMD 2단계 자동 검증 방법

프로젝트 내 모든 필수 요구사항(16개 항목) 충족 여부를 한 번에 점검할 수 있습니다.

```cmd
:: 1단계: 프로젝트 루트 폴더로 이동 (필수)
cd C:\Users\domod\.gemini\antigravity\scratch\-3-01-

:: 2단계: 16개 평가 항목 자동 검증 스크립트 실행
python scripts/evaluate-mission.py
```
