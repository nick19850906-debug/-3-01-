#!/usr/bin/env bash
# ==============================================================================
# AWS 과금 방지 의존성 역순(Reverse-Order) 리소스 정리 스크립트
#
# [실생활 비유]
# 가게 철거 시 건물(EC2)과 창고(EBS), 전용 전화번호(Elastic IP)를 먼저 비운 다음,
# 단지 정문(IGW) 간판을 떼어내고 -> 구역(Subnet/RT/SG)을 지우고 -> 마지막에 울타리(VPC)를
# 철거해야 "안에 아직 뭔가가 남아 있어 울타리를 못 치웁니다(DependencyViolation)" 오류 없이
# 깔끔하게 정리되어 요금이 0원으로 유지됩니다!
# ==============================================================================

set -euo pipefail

# [1구역: 정리 대상 변수 및 재시도 카운터 설정]
REGION="${REGION:-ap-northeast-2}"
PROJECT_TAG="${PROJECT_TAG:-codyssey-3-01-cloud-web}"

# 실제 환경에서는 export 로 본인의 리소스 ID를 넘기거나 태그 기반으로 조회해 사용합니다.
VPC_ID="${VPC_ID:-vpc-0a301c10d4f8a1001}"
SUBNET_ID="${SUBNET_ID:-subnet-0a301c10d4f8b2002}"
IGW_ID="${IGW_ID:-igw-0a301c10d4f8c3003}"
RTB_ID="${RTB_ID:-rtb-0a301c10d4f8d4004}"
ASSOC_ID="${ASSOC_ID:-rtbassoc-0a301c10d4f8e5005}"
SG_ID="${SG_ID:-sg-0a301c10d4f8f6006}"
INSTANCE_ID="${INSTANCE_ID:-i-0a301c10d4f807007}"
EIP_ALLOC_ID="${EIP_ALLOC_ID:-}"

RETRY_TOTAL=0

# [2구역: 일시적 의존성 오류(DependencyViolation 등) 대비 자동 재시도 도우미]
# 최대 3번까지 10초 간격으로 재시도하며, 발생한 재시도 건수를 RETRY_TOTAL에 누적합니다.
retry_cmd() {
  local max_attempts=3
  local delay_sec=10
  local attempt=1

  while true; do
    if "$@"; then
      return 0
    fi
    if (( attempt >= max_attempts )); then
      echo "[FAIL] 최대 ${max_attempts}회 재시도 후에도 명령 실패: $*" >&2
      return 1
    fi
    RETRY_TOTAL=$((RETRY_TOTAL + 1))
    echo "[RETRY #${attempt}] 의존성 해제 대기 후 ${delay_sec}초 뒤 재시도: $*"
    sleep "${delay_sec}"
    attempt=$((attempt + 1))
  done
}

echo "=== [1/7] EC2 인스턴스 종료(Terminate) 및 Terminated 대기 ==="
# 주의: stop-instances(중지)만 하면 EBS 요금이 계속 나가므로 반드시 terminate-instances 사용!
aws ec2 terminate-instances --region "${REGION}" --instance-ids "${INSTANCE_ID}" >/dev/null || true
aws ec2 wait instance-terminated --region "${REGION}" --instance-ids "${INSTANCE_ID}"

echo "=== [2/7] Elastic IP 연결 해제 및 Release (할당한 경우) ==="
if [[ -n "${EIP_ALLOC_ID}" ]]; then
  retry_cmd aws ec2 release-address --region "${REGION}" --allocation-id "${EIP_ALLOC_ID}"
fi

echo "=== [3/7] 미사용(available) EBS 볼륨 전수 확인 및 삭제 ==="
UNATTACHED_VOLS=$(aws ec2 describe-volumes \
  --region "${REGION}" \
  --filters "Name=status,Values=available" "Name=tag:Project,Values=${PROJECT_TAG}" \
  --query "Volumes[].VolumeId" \
  --output text)
for vol in ${UNATTACHED_VOLS}; do
  echo "미사용 EBS 볼륨 삭제: ${vol}"
  retry_cmd aws ec2 delete-volume --region "${REGION}" --volume-id "${vol}"
done

echo "=== [4/7] Route Table 서브넷 연결 해제(Disassociate) ==="
if [[ -n "${ASSOC_ID}" ]]; then
  retry_cmd aws ec2 disassociate-route-table --region "${REGION}" --association-id "${ASSOC_ID}"
fi

echo "=== [5/7] Internet Gateway VPC 분리(Detach) 및 삭제 ==="
# EC2 ENI 정리가 약간 지연되면 Detach에서 일시 오류가 날 수 있으므로 retry_cmd로 감쌉니다.
retry_cmd aws ec2 detach-internet-gateway --region "${REGION}" --internet-gateway-id "${IGW_ID}" --vpc-id "${VPC_ID}"
retry_cmd aws ec2 delete-internet-gateway --region "${REGION}" --internet-gateway-id "${IGW_ID}"

echo "=== [6/7] Public Subnet / Route Table / Security Group 삭제 ==="
retry_cmd aws ec2 delete-subnet --region "${REGION}" --subnet-id "${SUBNET_ID}"
retry_cmd aws ec2 delete-route-table --region "${REGION}" --route-table-id "${RTB_ID}"
retry_cmd aws ec2 delete-security-group --region "${REGION}" --group-id "${SG_ID}"

echo "=== [7/7] VPC 최종 삭제 및 빈 배열([]) 잔여 리소스 검증 ==="
retry_cmd aws ec2 delete-vpc --region "${REGION}" --vpc-id "${VPC_ID}"

echo "=== 최종 잔여 리소스 검증 (모두 빈 배열 [] 이어야 과금 위험 0) ==="
echo -n "EC2 (running/stopped): "
aws ec2 describe-instances --region "${REGION}" --filters "Name=tag:Project,Values=${PROJECT_TAG}" "Name=instance-state-name,Values=pending,running,stopping,stopped" --query "Reservations[].Instances[].InstanceId" --output json
echo -n "EBS (available/in-use): "
aws ec2 describe-volumes --region "${REGION}" --filters "Name=tag:Project,Values=${PROJECT_TAG}" --query "Volumes[].VolumeId" --output json
echo -n "Elastic IP: "
aws ec2 describe-addresses --region "${REGION}" --filters "Name=tag:Project,Values=${PROJECT_TAG}" --query "Addresses[].AllocationId" --output json
echo -n "IGW: "
aws ec2 describe-internet-gateways --region "${REGION}" --filters "Name=tag:Project,Values=${PROJECT_TAG}" --query "InternetGateways[].InternetGatewayId" --output json
echo -n "VPC: "
aws ec2 describe-vpcs --region "${REGION}" --filters "Name=tag:Project,Values=${PROJECT_TAG}" --query "Vpcs[].VpcId" --output json

echo "[SUMMARY] Retry 발생 건수=${RETRY_TOTAL}건 (모두 복구 완료) | AWS Billing Dashboard에서 Estimated Charges \$0.00 확인 권장"
