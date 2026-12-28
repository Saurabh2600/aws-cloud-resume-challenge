variable "aws_region" {
  description = "Region for the regional resources. ACM certificates for CloudFront must be in us-east-1."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Short prefix used in resource names."
  type        = string
  default     = "crc"
}

variable "bucket_name" {
  description = "Globally unique name for the S3 bucket that stores the website files."
  type        = string
}

variable "domain_name" {
  description = "Custom domain served by CloudFront, for example example.com."
  type        = string
}

variable "hosted_zone_id" {
  description = "ID of the Route 53 public hosted zone for domain_name."
  type        = string
}

variable "table_name" {
  description = "DynamoDB table that stores the view count."
  type        = string
  default     = "resume-challenges"
}
