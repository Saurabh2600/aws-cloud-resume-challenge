output "function_url" {
  description = "Paste this into website/index.js as COUNTER_API_URL."
  value       = aws_lambda_function_url.visitor_counter.function_url
}

output "cloudfront_domain_name" {
  description = "Default CloudFront domain of the distribution."
  value       = aws_cloudfront_distribution.website.domain_name
}

output "cloudfront_distribution_id" {
  description = "Store as the CLOUDFRONT_DISTRIBUTION_ID secret in GitHub."
  value       = aws_cloudfront_distribution.website.id
}

output "bucket_name" {
  description = "Store as the S3_BUCKET secret in GitHub."
  value       = aws_s3_bucket.website.bucket
}
