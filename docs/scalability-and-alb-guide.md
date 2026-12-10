# 확장성 대응(병목 진단) 및 ALB · Auto Scaling 아키텍처 지침

현재 구축한 단일 `t3.micro` EC2 구성에서 실제 트래픽이 증가할 때를 대비한 **4대 병목 진단 지표**와 **Multi-AZ ALB + Auto Scaling 확장 설계 지침**입니다. *(본 지침은 향후 확장 설계 문서이며, 현재 미션의 과금 방지를 위해 실제 ALB/ASG 리소스는 생성하지 않았습니다.)*

---

## 1. 단일 EC2 병목 진단 4대 지표 및 확인 명령

| 병목 영역 | 위험 임계치 | EC2 내부 확인 명령어 | 병목 발생 시 증상 및 조치 방향 |
| :--- | :---: | :--- | :--- |
| **1) CPU 사용률** | **평균 `> 80%`** 지속 | `top` 또는 `mpstat -P ALL 1 5` | `t3.micro` CPU 크레딧 소진(Steal/Idle 저하) → Auto Scaling 수평 확장 필요 |
| **2) 가용 메모리(RAM)** | **Available `< 100MB`** | `free -m` (`available` 열 확인) | OOM Killer가 Nginx/앱 강제 종료 → 동시 요청 제한 또는 스케일 아웃 |
| **3) Nginx 동시 연결** | **`worker_connections` 포화** | `ss -s` 및 `/var/log/nginx/error.log` | `worker_connections are not enough` 발생 → 워커 수 조정 및 다중 인스턴스 분산 |
| **4) EBS 디스크 지연** | **`await > 30ms`** | `iostat -xz 1 5` | 로그/정적 파일 I/O 병목 → 액세스 로그 버퍼링 및 gp3 IOPS/인스턴스 분산 |

---

## 2. Multi-AZ ALB + Security Group 체이닝 구조

트래픽이 단일 서버 한계를 넘으면 **Application Load Balancer(ALB)** 앞단에 두고 **보안 그룹 체이닝(Security Group Chaining)** 으로 보안을 강화합니다.

1. **네트워크 확장:** 서울 리전 2개 가용영역(`ap-northeast-2a`, `ap-northeast-2c`)에 서브넷을 배치하고, ALB가 두 서브넷의 트래픽을 받아 가용성을 확보합니다.
2. **헬스체크 연동:** 본 미션에서 구축한 **`GET /health` → `200 OK` (`"OK"`)** 경로를 ALB Target Group의 헬스체크 경로로 그대로 사용합니다.
3. **보안 그룹 체이닝 (`ALB-SG` → `EC2-SG`):**
   - **`ALB-SG`**: 인바운드 `80/TCP` 소스를 `0.0.0.0/0`으로 허용
   - **`EC2-SG`**: 기존 `80/TCP 0.0.0.0/0` 규칙을 삭제하고, **소스를 `ALB-SG` ID로만 제한**하여 외부 사용자가 ALB를 우회해 EC2에 직접 접속하지 못하도록 차단

---

## 3. Auto Scaling Group (ASG) 권장 정책 및 과금 주의사항

- **권장 용량 정책:** `Min = 1`, `Desired = 2` (고가용성 운영 시), `Max = 4`
- **Target Tracking 확장 임계치:**
  - **Scale-Out (증설):** 평균 **`CPU > 70%` 상태가 `5분` 이상 지속** 시 인스턴스 `+1` 추가 (Cooldown `300초`)
  - **Scale-In (축소):** 평균 **`CPU < 30%` 상태가 `10분` 이상 지속** 시 인스턴스 `-1` 회수
- **과금 주의사항 (필수 확인):**
  - ALB는 트래픽이 전혀 없어도 **시간당 고정 요금(서울 리전 기준 약 `$0.0252/시간` + LCU 종량 과금)** 이 발생하므로 프리티어 실습용으로는 방치 금지!
  - 실습/테스트 후에는 반드시 **`Auto Scaling Group 삭제(EC2 Terminated 대기) → ALB 삭제 → Target Group 삭제 → ALB-SG 삭제`** 순으로 정리해야 합니다.
