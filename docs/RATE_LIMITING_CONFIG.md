# Rate Limiting Configuration Guide

**Last Updated:** 2024-12-08  
**Status:** Production Ready

This guide explains how to configure delays between properties to avoid rate limiting and IP blocks.

---

## ⏱️ Current Timing Configuration

### Between Properties (Same Platform Gap)

**Current Default:**
- **5-10 seconds** (random) between properties
- This means when scraping Property 1 → Property 2, both hitting the same platform (e.g., Amber), the gap is approximately:
  - Property 1: Scrape Amber (~10s) → Wait 3-7s → Scrape other platforms → Wait 5-10s → Property 2: Scrape Amber
  - **Total gap: ~28-37 seconds** (can be shorter with fewer platforms)

**Is 60 seconds better?**
✅ **YES!** 60 seconds is a safer, more conservative gap that:
- ✅ Reduces rate limit risk significantly
- ✅ Looks more human-like (real users don't scrape every 30 seconds)
- ✅ Safer for production use
- ✅ Helps avoid IP blocks

---

## 🔧 How to Configure 60-Second Gaps

### Option 1: Environment Variables (Recommended)

**For AWS/Render Deployment:**
```bash
# In your .env file or environment variables
DELAY_MIN=60   # Minimum 60 seconds between properties
DELAY_MAX=90   # Maximum 90 seconds between properties (adds randomness)
```

**For Local Testing:**
```bash
export DELAY_MIN=60
export DELAY_MAX=90
python3 run_scraper_api_only.py
```

### Option 2: Direct Code Configuration

**In `run_scraper_api_only.py` (line ~335):**
```python
# Change from:
delay_min = int(os.getenv('DELAY_MIN', '5'))
delay_max = int(os.getenv('DELAY_MAX', '10'))

# To:
delay_min = int(os.getenv('DELAY_MIN', '60'))  # Default 60 seconds
delay_max = int(os.getenv('DELAY_MAX', '90'))  # Default 90 seconds
```

---

## 📊 Timing Comparison

### Current (5-10 seconds)
- **Gap between same platform:** ~28-37 seconds
- **Properties per hour:** ~50-100
- **Risk level:** Medium
- **Use case:** Development, testing

### Recommended (60-90 seconds)
- **Gap between same platform:** ~80-120 seconds (1.3-2 minutes)
- **Properties per hour:** ~20-30
- **Risk level:** Low
- **Use case:** Production, large batches

### Very Conservative (120-180 seconds)
- **Gap between same platform:** ~2-3 minutes
- **Properties per hour:** ~10-15
- **Risk level:** Very Low
- **Use case:** Critical production, avoiding any risk

---

## 🎯 Recommended Configuration by Use Case

### Development/Testing
```bash
DELAY_MIN=5
DELAY_MAX=10
```
- Fast iteration
- Acceptable risk for testing

### Production (Balanced)
```bash
DELAY_MIN=60
DELAY_MAX=90
```
- **Recommended for most production use**
- Good balance of speed and safety
- ~20-30 properties/hour

### Production (Very Safe)
```bash
DELAY_MIN=120
DELAY_MAX=180
```
- Maximum safety
- ~10-15 properties/hour
- Use when rate limits are a concern

### Production (Aggressive - Not Recommended)
```bash
DELAY_MIN=3
DELAY_MAX=7
```
- Fastest but highest risk
- Only if you have explicit permission or are willing to accept blocks

---

## 🔄 Adaptive Rate Limiting

The system uses **adaptive rate limiting** which automatically adjusts delays:

**How It Works:**
1. Starts with your configured delays (e.g., 60-90 seconds)
2. **Increases** delays if rate limits detected (up to 60-120 seconds)
3. **Decreases** delays after 10 successful requests (back to your configured range)

**Configuration:**
```python
rate_limiter = AdaptiveRateLimiter(
    initial_min=60,      # Start with 60 seconds
    initial_max=90,      # Start with 90 seconds
    max_min=120,         # Can increase to 120 seconds if rate limited
    max_max=180,         # Can increase to 180 seconds if rate limited
    decrease_after_successes=10  # Decrease after 10 successes
)
```

**Benefits:**
- Automatically adapts to rate limit detection
- Reduces delays when safe
- Increases delays when needed

---

## 📈 Impact on Processing Time

### With 60-90 Second Delays

**Per Property:**
- Scraping time: ~30-60 seconds (depends on platforms)
- Delay between properties: 60-90 seconds
- **Total per property: ~90-150 seconds (1.5-2.5 minutes)**

**Batch Processing:**
- **10 properties:** ~15-25 minutes
- **20 properties:** ~30-50 minutes
- **50 properties:** ~1.25-2 hours
- **100 properties:** ~2.5-4 hours

### Comparison with 5-10 Second Delays

| Properties | 5-10s Delays | 60-90s Delays | Difference |
|------------|--------------|---------------|------------|
| 10 | ~6-12 min | ~15-25 min | +9-13 min |
| 20 | ~12-24 min | ~30-50 min | +18-26 min |
| 50 | ~30-60 min | ~1.25-2 hr | +35-60 min |
| 100 | ~1-2 hr | ~2.5-4 hr | +1.5-2 hr |

**Trade-off:** Slower processing but much safer and more reliable.

---

## ⚠️ Important Considerations

### 1. Platform-Specific Limits

Different platforms have different rate limits:
- **Amber API:** Generally more lenient (but still respect limits)
- **UHomes:** May have stricter limits
- **University Living:** Varies
- **Apartments.com:** Very strict (may need longer delays)

### 2. IP-Based Limits

Rate limits are often **IP-based**:
- Same IP hitting same platform repeatedly = higher risk
- 60-second gaps help avoid detection
- Consider using proxies for very large batches (not currently implemented)

### 3. Time of Day

Some platforms have different limits at different times:
- Off-peak hours (night/weekends) may be more lenient
- Peak hours may have stricter limits

### 4. Error Recovery

If you get rate limited:
- The adaptive rate limiter will automatically increase delays
- Failed properties can be retried later
- Check the `Status` column in Google Sheets

---

## ✅ Best Practices

1. **Start Conservative:** Use 60-90 seconds for production
2. **Monitor Closely:** Watch for rate limit errors in logs
3. **Adjust Based on Results:** If no rate limits, can reduce slightly
4. **Use Adaptive Limiting:** Let the system adjust automatically
5. **Process in Batches:** Don't try to process 1000 properties at once
6. **Have Recovery Plan:** Track status for resume capability

---

## 🚨 Warning Signs

### When to Increase Delays

1. **Rate Limit Errors Increase**
   - Seeing 429 errors frequently
   - Increase to 120-180 seconds

2. **Success Rate Drops**
   - Success rate < 80%
   - Check error logs
   - Increase delays

3. **IP Blocks**
   - Getting blocked
   - Stop immediately
   - Wait 1-24 hours
   - Increase to 180-300 seconds

---

## 📝 Summary

**Current Default:** 5-10 seconds (gaps of ~28-37 seconds between same platform)

**Recommended for Production:** 60-90 seconds (gaps of ~80-120 seconds)

**To Configure:**
```bash
export DELAY_MIN=60
export DELAY_MAX=90
```

**Impact:** Slower processing (~20-30 properties/hour) but much safer and more reliable.

**Bottom Line:** 60 seconds is indeed a good gap for hitting the same platform repeatedly. It's safer, more human-like, and reduces risk of rate limits and IP blocks.
