# Scaling Guide: Property Scraping & Processing

**Last Updated:** 2024-12-08  
**Status:** Production Ready

This guide explains how to scale the property scraping and processing pipeline, including current limits, how to increase them, consequences, and best practices.

---

## 📊 Current Configuration

### No Hard Limit
**Good news:** There is **NO hard-coded limit of 5 properties** in the codebase. The system will process all properties with `Status = 'pending'` in the `Input_Properties` sheet.

### Current Rate Limiting
- **Between Properties:** 5-10 seconds (random)
- **Between Platforms (same property):** 3-7 seconds (random)
- **Adaptive:** Automatically increases if rate limits detected (up to 60-120 seconds)

### Current Throughput Estimate
- **Per Property:** ~2-3 platforms × (scrape time + 3-7s delay) = ~30-60 seconds
- **Between Properties:** 5-10 seconds delay
- **Total per Property:** ~35-70 seconds
- **Estimated Throughput:** ~50-100 properties per hour (conservative)

---

## 🚀 How to Scale

### 1. Increase Batch Size (No Code Changes Needed)

**Current:** Processes all `pending` properties  
**To Scale:** Simply add more properties to `Input_Properties` with `Status = 'pending'`

**Example:**
```python
# The system will automatically process all pending properties
# No limit - add 10, 50, 100, or 1000+ properties
```

### 2. Adjust Rate Limiting Delays

**Location:** `run_scraper_api_only.py` or `src/bulk_scraper.py`

**Current Settings:**
```python
# Default delays
delay_min = 5  # seconds
delay_max = 10  # seconds
```

**To Scale Faster (More Aggressive):**
```python
# Faster scraping (higher risk of rate limits)
delay_min = 3
delay_max = 7

# Or via environment variables
export DELAY_MIN=3
export DELAY_MAX=7
```

**To Scale Slower (More Conservative):**
```python
# Slower scraping (lower risk of rate limits)
delay_min = 10
delay_max = 20

# Or via environment variables
export DELAY_MIN=10
export DELAY_MAX=20
```

### 3. Use Adaptive Rate Limiting (Recommended)

**Already Enabled:** The system uses `AdaptiveRateLimiter` by default.

**How It Works:**
- Starts with 5-10 second delays
- **Increases** delays if rate limits detected (up to 60-120 seconds)
- **Decreases** delays after 10 successful requests (back to 5-10 seconds)

**Configuration:**
```python
# In run_scraper_api_only.py or bulk_scraper.py
rate_limiter = AdaptiveRateLimiter(
    initial_min=5,      # Start with 5 seconds
    initial_max=10,     # Start with 10 seconds
    max_min=60,         # Max 60 seconds if rate limited
    max_max=120,        # Max 120 seconds if rate limited
    decrease_after_successes=10  # Decrease after 10 successes
)
```

---

## ⚠️ Consequences of Scaling

### 1. Rate Limiting Risks

**What Happens:**
- Websites may detect automated scraping
- HTTP 429 (Too Many Requests) errors
- Temporary IP blocks
- CAPTCHA challenges

**Mitigation:**
- ✅ Adaptive rate limiting (already implemented)
- ✅ Random delays between requests
- ✅ Retry logic with exponential backoff
- ✅ User agent rotation

### 2. Google Sheets API Limits

**Current Limits:**
- 100 requests per 100 seconds per user
- 2 million cells per sheet
- 10 million cells per spreadsheet

**Current Usage:**
- ~2-3 requests per property (read + write)
- Well below limits for reasonable batch sizes

**At Scale (1000+ properties):**
- May need to batch writes
- Consider using batch update API
- Monitor quota usage

### 3. Processing Time

**Current Estimates:**
- **10 properties:** ~6-12 minutes
- **50 properties:** ~30-60 minutes
- **100 properties:** ~1-2 hours
- **500 properties:** ~5-10 hours
- **1000 properties:** ~10-20 hours

**Factors:**
- Number of platforms per property
- Network latency
- Rate limiting delays
- Retry attempts

### 4. Resource Usage

**Memory:**
- Each property: ~10-50 MB (depending on content size)
- 100 properties: ~1-5 GB
- 1000 properties: ~10-50 GB

**CPU:**
- Moderate (mostly I/O bound)
- Browser automation (Puppeteer/Selenium) uses more CPU

**Network:**
- ~1-5 MB per property (depending on content)
- 100 properties: ~100-500 MB
- 1000 properties: ~1-5 GB

---

## ✅ Things to Ensure for Scaling

### 1. Rate Limiting Configuration

**Must Have:**
- ✅ Adaptive rate limiting enabled
- ✅ Minimum delays between requests (3-5 seconds)
- ✅ Random delays (not fixed patterns)
- ✅ Retry logic with exponential backoff

**Recommended:**
- Start conservative (5-10 seconds)
- Monitor for rate limits
- Adjust based on results

### 2. Error Handling

**Must Have:**
- ✅ Retry logic for transient failures
- ✅ Graceful degradation (partial success)
- ✅ Status tracking in Google Sheets
- ✅ Error logging

**Current Implementation:**
- ✅ Retry with exponential backoff (2 retries)
- ✅ Status tracking: `pending` → `processing` → `scraped`/`partial`/`failed`
- ✅ Error logging to console and files

### 3. Monitoring

**Must Have:**
- ✅ Status tracking in `Input_Properties` sheet
- ✅ Error logging
- ✅ Rate limit detection

**Recommended:**
- Monitor `Input_Properties` sheet for status updates
- Check logs for rate limit warnings
- Track success/failure rates

### 4. Backup & Recovery

**Must Have:**
- ✅ Local backup files (`scraped_data_backup/`, `scraped_json_backup/`)
- ✅ Google Sheets as primary storage
- ✅ Status tracking for resume capability

**Current Implementation:**
- ✅ Full markdown backups per property
- ✅ Raw JSON backups per property
- ✅ Status tracking allows resuming failed properties

### 5. Google Sheets Management

**Must Have:**
- ✅ Headers properly set up
- ✅ Sufficient sheet capacity
- ✅ Proper permissions

**Recommended:**
- Run `setup_sheet_headers.py` before large batches
- Monitor sheet size (2M cells limit)
- Consider splitting into multiple sheets if needed

---

## 📈 Recommended Scaling Strategy

### Phase 1: Small Batch (10-20 properties)
**Delays:** 5-10 seconds  
**Risk:** Low  
**Time:** ~10-20 minutes  
**Purpose:** Test and validate

### Phase 2: Medium Batch (50-100 properties)
**Delays:** 5-10 seconds (adaptive)  
**Risk:** Low-Medium  
**Time:** ~1-2 hours  
**Purpose:** Production runs

### Phase 3: Large Batch (200-500 properties)
**Delays:** 5-10 seconds (adaptive, may increase to 10-20s)  
**Risk:** Medium  
**Time:** ~5-10 hours  
**Purpose:** Bulk processing

### Phase 4: Very Large Batch (1000+ properties)
**Delays:** 10-20 seconds (start conservative)  
**Risk:** Medium-High  
**Time:** ~10-20 hours  
**Purpose:** Full database refresh

**Recommendation:** Process in smaller batches (100-200 properties) rather than one massive batch.

---

## 🔧 Configuration Examples

### Conservative (Low Risk)
```python
# In run_scraper_api_only.py
rate_limiter = AdaptiveRateLimiter(
    initial_min=10,
    initial_max=20,
    max_min=60,
    max_max=120
)
```

### Balanced (Recommended)
```python
# Default - already implemented
rate_limiter = AdaptiveRateLimiter(
    initial_min=5,
    initial_max=10,
    max_min=60,
    max_max=120
)
```

### Aggressive (Higher Risk)
```python
# Faster but higher risk of rate limits
rate_limiter = AdaptiveRateLimiter(
    initial_min=3,
    initial_max=7,
    max_min=30,
    max_max=60
)
```

---

## 📊 Monitoring & Metrics

### Key Metrics to Track

1. **Success Rate**
   - Fully scraped: `Status = 'scraped'`
   - Partial: `Status = 'partial'`
   - Failed: `Status = 'failed'`

2. **Rate Limit Events**
   - Check logs for "Rate limit detected"
   - Monitor adaptive delay increases

3. **Processing Time**
   - Time per property
   - Total batch time

4. **Error Types**
   - Network errors
   - Rate limit errors
   - Parsing errors

### How to Monitor

**Google Sheets:**
- Check `Input_Properties` sheet for status
- Filter by `Status` column
- Count `scraped` vs `failed`

**Logs:**
- Look for rate limit warnings
- Check error messages
- Monitor delay adjustments

---

## 🎯 Efficient Scaling Limits

### Recommended Maximums

**Per Run:**
- **Conservative:** 50-100 properties
- **Balanced:** 100-200 properties
- **Aggressive:** 200-500 properties

**Per Day:**
- **Conservative:** 200-500 properties
- **Balanced:** 500-1000 properties
- **Aggressive:** 1000-2000 properties

**Factors:**
- Number of platforms per property
- Rate limiting tolerance
- Available time window
- Error recovery needs

### Why These Limits?

1. **Google Sheets API:** 100 requests/100 seconds = ~3600 requests/hour
   - At 2-3 requests per property = ~1200-1800 properties/hour theoretical max
   - Practical limit: ~500-1000 properties/hour (with delays)

2. **Rate Limiting:** Most sites allow ~60-120 requests/hour from same IP
   - At 2-3 platforms per property = ~20-60 properties/hour
   - With delays and retries: ~50-100 properties/hour practical

3. **Processing Time:** Each property takes ~30-60 seconds
   - 100 properties = ~1-2 hours
   - 500 properties = ~5-10 hours
   - 1000 properties = ~10-20 hours

---

## 🚨 Warning Signs

### When to Slow Down

1. **Rate Limit Errors Increase**
   - If seeing 429 errors frequently
   - Increase delays to 10-20 seconds

2. **Success Rate Drops**
   - If success rate < 80%
   - Check error logs
   - Increase delays

3. **IP Blocks**
   - If getting blocked
   - Stop immediately
   - Wait 1-24 hours
   - Increase delays significantly (30-60 seconds)

4. **Google Sheets Errors**
   - If hitting quota limits
   - Reduce batch size
   - Add delays between sheet operations

---

## 💡 Best Practices

1. **Start Small:** Test with 10-20 properties first
2. **Monitor Closely:** Watch for rate limits and errors
3. **Adjust Gradually:** Increase batch size slowly
4. **Use Adaptive Limiting:** Let the system adjust automatically
5. **Process in Batches:** Don't try to process everything at once
6. **Have Recovery Plan:** Track status for resume capability
7. **Backup Data:** Local backups are already implemented

---

## 🔄 Resuming Failed Runs

**Current Implementation:**
- Properties with `Status = 'pending'` or `'failed'` will be retried
- Properties with `Status = 'scraped'` will be skipped

**To Resume:**
1. Check `Input_Properties` sheet
2. Find properties with `Status = 'failed'` or `'partial'`
3. Change status to `'pending'`
4. Re-run the scraper

**Or:**
- Just re-run - the system will skip already-scraped properties

---

## 📝 Summary

**Current State:**
- ✅ No hard limit - processes all pending properties
- ✅ Adaptive rate limiting enabled
- ✅ Retry logic implemented
- ✅ Status tracking for resume capability
- ✅ Local backups for recovery

**To Scale:**
1. Add more properties to `Input_Properties` with `Status = 'pending'`
2. Adjust delays if needed (via environment variables or code)
3. Monitor for rate limits and errors
4. Process in batches for large volumes

**Recommended Approach:**
- Start with 50-100 properties per run
- Monitor success rate and rate limits
- Gradually increase if stable
- Use adaptive rate limiting (already enabled)
- Process in batches for 500+ properties

**Maximum Efficient Scale:**
- **Per Run:** 100-200 properties (balanced)
- **Per Day:** 500-1000 properties (balanced)
- **Can Scale Higher:** With increased delays and monitoring
