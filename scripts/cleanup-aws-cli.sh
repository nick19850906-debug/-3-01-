#!/usr/bin/env bash
# ==============================================================================
# 과금 방지 역순 리소스 삭제 스크립트
#
# [실생활 비유]
# 건물(EC2) -> 정문(IGW) -> 구역/문지기(Subnet, Route Table, SG) -> 울타리(VPC)
# 순서로 안쪽부터 바깥쪽으로 깨끗하게 철거합니다.
#
# 사용법 (생성 시 메모한 ID를 넣어 실행):
#   INSTANCE_ID=i-xxx SG_ID=sg-xxx RTB_ID=rtb-xxx SUBNET_ID=subnet-xxx \
#   IGW_ID=igw-xxx VPC_ID=vpc-xxx bash scripts/cleanup-aws-cli.sh
# ==============================================================================

set -euo pipefail

REGION="${REGION:-ap-northeast-2}"

# 필수 ID가 비어 있으면 실수 방지를 위해 안내 후 종료
: "${INSTANCE_ID:?INSTANCE_ID 를 지정해 주세요}"
: "${SG_ID:?SG_ID 를 지정해 주세요}"
: "${RTB_ID:?RTB_ID 를 지정해 주세요}"
: "${SUBNET_ID:?SUBNET_ID 를 지정해 주세요}"
: "${IGW_ID:?IGW_ID 를 지정해 주세요}"
: "${VPC_ID:?VPC_ID 를 지정해 주세요}"

# [1구역: EC2 완전 종료 (Stop이 아니라 Terminate!)]
echo "[1/5] EC2 종료 중..."
aws ec2 terminate-instances --region "$REGION" --instance-ids "$INSTANCE_ID" >/dev/null
aws ec2 wait instance-terminated --region "$REGION" --instance-ids "$INSTANCE_ID"

# [2구역: 정문(IGW) 분리 후 삭제]
echo "[2/5] Internet Gateway 분리 및 삭제..."
aws ec2 detach-internet-gateway --region "$REGION" --internet-gateway-id "$IGW_ID" --vpc-id "$VPC_ID"
aws ec2 delete-internet-gateway --region "$REGION" --internet-gateway-id "$IGW_ID"

# [3구역: Subnet, Route Table, Security Group 삭제]
echo "[3/5] Subnet / Route Table / Security Group 삭제..."
aws ec2 delete-subnet --region "$REGION" --subnet-id "$SUBNET_ID"
aws ec2 delete-route-table --region "$REGION" --route-table-id "$RTB_ID"
aws ec2 delete-security-group --region "$REGION" --group-id "$SG_ID"

# [4구역: 마지막으로 VPC 삭제]
echo "[4/5] VPC 삭제..."
aws ec2 delete-vpc --region "$REGION" --vpc-id "$VPC_ID"

echo "[5/5] 정리 완료! AWS 콘솔 Billing 화면에서 남은 요금이 $0.00 인지 꼭 확인하세요."
