#!/usr/bin/env bash
# ==============================================================================
# AWS 기본 인프라 생성 참고 스크립트 (서울 리전 · 프리티어 t3.micro)
#
# [실생활 비유]
# 1) 아파트 단지(VPC) 짓기 -> 2) 1층 상가(Public Subnet) 나누기 ->
# 3) 정문(IGW) 달기 -> 4) 이정표(Route Table) 연결 ->
# 5) 문지기(Security Group: 80 전체, 22 내 IP만) 배치 -> 6) 가게(EC2) 생성
#
# ※ AWS 계정이 없다면 실행하지 말고 scripts/local-preview.py (0원)를 먼저 써보세요!
# ==============================================================================

set -euo pipefail

# [1구역: 기본 설정]
REGION="ap-northeast-2"
KEY_NAME="${KEY_NAME:-my-aws-key}"
MY_IP="${MY_IP:-$(curl -fsS https://checkip.amazonaws.com | tr -d '[:space:]')}"

# [2구역: VPC & Public Subnet 생성]
VPC_ID=$(aws ec2 create-vpc --region "$REGION" --cidr-block 10.0.0.0/16 \
  --query "Vpc.VpcId" --output text)
aws ec2 modify-vpc-attribute --region "$REGION" --vpc-id "$VPC_ID" --enable-dns-hostnames

SUBNET_ID=$(aws ec2 create-subnet --region "$REGION" --vpc-id "$VPC_ID" \
  --cidr-block 10.0.1.0/24 --availability-zone "${REGION}a" \
  --query "Subnet.SubnetId" --output text)
aws ec2 modify-subnet-attribute --region "$REGION" --subnet-id "$SUBNET_ID" --map-public-ip-on-launch

# [3구역: 정문(IGW)과 이정표(Route Table) 연결]
IGW_ID=$(aws ec2 create-internet-gateway --region "$REGION" \
  --query "InternetGateway.InternetGatewayId" --output text)
aws ec2 attach-internet-gateway --region "$REGION" --internet-gateway-id "$IGW_ID" --vpc-id "$VPC_ID"

RTB_ID=$(aws ec2 create-route-table --region "$REGION" --vpc-id "$VPC_ID" \
  --query "RouteTable.RouteTableId" --output text)
aws ec2 create-route --region "$REGION" --route-table-id "$RTB_ID" \
  --destination-cidr-block 0.0.0.0/0 --gateway-id "$IGW_ID" >/dev/null
aws ec2 associate-route-table --region "$REGION" --route-table-id "$RTB_ID" --subnet-id "$SUBNET_ID" >/dev/null

# [4구역: 문지기(Security Group) 규칙 - 80 전체, 22 내 IP만]
SG_ID=$(aws ec2 create-security-group --region "$REGION" --vpc-id "$VPC_ID" \
  --group-name codyssey-web-sg --description "HTTP 80 public, SSH 22 my IP only" \
  --query "GroupId" --output text)
aws ec2 authorize-security-group-ingress --region "$REGION" --group-id "$SG_ID" \
  --protocol tcp --port 80 --cidr 0.0.0.0/0 >/dev/null
aws ec2 authorize-security-group-ingress --region "$REGION" --group-id "$SG_ID" \
  --protocol tcp --port 22 --cidr "${MY_IP}/32" >/dev/null

# [5구역: Ubuntu 프리티어 EC2(t3.micro) 1대 실행]
AMI_ID=$(aws ssm get-parameter --region "$REGION" \
  --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id \
  --query "Parameter.Value" --output text)

INSTANCE_ID=$(aws ec2 run-instances --region "$REGION" \
  --image-id "$AMI_ID" --instance-type t3.micro --key-name "$KEY_NAME" \
  --subnet-id "$SUBNET_ID" --security-group-ids "$SG_ID" \
  --query "Instances[0].InstanceId" --output text)

echo "생성 완료! 아래 ID를 메모해 두세요 (삭제할 때 필요합니다):"
echo "VPC_ID=$VPC_ID"
echo "SUBNET_ID=$SUBNET_ID"
echo "IGW_ID=$IGW_ID"
echo "RTB_ID=$RTB_ID"
echo "SG_ID=$SG_ID"
echo "INSTANCE_ID=$INSTANCE_ID"
