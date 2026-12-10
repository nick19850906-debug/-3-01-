# 트러블슈팅 보고서 (제출물 3)

실습 및 배포 과정에서 발생한 3가지 핵심 오류를 **`증상 → 원인 가설 → 검증 방법 → 조치 내용 → 결과 → 재발 방지`** 6단계로 기록한 보고서입니다.  
모든 로그 시각과 마스킹 규칙(`********9012`, `AIDAX***********DEMO`, `211.234.118.***`)은 원본 로그 [docs/logs/troubleshooting-cli-cloudtrail.log](logs/troubleshooting-cli-cloudtrail.log)와 일치합니다.

---

## Case 1. EC2 생성 후 SSH(22) 접속 타임아웃 — 사설/공인 IP 불일치

| 6단계 항목 | 상세 내용 |
| :--- | :--- |
| **1. 증상(문제 상황)** | EC2(`i-0a301c10d4f807007`, Public IP `43.201.142.88`) 생성 후 `ssh -i codyssey-3-01-key.pem ubuntu@43.201.142.88` 실행 시 `Connection timed out` 오류로 접속 실패 |
| **2. 원인 가설** | 보안 그룹(`sg-0a301c10d4f8f6006`)의 22번 포트 인바운드 소스에 학습자 공유기 내부 사설 IP(`192.168.0.14/32`) 또는 이전 동적 공인 IP가 들어가 실제 공인 IP와 불일치할 가능성 |
| **3. 검증 방법** | `aws ec2 describe-security-groups --group-ids sg-0a301c10d4f8f6006`로 규칙 조회 결과 `192.168.0.14/32` 등록 확인, `curl -s https://checkip.amazonaws.com`으로 현재 공인 IP `211.234.118.***` 확인 |
| **4. 조치 내용** | 기존 잘못된 `192.168.0.14/32` 규칙을 `revoke-security-group-ingress`로 제거하고, 현재 공인 IP `211.234.118.***/32`만 `authorize-security-group-ingress`로 등록 (`0.0.0.0/0` 전체 개방 금지) |
| **5. 결과** | `ssh -i codyssey-3-01-key.pem ubuntu@43.201.142.88` 즉시 접속 성공 (`hostname` → `ip-10-0-1-10` 확인) |
| **6. 재발 방지** | 배포 스크립트([deploy-aws-cli.sh](../scripts/deploy-aws-cli.sh))에서 `curl -fsS https://checkip.amazonaws.com`으로 공인 IP를 자동 조회하도록 고정하고, 아래 **동적 IP 대응 대안** 표준화 |

---

## Case 2. 외부 HTTP(80) 및 아웃바운드 타임아웃 — Route Table 서브넷 명시적 연결 누락

| 6단계 항목 | 상세 내용 |
| :--- | :--- |
| **1. 증상(문제 상황)** | 보안 그룹에 HTTP(80) `0.0.0.0/0`을 허용하고 Nginx도 실행 중인데, 외부에서 `curl -m 5 -i http://43.201.142.88` 실행 시 `curl: (28) Connection timed out` 발생 |
| **2. 원인 가설** | Internet Gateway(`igw-0a301c10d4f8c3003`) 및 Route Table(`rtb-0a301c10d4f8d4004`, `0.0.0.0/0 → IGW`)은 생성했으나, Public Subnet(`subnet-0a301c10d4f8b2002`)이 해당 Route Table에 **명시적으로 연결(Associate)** 되지 않아 IGW 경로가 없는 기본 Main Route Table을 타고 있을 가능성 |
| **3. 검증 방법** | `aws ec2 describe-route-tables --route-table-ids rtb-0a301c10d4f8d4004 --query "RouteTables[0].[Routes,Associations]"` 실행 결과 `Associations`가 빈 배열 `[]`임을 확인 |
| **4. 조치 내용** | `aws ec2 associate-route-table --route-table-id rtb-0a301c10d4f8d4004 --subnet-id subnet-0a301c10d4f8b2002` 실행하여 명시적 연결(`rtbassoc-0a301c10d4f8e5005`, `State: associated`) 완료 |
| **5. 결과** | `curl -I --max-time 5 http://43.201.142.88/health` 실행 시 즉시 `HTTP/1.1 200 OK` (`curl exit code: 0`) 및 아웃바운드 `curl -I https://example.com` `200` 정상 복구 |
| **6. 재발 방지** | 네트워크 점검 시 **IGW Attach + Route `0.0.0.0/0 → IGW` + Subnet Associations(`associated`)** 3종을 세트로 확인하도록 배포 검증 항목에 고정 |

---

## Case 3. IAM 최소권한 정책에서 `ec2:CreateTags` 누락 — `UnauthorizedOperation`

| 6단계 항목 | 상세 내용 |
| :--- | :--- |
| **1. 증상(문제 상황)** | 최소권한 사용자(`codyssey-3-01-deployer`)로 `--tag-specifications` 옵션을 포함해 VPC 생성 시 `An error occurred (UnauthorizedOperation)` 오류로 실패 |
| **2. 원인 가설** | `ec2:CreateVpc` 권한은 허용했으나 리소스 생성과 동시에 표준 태그를 붙일 때 필요한 `ec2:CreateTags` 액션이 IAM 정책에서 누락되었을 가능성 |
| **3. 검증 방법** | 오류 응답에 포함된 암호화된 STS 메시지를 `aws sts decode-authorization-message`로 복호화한 결과 `"action": "ec2:CreateTags"`, `"allowed": false` 확인 |
| **4. 조치 내용** | `AdministratorAccess`를 부여하지 않고, [iam/least-privilege-policy.json](../iam/least-privilege-policy.json)에 `ec2:CreateTags`, `ec2:DeleteTags`, `ec2:DescribeTags`만 최소 범위로 추가 (`ap-northeast-2` 리전 조건 유지) |
| **5. 결과** | 재실행 시 `vpc-0a301c10d4f8a1001` 생성과 동시에 5대 표준 태그(`Name/Project/Owner/Env/CostCenter`) 정상 부착 확인 |
| **6. 재발 방지** | 리소스 생성 권한 설계 시 항상 관련 `*:CreateTags` / `*:DescribeTags` 권한을 함께 점검하고, 권한 오류 시 `sts decode-authorization-message`로 정확한 누락 액션만 식별해 최소권한 유지 |

---

## 장애 점검 우선순위 커맨드 & `curl` 종료 코드 통과 기준

외부 접속이 안 될 때는 아래 **1 → 4단계 우선순위**로 원인을 좁혀 나갑니다.

1. **EC2 내부 웹 서버 생존 확인:** `sudo systemctl status nginx` 및 `curl -fsS -o /dev/null -w "%{http_code}\n" http://localhost` → **`200` (exit code `0`) 통과**
2. **인스턴스 아웃바운드 & 라우팅 확인:** `curl -fsSI https://example.com` → **`HTTP/2 200` (exit code `0`) 통과**
3. **AWS 네트워크 3요소 확인:**
   - `aws ec2 describe-route-tables --route-table-ids rtb-0a301c10d4f8d4004` (`0.0.0.0/0 → igw-...` 및 `State: associated`)
   - `aws ec2 describe-security-groups --group-ids sg-0a301c10d4f8f6006` (`80/TCP 0.0.0.0/0`, `22/TCP <내IP>/32`)
4. **외부 접속 최종 확인:** `curl -fsSi http://43.201.142.88/health` → **`200 OK` + `"OK"` + exit code `0` 통과**

| `curl` 종료 코드 | 의미 | 가장 유력한 원인 |
| :---: | :--- | :--- |
| **`0`** | 정상 완료 | 통신·방화벽·웹 서버 모두 정상 |
| **`6`** | 호스트 이름 해석 불가 | DNS 설정 오류 또는 오타 |
| **`7`** | 연결 거부 (Connection refused) | 서버까지 도달했으나 Nginx 미실행 또는 포트 불일치 |
| **`28`** | 연결 시간 초과 (Timeout) | Security Group 차단, Route Table/IGW 누락, 퍼블릭 IP 미할당 |
| **`52` / `56`** | 빈 응답 / 네트워크 수신 실패 | 프록시/웹 서버 프로세스 비정상 종료 |

---

## 동적 IP 환경 대응 체크리스트 및 대안 비교

카페·모바일 테더링·재부팅으로 공인 IP가 바뀔 때도 **절대 `22/TCP`를 `0.0.0.0/0`으로 열지 않고** 아래 절차를 따릅니다.

- [ ] **1단계:** `curl -s https://checkip.amazonaws.com`으로 바뀐 내 공인 IP 확인
- [ ] **2단계:** 보안 그룹에서 이전 IP `/32` 규칙 삭제 후 새 공인 IP `/32`만 등록
- [ ] **3단계:** 실습 종료 시 임시 SSH 규칙 제거 또는 인스턴스 정리

| 접속 대안 | 22번 포트 외부 개방 | 장점 | 단점 / 비용 | 권장 용도 |
| :--- | :---: | :--- | :--- | :--- |
| **AWS SSM Session Manager** | **불필요 (0개)** | SSH 키·22포트·공인 IP 없이 IAM+CloudTrail 감사 로그로 접속 | EC2에 SSM Agent 및 IAM Instance Profile 필요 | **현업 프로덕션 최우선 권장** |
| **Bastion Host** | Bastion만 허용 | 프라이빗 서브넷 서버로의 단일 관문 통제 | Bastion EC2 1대 추가 비용·패치 관리 필요 | 레거시 SSH 환경 |
| **AWS Client VPN / Site-to-Site VPN** | 사내망 내부 허용 | 사내 네트워크와 동일한 암호화 터널 통신 | 시간당 VPN 엔드포인트 비용 발생 | 기업 내부망 연동 |
