#!/usr/bin/env bash
# ==============================================================================
# AWS CLI 기반 Codyssey 3-1 핵심 인프라 자동 구축 스크립트 (보너스 과제 제외)
#
# [실생활 비유]
# 아파트 단지(VPC) 땅을 다지고 -> 1층 상가(Public Subnet) 구역을 나눈 뒤 ->
# 단지 정문(IGW)을 달고 -> 정문 이정표(Route Table)를 세우고 ->
# 출입 통제 문지기(Security Group)를 배치한 다음 -> 가게 건물(EC2)을 짓는 공사 순서입니다.
#
# 사전 조건:
#   1) AWS CLI v2 설치 및 최소권한 IAM 사용자(codyssey-3-01-deployer) 자격증명 설정 완료
#   2) 내 공인 IP 확인 후 환경변수로 전달: export MY_IP="$(curl -s https://checkip.amazonaws.com)"
#   3) 모든 리소스는 서울 리전(ap-northeast-2)에 생성
# ==============================================================================

set -euo pipefail
# -e: 명령 하나라도 실패하면 즉시 중단 / -u: 미선언 변수 사용 방지 / -o pipefail: 파이프 오류 감지

# [1구역: 공통 환경 변수 및 표준 태그(5종) 정의]
REGION="ap-northeast-2"
PROJECT="codyssey-3-01-cloud-web"
OWNER="nick19850906-debug"
ENV_NAME="dev"
COST_CENTER="codyssey-cloud-basic"
KEY_NAME="${KEY_NAME:-codyssey-3-01-key}"
INSTANCE_TYPE="t3.micro"

# MY_IP가 비어 있으면 자동으로 현재 공인 IP를 조회하고, 실패 시 안전하게 중단합니다.
if [[ -z "${MY_IP:-}" ]]; then
  MY_IP="$(curl -fsS https://checkip.amazonaws.com | tr -d '[:space:]')"
fi
if [[ -z "${MY_IP}" ]]; then
  echo "[ERROR] 내 공인 IP(MY_IP)를 확인할 수 없습니다. export MY_IP=x.x.x.x 로 직접 지정해 주세요." >&2
  exit 1
fi

# 표준 태그 문자열 생성 도우미 함수 (Name, Project, Owner, Env, CostCenter 5종 필수)
make_tags() {
  local resource_type="$1"
  local name_value="$2"
  echo "ResourceType=${resource_type},Tags=[{Key=Name,Value=${name_value}},{Key=Project,Value=${PROJECT}},{Key=Owner,Value=${OWNER}},{Key=Env,Value=${ENV_NAME}},{Key=CostCenter,Value=${COST_CENTER}}]"
}

echo "=== [1/6] VPC (10.0.0.0/16) 생성 ==="
# --cidr-block: VPC 내부에서 사용할 사설 IP 전체 대역 지정
# --tag-specifications: 생성과 동시에 표준 태그 5종 부착 (과금·정리 대상 추적)
# --query / --output text: JSON 결과에서 새로 생성된 VpcId만 깔끔하게 텍스트로 추출
VPC_ID=$(aws ec2 create-vpc \
  --region "${REGION}" \
  --cidr-block "10.0.0.0/16" \
  --tag-specifications "$(make_tags vpc codyssey-3-01-vpc)" \
  --query "Vpc.VpcId" \
  --output text)
# DNS 호스트명 지원 활성화 (EC2 퍼블릭 DNS 자동 부여용)
aws ec2 modify-vpc-attribute --region "${REGION}" --vpc-id "${VPC_ID}" --enable-dns-hostnames "{\"Value\":true}"
echo "VPC_ID=${VPC_ID}"

echo "=== [2/6] Public Subnet (10.0.1.0/24) 생성 및 퍼블릭 IP 자동 할당 활성화 ==="
# --availability-zone: 서울 리전 가용영역 a 지정
SUBNET_ID=$(aws ec2 create-subnet \
  --region "${REGION}" \
  --vpc-id "${VPC_ID}" \
  --cidr-block "10.0.1.0/24" \
  --availability-zone "${REGION}a" \
  --tag-specifications "$(make_tags subnet codyssey-3-01-public-subnet)" \
  --query "Subnet.SubnetId" \
  --output text)
# --map-public-ip-on-launch: 이 서브넷에 만드는 EC2에 자동으로 공인 IP를 붙여줌
aws ec2 modify-subnet-attribute --region "${REGION}" --subnet-id "${SUBNET_ID}" --map-public-ip-on-launch
echo "SUBNET_ID=${SUBNET_ID}"

echo "=== [3/6] Internet Gateway 생성 및 VPC 연결 ==="
IGW_ID=$(aws ec2 create-internet-gateway \
  --region "${REGION}" \
  --tag-specifications "$(make_tags internet-gateway codyssey-3-01-igw)" \
  --query "InternetGateway.InternetGatewayId" \
  --output text)
# IGW는 만들기만 해서는 동작하지 않으며, 반드시 VPC에 Attach(연결)해야 외부 도로와 이어집니다.
aws ec2 attach-internet-gateway --region "${REGION}" --internet-gateway-id "${IGW_ID}" --vpc-id "${VPC_ID}"
echo "IGW_ID=${IGW_ID}"

echo "=== [4/6] Route Table 생성, 기본 경로(0.0.0.0/0 -> IGW) 추가 및 서브넷 명시적 연결 ==="
RTB_ID=$(aws ec2 create-route-table \
  --region "${REGION}" \
  --vpc-id "${VPC_ID}" \
  --tag-specifications "$(make_tags route-table codyssey-3-01-public-rtb)" \
  --query "RouteTable.RouteTableId" \
  --output text)
# --destination-cidr-block 0.0.0.0/0: 내부 사설망 외 모든 인터넷 목적지는 IGW 정문으로 보냄
aws ec2 create-route \
  --region "${REGION}" \
  --route-table-id "${RTB_ID}" \
  --destination-cidr-block "0.0.0.0/0" \
  --gateway-id "${IGW_ID}" >/dev/null
# 가장 많이 누락하는 핵심 단계: Public Subnet과 Route Table을 명시적으로 연결(Associate)
ASSOC_ID=$(aws ec2 associate-route-table \
  --region "${REGION}" \
  --route-table-id "${RTB_ID}" \
  --subnet-id "${SUBNET_ID}" \
  --query "AssociationId" \
  --output text)
echo "RTB_ID=${RTB_ID} (ASSOC_ID=${ASSOC_ID})"

echo "=== [5/6] Security Group 생성 (80 전체 허용, 22 내 공인 IP /32만 허용, 0-65535 금지) ==="
SG_ID=$(aws ec2 create-security-group \
  --region "${REGION}" \
  --group-name "codyssey-3-01-web-sg" \
  --description "Least-privilege SG for Codyssey 3-1 web service (HTTP 80 + SSH 22 only)" \
  --vpc-id "${VPC_ID}" \
  --tag-specifications "$(make_tags security-group codyssey-3-01-web-sg)" \
  --query "GroupId" \
  --output text)

# HTTP(80) 인바운드: 웹 서비스이므로 전체 인터넷(0.0.0.0/0) 허용
aws ec2 authorize-security-group-ingress \
  --region "${REGION}" \
  --group-id "${SG_ID}" \
  --protocol tcp \
  --port 80 \
  --cidr "0.0.0.0/0" >/dev/null

# SSH(22) 인바운드: 관리자 접속용이므로 내 공인 IP(/32)만 허용
aws ec2 authorize-security-group-ingress \
  --region "${REGION}" \
  --group-id "${SG_ID}" \
  --protocol tcp \
  --port 22 \
  --cidr "${MY_IP}/32" >/dev/null
echo "SG_ID=${SG_ID} (HTTP 80=0.0.0.0/0, SSH 22=${MY_IP}/32)"

echo "=== [6/6] Ubuntu 24.04 LTS 최신 AMI 조회 및 프리티어 EC2(t3.micro, 8GiB) 생성 ==="
# AWS 공식 Canonical 계정(099720109477)의 서울 리전 Ubuntu 24.04 LTS 최신 이미지 ID 조회
AMI_ID=$(aws ec2 describe-images \
  --region "${REGION}" \
  --owners "099720109477" \
  --filters "Name=name,Values=ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*" "Name=state,Values=available" \
  --query "sort_by(Images, &CreationDate)[-1].ImageId" \
  --output text)

# --block-device-mappings: EBS 루트 볼륨을 프리티어 최소 권장 크기(8GiB gp3) 및 EC2 종료 시 자동 삭제(DeleteOnTermination=true) 설정
INSTANCE_ID=$(aws ec2 run-instances \
  --region "${REGION}" \
  --image-id "${AMI_ID}" \
  --instance-type "${INSTANCE_TYPE}" \
  --key-name "${KEY_NAME}" \
  --subnet-id "${SUBNET_ID}" \
  --security-group-ids "${SG_ID}" \
  --associate-public-ip-address \
  --block-device-mappings "[{\"DeviceName\":\"/dev/sda1\",\"Ebs\":{\"VolumeSize\":8,\"VolumeType\":\"gp3\",\"DeleteOnTermination\":true}}]" \
  --tag-specifications "$(make_tags instance codyssey-3-01-web-ec2)" "$(make_tags volume codyssey-3-01-root-ebs)" \
  --query "Instances[0].InstanceId" \
  --output text)

echo "EC2 부팅 및 실행 상태(running) 대기 중: ${INSTANCE_ID}..."
aws ec2 wait instance-running --region "${REGION}" --instance-ids "${INSTANCE_ID}"

PUBLIC_IP=$(aws ec2 describe-instances \
  --region "${REGION}" \
  --instance-ids "${INSTANCE_ID}" \
  --query "Reservations[0].Instances[0].PublicIpAddress" \
  --output text)

echo "=== 배포 완료! 한 줄 CLI 자동 검증 결과 ==="
# 생성된 모든 리소스 ID와 태그 일치 여부를 한 줄 명령으로 즉시 검증
aws ec2 describe-instances --region "${REGION}" --instance-ids "${INSTANCE_ID}" --query "Reservations[0].Instances[0].[InstanceId,InstanceType,State.Name,PublicIpAddress,VpcId,SubnetId,SecurityGroups[0].GroupId]" --output table
echo "SSH 접속 예시: ssh -i ${KEY_NAME}.pem ubuntu@${PUBLIC_IP}"
