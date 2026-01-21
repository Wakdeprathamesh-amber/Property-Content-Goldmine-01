# Deployment Guide - Property Comparison Tool

This guide covers deploying the Property Comparison API to **AWS** (EC2/ECS/Lambda) and setting up Google Sheets for user access.

**Note:** This guide focuses on AWS deployment. For Render deployment (legacy), see the archived section below.

---

## Overview

**Architecture:**
```
┌─────────────────────┐      ┌──────────────────────┐      ┌─────────────────────┐
│   Google Sheet      │      │    AWS API            │      │   Google Sheet      │
│  (Input_Properties) │ ───▶ │  /run-comparison     │ ───▶ │ (V0_Comparison_     │
│  - Add URLs         │      │  - Process PENDING   │      │    Results)         │
│  - Set PENDING      │      │  - Run AI analysis   │      │  - View results     │
│  - Click "Run"      │      │  - Update statuses   │      │                     │
└─────────────────────┘      └──────────────────────┘      └─────────────────────┘
```

**User Flow:**
1. User pastes property URLs into `Input_Properties` sheet
2. User sets `Status = PENDING` for rows to process
3. User clicks `Amber AI → Run Comparison` menu
4. Backend processes all PENDING rows
5. Results appear in `V0_Comparison_Results` sheet

---

## Part 1: Google Sheet Setup

### 1.1 Input_Properties Sheet Columns

Ensure your `Input_Properties` sheet has these columns:

| Column | Required | Description |
|--------|----------|-------------|
| `Property_ID` | Yes | Unique ID (e.g., P001, P002) |
| `Amber_URL` | Yes | Amber property URL |
| `UHomes_URL` | Yes | UHomes property URL |
| `Status` | Yes | `PENDING`, `RUNNING`, `DONE`, `FAILED` |
| `last_run_at` | Optional | Auto-filled by backend |
| `error_message` | Optional | Auto-filled on failures |

### 1.2 Add Google Apps Script

1. Open your Google Sheet
2. Go to **Extensions → Apps Script**
3. Delete any existing code
4. Paste the following:

```javascript
// ============================================
// Amber Property Comparison - Apps Script
// ============================================

// CONFIGURATION - Update these values after AWS deployment
const API_URL = 'https://your-api-url.aws.com/run-comparison-json';
const SHARED_SECRET = 'your-shared-secret-here';

/**
 * Adds custom menu when spreadsheet opens
 */
function onOpen() {
  const ui = SpreadsheetApp.getUi();
  ui.createMenu('Amber AI')
    .addItem('🚀 Run Comparison', 'runComparison')
    .addItem('📊 Check API Health', 'checkHealth')
    .addToUi();
}

/**
 * Run comparison for all PENDING properties
 */
function runComparison() {
  const ui = SpreadsheetApp.getUi();
  
  // Confirm before running
  const response = ui.alert(
    'Run Comparison',
    'This will process all PENDING properties. Continue?',
    ui.ButtonSet.YES_NO
  );
  
  if (response !== ui.Button.YES) {
    return;
  }
  
  // Show progress
  const toast = SpreadsheetApp.getActiveSpreadsheet();
  toast.toast('Starting comparison...', 'Amber AI', 5);
  
  try {
    const payload = {
      secret: SHARED_SECRET
    };
    
    const options = {
      method: 'post',
      contentType: 'application/json',
      payload: JSON.stringify(payload),
      muteHttpExceptions: true,
      timeout: 300  // 5 minute timeout for long runs
    };
    
    const response = UrlFetchApp.fetch(RENDER_URL, options);
    const statusCode = response.getResponseCode();
    const responseText = response.getContentText();
    
    if (statusCode === 200) {
      const result = JSON.parse(responseText);
      ui.alert(
        '✅ Comparison Complete',
        `Processed: ${result.processed} properties\n` +
        `Message: ${result.message}\n\n` +
        `Check V0_Comparison_Results sheet for results.`,
        ui.ButtonSet.OK
      );
    } else if (statusCode === 401) {
      ui.alert('❌ Unauthorized', 'Invalid secret. Check your SHARED_SECRET configuration.', ui.ButtonSet.OK);
    } else {
      ui.alert('❌ Error', `Status: ${statusCode}\n${responseText}`, ui.ButtonSet.OK);
    }
    
  } catch (error) {
    ui.alert('❌ Error', `Failed to run comparison:\n${error.message}`, ui.ButtonSet.OK);
  }
}

/**
 * Check if the API is healthy
 */
function checkHealth() {
  const ui = SpreadsheetApp.getUi();
  
  try {
    // Extract base URL from RENDER_URL
    const baseUrl = RENDER_URL.replace('/run-comparison-json', '');
    const healthUrl = baseUrl + '/health';
    
    const response = UrlFetchApp.fetch(healthUrl, {
      method: 'get',
      muteHttpExceptions: true
    });
    
    const statusCode = response.getResponseCode();
    
    if (statusCode === 200) {
      const result = JSON.parse(response.getContentText());
      ui.alert('✅ API Healthy', `Status: ${result.status}\nTimestamp: ${result.timestamp}`, ui.ButtonSet.OK);
    } else {
      ui.alert('⚠️ API Issue', `Status code: ${statusCode}`, ui.ButtonSet.OK);
    }
    
  } catch (error) {
    ui.alert('❌ API Unreachable', `Error: ${error.message}\n\nMake sure the AWS service is running. Check CloudWatch logs for details.`, ui.ButtonSet.OK);
  }
}
```

5. **Update the configuration** at the top:
   - `API_URL`: Your AWS API URL (e.g., `https://api.yourdomain.com/run-comparison-json`)
   - `SHARED_SECRET`: Same secret you set in AWS Secrets Manager or environment variables

6. Click **Save** (Ctrl+S / Cmd+S)

7. Click **Run → onOpen** to test (authorize when prompted)

8. Reload your spreadsheet - you should see `Amber AI` menu

---

## Part 2: Render Deployment

### 2.1 Prerequisites

- GitHub repository with your code
- Render account (free tier works)
- Google Service Account credentials

### 2.2 Prepare Credentials for Render

Since Render can't use a credentials.json file, encode it as base64:

```bash
# On your local machine
cd "/Users/amberuser/Desktop/Property Content Goldmine/AI-POC-s"
cat credentials.json | base64
```

Copy the output - you'll paste this into Render.

### 2.3 Deploy to Render

1. Go to [render.com](https://render.com) and sign in

2. Click **New → Web Service**

3. Connect your GitHub repository

4. Configure the service:
   - **Name**: `amber-property-comparison`
   - **Runtime**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app:app --host 0.0.0.0 --port $PORT`

5. Add **Environment Variables**:

   | Key | Value |
   |-----|-------|
   | `SHARED_SECRET` | Your strong secret (e.g., `a7b3c9d2e5f8...`) |
   | `LLM_PROVIDER` | `openai` |
   | `OPENAI_API_KEY` | Your OpenAI API key |
   | `OPENAI_MODEL` | `gpt-4o` |
   | `GOOGLE_CREDENTIALS_BASE64` | Base64 encoded credentials (from step 2.2) |
   | `SPREADSHEET_NAME` | `Property_Comparison_Data` |

6. Click **Create Web Service**

7. Wait for deployment (first deploy takes ~5 minutes)

8. Note your service URL (e.g., `https://amber-property-comparison.onrender.com`)

### 2.4 Test the Deployment

```bash
# Health check
curl https://your-app.onrender.com/health

# Test run (replace with your values)
curl -X POST "https://your-app.onrender.com/run-comparison?secret=your-secret"
```

---

## Part 3: User Guide

### For Users (Non-Technical)

**To run a property comparison:**

1. **Add Properties**
   - Open the Google Sheet
   - Go to `Input_Properties` tab
   - Add rows with:
     - `Property_ID`: Unique ID (P001, P002, etc.)
     - `Amber_URL`: The Amber property page URL
     - `UHomes_URL`: The UHomes property page URL
     - `Status`: Set to `PENDING`

2. **Run Comparison**
   - Click `Amber AI → Run Comparison` in the menu bar
   - Confirm when prompted
   - Wait for completion (may take a few minutes for multiple properties)

3. **View Results**
   - Go to `V0_Comparison_Results` tab
   - See detailed comparison for each property

**Status meanings:**
- `PENDING` - Ready to be processed
- `RUNNING` - Currently being processed
- `DONE` - Successfully completed
- `FAILED` - Error occurred (check `error_message` column)

---

## Troubleshooting

### "API Unreachable" Error
- Check if AWS service is running (check CloudWatch logs)
- Verify security group allows HTTP/HTTPS traffic
- Check Application Load Balancer health checks
- Try `Amber AI → Check API Health` first

### "Unauthorized" Error
- Verify `SHARED_SECRET` matches in both:
  - AWS environment variables / Secrets Manager
  - Apps Script configuration

### "No pending properties" Message
- Make sure `Status` column contains exactly `PENDING` (case-insensitive)
- Check for extra spaces in the Status cell

### Properties Stuck in "RUNNING"
- The process may have timed out or crashed
- Manually change status back to `PENDING` and try again

### Results Not Appearing
- Check `V0_Comparison_Results` sheet exists
- Verify the property has been scraped first (needs `Content_Extraction` data)

---

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `SHARED_SECRET` | Yes | API authentication secret |
| `LLM_PROVIDER` | Yes | `openai` or `anthropic` |
| `OPENAI_API_KEY` | If using OpenAI | Your OpenAI API key |
| `OPENAI_MODEL` | If using OpenAI | Model name (default: `gpt-4o`) |
| `ANTHROPIC_API_KEY` | If using Anthropic | Your Anthropic API key |
| `GOOGLE_CREDENTIALS_BASE64` | Yes (Lambda) | Base64-encoded service account JSON |
| `GOOGLE_CREDENTIALS_PATH` | Yes (EC2/ECS) | Path to credentials.json file |
| `SPREADSHEET_NAME` | No | Sheet name (default: `Property_Comparison_Data`) |
| `DELAY_MIN` | No | Initial minimum delay (default: 5) |
| `DELAY_MAX` | No | Initial maximum delay (default: 10) |
| `AWS_REGION` | No | AWS region (default: us-east-1) |

---

## Security Notes

1. **Keep SHARED_SECRET secure** - Store in AWS Secrets Manager, don't share publicly
2. **Rotate secrets periodically** - Update both AWS and Apps Script
3. **Service account permissions** - Only share the spreadsheet with the service account email
4. **API keys** - Store in AWS Secrets Manager, never commit to git
5. **IAM Roles** - Use IAM roles for ECS/EC2 instead of access keys when possible
6. **VPC Security** - Use private subnets for ECS tasks, only ALB in public subnet
7. **Rate Limiting** - Adaptive rate limiting enabled by default, monitors and adjusts automatically

---

## Quick Start Checklist

- [ ] Google Sheet has `Input_Properties` with required columns
- [ ] Google Sheet has `Content_Extraction` with scraped data
- [ ] Service account has edit access to the spreadsheet
- [ ] Credentials stored in AWS Secrets Manager or S3 (or base64 for Lambda)
- [ ] AWS service deployed (ECS/EC2/Lambda) with all env vars
- [ ] Security groups configured (allow HTTP/HTTPS)
- [ ] CloudWatch alarms set up for monitoring
- [ ] Apps Script added with correct URL and secret
- [ ] Tested `Check API Health` from sheet menu
- [ ] Tested with one PENDING property
- [ ] Verified adaptive rate limiting is working (check logs)

---

## AWS-Specific Considerations

### ECS Fargate Deployment

**Recommended Configuration:**
- **Memory:** 2GB (minimum), 4GB (recommended)
- **CPU:** 1 vCPU (minimum), 2 vCPU (recommended)
- **Task Count:** 1-5 tasks (auto-scaling based on load)
- **Health Check:** `/health` endpoint, 30s interval

**Auto-Scaling:**
- Scale based on CPU utilization (target: 70%)
- Scale based on memory utilization (target: 80%)
- Scale based on request count (target: 100 requests/minute per task)

### EC2 Deployment

**Recommended Instance Types:**
- **t3.medium:** 2 vCPU, 4GB RAM - Good for low-medium volume
- **t3.large:** 2 vCPU, 8GB RAM - Good for medium-high volume
- **m5.large:** 2 vCPU, 8GB RAM - Better performance, higher cost

**Security:**
- Use security groups to restrict access
- Place instances in private subnets
- Use Application Load Balancer in public subnet
- Enable CloudWatch monitoring

### Lambda Deployment

**Limitations:**
- 15-minute timeout limit
- Cold starts may cause delays
- Memory limits (up to 10GB)
- Not recommended for high-volume scraping

**Configuration:**
- **Memory:** 2048MB (minimum for Selenium)
- **Timeout:** 900 seconds (15 minutes)
- **Environment Variables:** Use Secrets Manager for sensitive data

### CloudWatch Monitoring

**Key Metrics to Monitor:**
- Rate limit events (from adaptive rate limiter)
- API response times
- Error rates (4xx, 5xx)
- Memory/CPU utilization
- Request count

**Alarms:**
- Rate limit frequency > 10/hour
- Error rate > 5%
- Response time > 30 seconds
- Memory utilization > 90%

---

## Support

For issues:
1. Check the troubleshooting section above
2. Check Render logs for backend errors
3. Verify all environment variables are set correctly

