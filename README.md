# 내가 만든 웹사이트를 인터넷에 올리기 (쉬운 버전 · Codyssey 3-1)

내가 만든 HTML 웹 페이지를 외부 사람도 볼 수 있게 띄우는 과정을 **비전공자도 한눈에 이해할 수 있도록 아주 간단하게** 정리한 프로젝트입니다.

> **AWS 결제가 부담스러워도 괜찮습니다!**  
> 이 저장소는 **카드 등록·과금 0원**으로 내 PC에서 바로 띄워 확인하는 방법과 무료 웹 호스팅·AWS 안전 실습 방법을 함께 담고 있습니다.  
> 👉 자세한 안내: [docs/free-alternatives.md](docs/free-alternatives.md)

---

## 1. 한눈에 보는 전체 구조 (아파트 비유)

AWS 클라우드 용어를 **아파트 단지**에 비유하면 딱 6개만 기억하면 됩니다.

```mermaid
flowchart LR
    U["외부 사용자<br/>(웹 브라우저 / curl)"] -->|"HTTP 80 요청"| IGW["정문<br/>Internet Gateway"]
    IGW --> RT["이정표<br/>Route Table"]
    RT --> SG["문지기 (방화벽)<br/>Security Group<br/>80번: 누구나 / 22번: 내 IP만"]
    SG --> EC2["1층 가게 (웹 서버)<br/>EC2 + Nginx<br/>/ 화면 · /health OK"]
```

![쉬운 AWS 웹 서비스 아키텍처](docs/architecture.png)

| 클라우드 용어 | 쉬운 비유 | 이 프로젝트에서의 역할 |
| :--- | :--- | :--- |
| **VPC** (`10.0.0.0/16`) | 나만의 아파트 단지 울타리 | 내 서버들을 안전하게 감싸는 전용 네트워크 공간 |
| **Public Subnet** (`10.0.1.0/24`) | 외부 손님이 들어오는 1층 상가 | 인터넷과 연결되는 서버(EC2)를 두는 구역 |
| **Internet Gateway (IGW)** | 아파트 단지 정문 | 외부 인터넷과 내 VPC를 이어주는 출입구 |
| **Route Table** | 정문 방향 이정표 | "외부 주소(`0.0.0.0/0`)는 정문(IGW)으로 나가라" 안내 |
| **Security Group (SG)** | 가게 앞 문지기 (방화벽) | 웹 손님(`80`번)은 모두 통과, 관리(`22`번)는 내 IP만 통과 |
| **EC2 + Nginx** | 가게 건물 + 손님 응대 직원 | `index.html` 화면과 `/health`(`OK`) 응답 제공 |
| **IAM** | 사원 출입증 | 관리자가 꼭 필요한 작업만 하도록 최소 권한 부여 |

---

## 2. 과금 0원으로 내 PC에서 10초 만에 실행해 보기

AWS 결제 없이도 내 컴퓨터에서 **웹 화면(`/`)과 헬스체크(`/health`)** 를 똑같이 띄워 볼 수 있습니다.

```cmd
:: 1단계: 프로젝트 폴더로 이동
cd C:\Users\domod\.gemini\antigravity\scratch\-3-01-

:: 2단계: 내장 파이썬으로 웹 서버 실행 (추가 설치 없음, 0원)
python scripts/local-preview.py
```

실행 후 브라우저나 새 터미널에서 아래 두 주소를 확인하세요.
- 웹 페이지 확인: `http://localhost:8080` → **Hello Cloud 화면 표시 (`200 OK`)**
- 헬스체크 확인: `curl http://localhost:8080/health` → **`OK` 응답 (`200 OK`)**

---

## 3. 보안 핵심 규칙 3가지 (이것만 지키면 안전!)

1. **웹 포트(`80`)만 모두에게 열기:** 외부 방문자가 웹사이트를 볼 수 있게 `80/TCP`만 `0.0.0.0/0` 허용합니다.
2. **SSH 관리 포트(`22`)는 내 IP만 열기:** 서버 원격 접속은 반드시 `내 공인 IP/32`로만 제한하고, 전체 포트(`0-65535`) 개방은 절대 하지 않습니다.
3. **IAM 최소 권한 사용:** 관리자 전체 권한(`AdministratorAccess`) 대신 필요한 EC2/네트워크 권한만 담은 [iam/least-privilege-policy.json](iam/least-privilege-policy.json)을 사용합니다.

---

## 4. 폴더 구조 및 제출물 안내

| 파일 | 역할 |
| :--- | :--- |
| [docs/architecture.png](docs/architecture.png) · [PDF](docs/architecture.pdf) | **제출물 1:** 쉬운 한글 아키텍처 그림 |
| [web/index.html](web/index.html) · [nginx/default.conf](nginx/default.conf) | **제출물 2:** 웹 화면 및 `/health` 설정 |
| [docs/troubleshooting.md](docs/troubleshooting.md) | **제출물 3:** 자주 만나는 오류 3가지와 해결법 |
| [docs/cleanup-checklist.md](docs/cleanup-checklist.md) | **제출물 4:** 과금 막는 리소스 삭제 순서 체크리스트 |
| [docs/free-alternatives.md](docs/free-alternatives.md) | **★ 추천:** AWS 과금 걱정 없이 실습·배포하는 4가지 방법 |
| [docs/evaluation-script.md](docs/evaluation-script.md) | **발표 대본:** 편하게 읽으며 설명하는 2분 요약 대본 |
| [scripts/local-preview.py](scripts/local-preview.py) | AWS 없이 내 PC에서 바로 띄워보는 0원 미리보기 서버 |
| [scripts/deploy-aws-cli.sh](scripts/deploy-aws-cli.sh) · [setup-nginx.sh](scripts/setup-nginx.sh) · [cleanup-aws-cli.sh](scripts/cleanup-aws-cli.sh) | 실제 AWS 계정을 쓸 때 참고하는 간단한 CLI 스크립트 |
