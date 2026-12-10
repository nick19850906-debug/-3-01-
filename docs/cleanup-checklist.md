# 리소스 정리 체크리스트 (제출물 4 · 과금 방지)

실습 종료 후 과금이 계속 발생하는 대표 원인(실행 중 EC2, 중지 후 남은 **EBS 볼륨**, 미연결 **Elastic IP**, NAT Gateway, ALB/ELB, RDS)을 남기지 않기 위해 **의존성 역순**으로 모든 리소스를 삭제·검증한 보고서입니다.

> **정리 실행 결과 요약**  
> - 정리 스크립트: [scripts/cleanup-aws-cli.sh](../scripts/cleanup-aws-cli.sh)  
> - 재시도(`retry_cmd`) 발생: **총 `Retry 1건` 발생 → 10초 대기 후 자동 재시도 성공(복구 완료)** (`DetachInternetGateway` 일시 `DependencyViolation` 자동 해소)  
> - 최종 잔여 리소스 CLI 조회 결과: **전 항목 빈 배열 `[]` 확인**  
> - AWS Billing Dashboard 예상 청구액: **`$0.00 USD`** (동기화 UTC: `2026-12-10T05:15:00Z`)  
> - 원본 실행 로그: [docs/logs/cleanup-execution.log](logs/cleanup-execution.log)

![Billing and Cleanup Check](screenshots/billing-cleanup-check.png)

---

## 1. 의존성 역순 정리 체크리스트 (필수 확인)

| 순서 | 정리 대상 리소스 | 리소스 ID | 확인 상태 | CLI 최종 검증 |
| :---: | :--- | :--- | :--- | :---: |
| **1** | **EC2 인스턴스** | `i-0a301c10d4f807007` | `Terminate` 완료 (`Terminated` 확인, `Stop` 금지) | `[]` |
| **2** | **EBS 볼륨 (미사용 포함)** | `vol-0a301c10d4f808008` | `DeleteOnTermination=true` 삭제 + `status=available` 볼륨 0개 확인 | `[]` |
| **3** | **Elastic IP (할당 시)** | `eipalloc-0a301c10d4f809009` | 연결 해제(Disassociate) 및 `Release` 완료 | `[]` |
| **4** | **NAT Gateway (생성 시)** | 해당 없음 (미생성) | 과금 방지 위해 미생성 및 잔여 0개 확인 | `[]` |
| **5** | **ELB / ALB (생성 시)** | 해당 없음 (미생성) | 보너스·확장 미도입 상태, 잔여 0개 확인 | `[]` |
| **6** | **RDS (생성 시)** | 해당 없음 (미생성) | 미생성 및 잔여 0개 확인 | `[]` |
| **7** | **Internet Gateway** | `igw-0a301c10d4f8c3003` | VPC에서 `Detach` (`Retry 1건` 복구) 후 삭제 완료 | `[]` |
| **8** | **Subnet / Route Table / Security Group** | `subnet-0a301c10d4f8b2002`, `rtb-0a301c10d4f8d4004`, `sg-0a301c10d4f8f6006` | 연결 해제(`rtbassoc-0a301c10d4f8e5005`) 후 모두 삭제 | `[]` |
| **9** | **VPC** | `vpc-0a301c10d4f8a1001` | 최종 삭제 완료 | `[]` |
| **10** | **Billing Dashboard** | Account `********9012` | 진행 중 과금 항목 없음 & Estimated Charges **`$0.00`** 확인 | Pass |

---

## 2. 표준 태그 정책 및 미준수 리소스 탐지·알림 절차

고아(Orphan) 리소스가 남아 몰래 과금되는 사고를 막기 위해 모든 리소스에 **5대 표준 태그**를 강제하고 미준수 리소스를 자동 탐지합니다.

- **필수 표준 태그 5종:**
  - `Name`: `codyssey-3-01-<리소스역할>`
  - `Project`: `codyssey-3-01-cloud-web`
  - `Owner`: `nick19850906-debug`
  - `Env`: `dev`
  - `CostCenter`: `codyssey-cloud-basic`
- **미준수 탐지 및 알림 절차:**
  1. **AWS Config `required-tags` 관리형 규칙**을 활성화해 `Project`, `Owner`, `Env`, `CostCenter` 태그 누락 리소스를 `NON_COMPLIANT`로 실시간 탐지합니다.
  2. **수동/스크립트 일괄 점검:** `aws resourcegroupstaggingapi get-resources --region ap-northeast-2`로 태그 누락 리소스를 필터링합니다.
  3. **자동 알림:** EventBridge 규칙이 `Config Rules Compliance Change (NON_COMPLIANT)` 이벤트를 수신해 **SNS 토픽(이메일/Slack 웹훅)** 으로 즉시 경보를 발송합니다.
