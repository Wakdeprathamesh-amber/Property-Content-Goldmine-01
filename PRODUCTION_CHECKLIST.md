# Production Deployment Checklist

**Date:** 2024-12-08  
**Status:** ✅ **READY FOR PRODUCTION**

---

## Pre-Deployment Checklist

### 🔐 Security (CRITICAL)

- [ ] **Set `SHARED_SECRET` in Render environment variables**
  - [ ] Generate strong random secret (32+ characters)
  - [ ] Use: `openssl rand -hex 32` or similar
  - [ ] Verify secret matches in Google Apps Script
  - [ ] **DO NOT use default value**

- [ ] **Verify all API keys are set:**
  - [ ] `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`
  - [ ] `OPENAI_MODEL` or `ANTHROPIC_MODEL`
  - [ ] `LLM_PROVIDER` (openai or anthropic)
  - [ ] `GOOGLE_CREDENTIALS_BASE64` (base64-encoded service account JSON)

### 📊 Google Sheets Setup

- [ ] **Create production spreadsheet:**
  - [ ] Name: `Property_Comparison_Data` (not DEV)
  - [ ] Run `python3 setup_sheet_headers.py` with production sheet
  - [ ] Share sheet with service account email
  - [ ] Verify service account has edit permissions

- [ ] **Set `SPREADSHEET_NAME` environment variable:**
  - [ ] Value: `Property_Comparison_Data`
  - [ ] Verify in Render dashboard

### 🚀 Deployment

- [ ] **Deploy to Render:**
  - [ ] Push to main branch (or manually deploy)
  - [ ] Verify build succeeds
  - [ ] Check logs for errors

- [ ] **Verify deployment:**
  - [ ] Health check: `curl https://your-app.onrender.com/health`
  - [ ] Should return: `{"status": "healthy", "timestamp": "..."}`
  - [ ] Test endpoint with secret: `curl -X POST "https://your-app.onrender.com/run-comparison?secret=your-secret"`
  - [ ] Verify logs are accessible

### 📝 Google Apps Script

- [ ] **Update Apps Script in production sheet:**
  - [ ] Open production Google Sheet
  - [ ] Go to Extensions → Apps Script
  - [ ] Update `API_URL` to production URL
  - [ ] Update `SHARED_SECRET` to match Render
  - [ ] Save and test

- [ ] **Test Apps Script:**
  - [ ] Test "Check API Health" menu item
  - [ ] Test "Run Comparison" with one property
  - [ ] Verify status updates in sheet

### 🧪 Testing

- [ ] **Test with one property:**
  - [ ] Add property to `Input_Properties` sheet (Status: PENDING)
  - [ ] Run comparison via API or Apps Script
  - [ ] Verify scraping completes (Status: SCRAPED)
  - [ ] Verify extraction completes (Status: EXTRACTED)
  - [ ] Verify comparison completes (Status: DONE)
  - [ ] Check results in `V0_Amber_vs_{Competitor}` sheet

- [ ] **Test error handling:**
  - [ ] Test with invalid URL (should fail gracefully)
  - [ ] Test with missing competitor URL (should handle partial success)
  - [ ] Verify error messages appear in sheet

### 📈 Monitoring Setup

- [ ] **Set up Render monitoring:**
  - [ ] Enable Render monitoring/alerts
  - [ ] Set up alerts for failed comparisons
  - [ ] Monitor API response times
  - [ ] Track error rates

- [ ] **Monitor Google Sheets API:**
  - [ ] Check quota usage (100 requests/100 seconds/user)
  - [ ] Set up alerts if approaching limits
  - [ ] Monitor rate limit events

### ✅ Post-Deployment Verification

- [ ] **First production run:**
  - [ ] Process 1-2 properties
  - [ ] Verify all stages complete successfully
  - [ ] Check logs for any warnings/errors
  - [ ] Verify data quality in output sheets

- [ ] **Monitor for 24-48 hours:**
  - [ ] Check error rates
  - [ ] Verify no resource leaks
  - [ ] Monitor rate limiting behavior
  - [ ] Check extraction accuracy

---

## Environment Variables Reference

### Required Variables

```bash
# Authentication
SHARED_SECRET=<strong-random-secret-32-chars>

# Google Sheets
SPREADSHEET_NAME=Property_Comparison_Data
GOOGLE_CREDENTIALS_BASE64=<base64-encoded-json>

# AI Provider (choose one)
LLM_PROVIDER=openai  # or anthropic
OPENAI_API_KEY=<your-key>  # if using OpenAI
OPENAI_MODEL=gpt-4o  # if using OpenAI
ANTHROPIC_API_KEY=<your-key>  # if using Anthropic
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022  # if using Anthropic
```

### Optional Variables

```bash
# Logging
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR

# Rate Limiting
DELAY_MIN=5  # Minimum delay between requests (seconds)
DELAY_MAX=10  # Maximum delay between requests (seconds)

# Processing Limits
MAX_PROPERTIES_PER_RUN=5  # Limit properties per run (for testing)

# Browser Settings (for Apartments.com scraper)
APARTMENTS_HEADLESS=true  # Force headless mode
```

---

## Quick Test Commands

### Test Health Endpoint
```bash
curl https://your-app.onrender.com/health
```

### Test Comparison Endpoint
```bash
curl -X POST "https://your-app.onrender.com/run-comparison?secret=your-secret"
```

### Test with JSON Body
```bash
curl -X POST "https://your-app.onrender.com/run-comparison-json" \
  -H "Content-Type: application/json" \
  -d '{"secret": "your-secret"}'
```

---

## Troubleshooting

### Health Check Fails
- Check Render logs for errors
- Verify Python version (3.11)
- Check dependencies installed correctly

### Comparison Fails
- Check Google Sheets credentials
- Verify spreadsheet name matches
- Check API keys are set
- Review logs for specific error

### Rate Limiting Issues
- Check rate limiter statistics in logs
- Adjust `DELAY_MIN` and `DELAY_MAX` if needed
- Monitor CloudWatch metrics (if available)

### Extraction Accuracy Issues
- Check AI API keys are valid
- Verify model names are correct
- Review extraction logs for confidence scores
- Check rule-based extraction results

---

## Support

For issues or questions:
1. Check logs in Render dashboard
2. Review error messages in Google Sheets
3. Check documentation in `docs/` folder
4. Verify environment variables are set correctly

---

**Status:** ✅ **READY FOR PRODUCTION**  
**Last Updated:** 2024-12-08
