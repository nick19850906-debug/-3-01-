# 퍼실리테이터 1:1 평가 발표 대본 (`Codyssey 3-1`)

퍼실리테이터 앞에서 화면([README.md](../README.md), [architecture.png](architecture.png), [troubleshooting.md](troubleshooting.md), [cleanup-checklist.md](cleanup-checklist.md))을 띄워 두고 그대로 읽으며 설명할 수 있는 1:1 평가용 대본입니다.  
*(요청에 따라 보너스 과제인 HTTPS 및 Docker는 제외하고 필수 과제 100% 기준으로 작성되었습니다.)*

---

## 오프닝 (30초 요약)
> "안녕하세요! 이번 **'내가 만든 웹사이트를 인터넷에 올려 누구나 쓰게 하기'** 미션에서는 보너스 항목(HTTPS·Docker)을 제외한 **필수 인프라 구성, 외부 접속 검증, 트러블슈팅, 과금 방지 역순 정리**를 AWS 서울 리전(`ap-northeast-2`) 기준으로 완성했습니다."

---

## 과제 목표 5가지 핵심 설명 스크립트

### 목표 1. VPC · Subnet · Route Table · IGW 역할과 트래픽 흐름
> "비유하자면 **VPC(`vpc-0a301c10d4f8a1001`, `10.0.0.0/16`)** 는 나만의 아파트 단지 전체, **Public Subnet(`10.0.1.0/24`)** 은 외부 손님이 들어오는 1층 상가, **Internet Gateway(`igw-0a301c10d4f8c3003`)** 는 단지 정문, **Route Table(`rtb-0a301c10d4f8d4004`)** 은 '외부로 가는 모든 길(`0.0.0.0/0`)은 정문(IGW)으로 가라'는 이정표입니다.  
> 특히 Route Table은 경로만 추가하면 안 되고 **서브넷 연결(`associate-route-table`)** 을 명시적으로 맺어주어야 외부 트래픽과 EC2 아웃바운드 통신이 모두 열립니다."

### 목표 2. Security Group과 IAM의 역할 차이 및 최소권한 원칙
> "**Security Group(`sg-0a301c10d4f8f6006`)** 은 네트워크 패킷(포트·IP)을 걸러주는 **문지기**이고, **IAM(`codyssey-3-01-deployer`)** 은 AWS 콘솔/API에서 누가 어떤 리소스를 만들고 지울 수 있는지 정하는 **사원 출입증**입니다.  
> 이번 미션에서는 SG 인바운드에서 **HTTP `80`만 `0.0.0.0/0`으로 열고, SSH `22`는 내 공인 IP(`/32`)로만 제한**했으며 `0-65535` 전체 개방은 절대 만들지 않았습니다. IAM 역시 `AdministratorAccess`와 `S3`·`RDS` 권한을 모두 차단하고 `ap-northeast-2` 리전 내 EC2/VPC/SG/Tag 권한만 허용했습니다."

### 목표 3. 외부 요청이 EC2 웹 서버까지 도달하기 위한 필수 조건
> "외부 사용자가 `http://43.201.142.88` 또는 `/health`로 접속해 `200 OK`를 받으려면 ① **EC2 퍼블릭 IP 할당**, ② **IGW 연결 및 `0.0.0.0/0 → IGW` 라우팅(서브넷 연결 포함)**, ③ **SG 인바운드 80번 허용**, ④ **EC2 내부 Nginx 실행** 네 가지가 모두 연결되어야 합니다.  
> 저희는 브라우저 화면(방식 A)과 `GET /health` → `200 OK` / `"OK"`(방식 B) 두 가지를 모두 검증했고, 운영 시 부하가 적은 **방식 (B) `/health`를 기본 헬스체크**로 채택했습니다."

### 목표 4. 로그/증상 기반 트러블슈팅 과정
> "오류가 나면 감으로 포트를 다 열어젖히지 않고 **`증상 → 원인 가설 → CLI/로그 검증 → 조치 → 결과 확인 → 재발 방지`** 순서로 해결했습니다.  
> [troubleshooting.md](troubleshooting.md)에 ① SSH 22번 사설/공인 IP 불일치, ② Route Table 서브넷 명시적 연결 누락(`curl exit code 28`), ③ IAM 최소권한 `ec2:CreateTags` 누락(`sts decode-authorization-message` 디코딩)까지 3건을 정리했고, 동적 IP 환경에서도 `0.0.0.0/0` 개방 대신 내 공인 IP(`/32`) 갱신이나 SSM Session Manager를 대안으로 제시했습니다."

### 목표 5. 클라우드 과금 요인과 의존성 역순 정리
> "EC2는 `Stop`만 하면 EBS와 Elastic IP 요금이 계속 나오기 때문에 반드시 **`Terminate` → 미사용 `available` EBS 확인·삭제 → EIP Release → (생성 시 NAT/ALB/RDS 삭제) → IGW Detach & 삭제 → Subnet/RT/SG 삭제 → VPC 삭제`** 역순으로 정리해야 합니다.  
> 정리 중 IGW 분리 단계에서 일시 의존성 오류가 1건 발생했지만 `retry_cmd`로 `Retry 1건` 자동 복구를 완료했고, 최종 CLI 조회 결과 모든 리소스가 빈 배열 `[]`, Billing Dashboard `$0.00`까지 확인했습니다."

---

## 퍼실리테이터 예상 질문 & 10초 핵심 답변
- **Q1. 지금 트래픽이 10배 늘어나 단일 `t3.micro`가 버티지 못하면 어떻게 확장하나요?**
  - **A1.** `top`/`free -m`/`ss -s`/`iostat`로 4대 병목 지표를 확인한 뒤 Multi-AZ **ALB**를 앞단에 두고 **보안 그룹 체이닝(`ALB-SG → EC2-SG`)** 으로 EC2 직접 접근을 막습니다. 그리고 **Auto Scaling(`CPU > 70%` 5분 지속 시 Scale-Out)** 으로 `/health`를 통과한 인스턴스를 자동 증설합니다([scalability-and-alb-guide.md](scalability-and-alb-guide.md)).
- **Q2. 공개 깃허브에 AWS 로그를 올릴 때 보안상 주의할 점은 무엇인가요?**
  - **A2.** Account ID(`********9012`), IAM User/Key(`AIDAX***********DEMO`), 개인 공인 IP(`211.234.118.***`)를 마스킹하고 `.pem` 키는 `.gitignore`로 원천 차단해야 합니다.
