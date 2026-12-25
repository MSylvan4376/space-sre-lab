# Space SRE Lab – Terraform EKS Environment

This folder contains a **plan-only Terraform model** of the intended Space SRE Lab AWS environment. No AWS infrastructure has been deployed or operated from this configuration for this project.

The goal is to demonstrate how I would model:

- A VPC with private subnets across multiple AZs  
- An EKS cluster with a managed node group  
- IAM roles for the EKS control plane and worker nodes  
- Clean module boundaries between **network** and **cluster**  

---

## 🏗️ Architecture Overview

### **VPC**
- CIDR: `10.42.0.0/16`
- Two private subnets (AZ-a and AZ-b)

### **EKS Cluster**
- Kubernetes version: configurable (default `1.35`)
- Managed node group (t3.medium, 2–4 nodes)
- IAM roles for:
  - `eks_cluster_role`
  - `eks_node_role`

### **Terraform Outputs**
- VPC ID  
- Private subnet IDs  
- EKS cluster name  
- Cluster endpoint  
- Certificate authority data  
- Node group name  

---

## 📁 File Layout

infra/terraform/
├── main.tf
├── variables.tf
├── outputs.tf
├── terraform.tfvars.example
└── modules/
├── network/
│ ├── main.tf
│ └── variables.tf
└── eks/
└── main.tf


---

## ⚠️ Network Model Scope

The Terraform network module intentionally focuses on the VPC, private subnets, and EKS module boundaries used for architecture discussion.

The model does not currently include egress components such as NAT gateways, Internet gateways, route tables, or VPC endpoints. A deployable private EKS environment would require the appropriate connectivity design for node bootstrap, image retrieval, AWS API access, and other outbound dependencies.

The EKS module also currently specifies an Amazon Linux 2 node AMI with Kubernetes 1.35; that combination must be corrected before deploying. This configuration is for architecture review, not a deployable or production-ready AWS environment.

---

## 🧪 Usage (Safe Lab Mode)

This lab is **not meant to be applied by default**.  
It exists to demonstrate how I structure Terraform for AWS/EKS and to support technical discussions during interviews.  
The commands below are for configuration review and planning only. A plan may require AWS credentials and can fail if provider or environment prerequisites are not met. Do not run `terraform apply` against this configuration as-is.

You can safely run the following Terraform commands:

```bash
terraform init
terraform validate
terraform plan -var-file="terraform.tfvars.example"
```

> These commands help validate the structure, variables, and module wiring of the
> lab environment without creating AWS infrastructure. This is the recommended
> mode for interview review and exploration.
