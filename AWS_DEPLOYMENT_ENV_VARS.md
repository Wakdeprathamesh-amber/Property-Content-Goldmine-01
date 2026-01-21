# AWS Deployment Environment Variables

This document lists the environment variables that should be set for AWS deployment to ensure proper functionality.

## Required Environment Variables

### Google Sheets Authentication
```bash
GOOGLE_CREDENTIALS_BASE64=<base64-encoded-service-account-json>
SPREADSHEET_NAME=Property_Comparison_Data_PROD
```

### AI/LLM Configuration
```bash
LLM_PROVIDER=openai  # or anthropic
OPENAI_API_KEY=<your-openai-api-key>
OPENAI_MODEL=gpt-4o
# OR for Anthropic:
# ANTHROPIC_API_KEY=<your-anthropic-api-key>
# ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
```

### Browser/Scraper Configuration
```bash
# Force headless mode for server environments
APARTMENTS_HEADLESS=true
HEADLESS_BROWSER=true

# AWS environment detection (automatically set by AWS)
AWS_EXECUTION_ENV=<set-by-aws>
AWS_REGION=<your-aws-region>

# Deployment environment
DEPLOYMENT_ENV=production
```

### Optional Configuration
```bash
# Firecrawl fallback (if using)
FIRECRAWL_API_KEY=<your-firecrawl-api-key>

# Shared secret for API authentication
SHARED_SECRET=<your-secure-shared-secret>
```

## AWS-Specific Considerations

### 1. Chrome/Chromium for Selenium
For AWS Lambda or ECS, you may need to:
- Use a Lambda layer with Chrome/Chromium
- Install Chrome in your Docker container
- Set appropriate Chrome binary path

### 2. Memory Limits
- UHomes scraper uses Selenium which can be memory-intensive
- Recommended minimum: 1GB RAM for Lambda, 2GB for ECS
- Monitor memory usage and adjust accordingly

### 3. Timeout Settings
- AWS Lambda has 15-minute timeout limit
- Adjust scraping timeouts accordingly
- Consider using SQS for long-running tasks

### 4. Security Groups (ECS/EC2)
- Allow outbound HTTPS (443) for API calls
- Allow outbound HTTP (80) for some scraping targets
- No inbound ports needed for batch processing

## Environment Detection Logic

The system automatically detects AWS environments using:
1. `AWS_EXECUTION_ENV` (Lambda/ECS)
2. `AWS_REGION` (general AWS)
3. `DEPLOYMENT_ENV=production`
4. `HEADLESS_BROWSER=true`

When any of these are detected, scrapers automatically use headless mode.

## Testing Environment Variables

For local testing of AWS configuration:
```bash
export DEPLOYMENT_ENV=production
export APARTMENTS_HEADLESS=true
export AWS_REGION=us-east-1
```

This will simulate AWS environment behavior locally.