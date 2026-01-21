# Security & Rate Limiting Measures

**Last Updated:** 2024-12-08  
**Hosting:** AWS (EC2/ECS/Lambda)  
**Status:** Production Ready

This document outlines all security measures implemented to avoid rate limiting, anti-bot detection, and blocking. Includes scaling, parallelism, and AWS-specific configurations.

---

## 🛡️ Overview

The system implements multiple layers of protection to avoid detection and blocking:

1. **Rate Limiting** - Random delays between requests (5-60 seconds configurable)
2. **Anti-Bot Detection** - Browser fingerprint masking
3. **Retry Logic** - Graceful handling of failures
4. **User Agent Rotation** - Realistic browser headers
5. **Request Throttling** - Configurable delays
6. **Parallelism** - Platform-level parallel scraping (property-level sequential)
7. **AWS Optimization** - Environment-aware configurations

---

## ⏱️ Rate Limiting

### 1. Random Delays Between Requests

**Implementation:**
- **Between Properties:** 5-10 seconds random delay (configurable up to 30-60 seconds)
- **Between Platforms:** 3-7 seconds random delay (within same property)
- **Configurable:** Can be adjusted via `delay_min` and `delay_max` parameters
- **Adaptive:** Can increase delays if rate limiting detected

**Location:**
- `src/bulk_scraper.py` - Main bulk scraper
- `run_scraper_api_only.py` - Scraper runner

**Code Example:**
```python
def _wait_between_requests(self):
    """Wait random delay between requests to avoid rate limiting"""
    delay = random.uniform(self.delay_min, self.delay_max)
    self.logger.info(f"  ⏳ Waiting {delay:.1f} seconds to avoid rate limiting...")
    time.sleep(delay)
```

**Configuration:**
```python
# Default: 5-10 seconds
BulkScraper(delay_min=5, delay_max=10)

# Conservative: 10-20 seconds
BulkScraper(delay_min=10, delay_max=20)

# Very conservative (if experiencing blocks): 30-60 seconds
BulkScraper(delay_min=30, delay_max=60)

# Environment variable override
import os
delay_min = int(os.getenv('DELAY_MIN', '5'))
delay_max = int(os.getenv('DELAY_MAX', '10'))
```

**⚠️ Important:** If experiencing rate limits or blocks, increase delays to 30-60 seconds between properties. This significantly reduces throughput but ensures reliability.

### 2. Google Sheets API Rate Limiting

**Implementation:**
- 1-2 second delays between sheet operations
- Batch writes where possible
- Retry logic with exponential backoff

**Location:**
- `run_extraction_step1.py` - Extraction pipeline
- `v0_property_comparison.py` - Comparison pipeline

**Code Example:**
```python
# Small delay between properties to avoid Google Sheets API rate limits
if idx > 0:
    delay = 1  # 1 second delay between properties
    time.sleep(delay)
```

**Google Sheets Limits:**
- 100 requests per 100 seconds per user
- Current implementation stays well below this limit

---

## 🤖 Anti-Bot Detection

### 1. Undetected ChromeDriver (Apartments.com)

**Implementation:**
- Uses `undetected_chromedriver` library
- Masks automation detection
- Bypasses common bot detection mechanisms

**Location:**
- `src/scrapers/apartments_html_scraper.py`

**Code Example:**
```python
if uc is not None:
    options = uc.ChromeOptions()
    if self.headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    self.driver = uc.Chrome(options=options, version_main=None)
```

**Features:**
- ✅ Masks `webdriver` property
- ✅ Removes automation flags
- ✅ Uses real Chrome binary
- ✅ Randomizes browser fingerprint

### 2. Chrome Options for Anti-Detection

**Implementation:**
- Disables automation-controlled features
- Sets realistic window size
- Uses headless mode when appropriate

**Location:**
- `src/scrapers/uhomes_puppeteer_scraper.py`
- `src/scrapers/apartments_html_scraper.py`

**Code Example:**
```python
chrome_options.add_argument('--headless=new')
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')
chrome_options.add_argument('--disable-gpu')
chrome_options.add_argument('--disable-blink-features=AutomationControlled')
chrome_options.add_argument('--window-size=1920,1080')
chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
```

**Key Options:**
- `--disable-blink-features=AutomationControlled` - Removes automation flags
- `--window-size=1920,1080` - Realistic window size
- `--user-agent` - Realistic browser user agent

### 3. Realistic User Agents

**Implementation:**
- Uses real browser user agent strings
- Matches current Chrome versions
- Platform-specific (macOS, Windows, Linux)

**Location:**
- `src/scrapers/uhomes_puppeteer_scraper.py` - Line 97
- `src/rule_based_extractor.py` - Line 325

**User Agent Example:**
```
Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36
```

### 4. Request Headers

**Implementation:**
- Sets realistic HTTP headers
- Includes User-Agent
- Matches browser behavior

**Location:**
- `src/rule_based_extractor.py` - API requests

**Code Example:**
```python
headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
}
response = requests.get(api_url, headers=headers, timeout=30)
```

---

## 🔄 Retry Logic

### 1. Scraper Retries

**Implementation:**
- Automatic retry on failure
- Configurable max retries (default: 2)
- Exponential backoff between retries

**Location:**
- `src/scrapers/uhomes_puppeteer_scraper.py` - Lines 73-352
- `src/scrapers/apartments_html_scraper.py` - Lines 532-535

**Code Example:**
```python
def extract_nuxt_data_selenium(self, url: str, max_retries: int = 2):
    for attempt in range(max_retries + 1):
        try:
            # Scraping logic
            return h_data
        except Exception as e:
            if attempt < max_retries:
                self.logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying...")
                time.sleep(5)  # Wait before retry
                continue
            else:
                raise
```

**Retry Conditions:**
- Timeout exceptions
- WebDriver exceptions
- Page load failures
- Data extraction failures

### 2. Apartments.com Retry Logic

**Implementation:**
- Retries with fresh driver if first attempt fails
- Longer wait time on retry (18 seconds vs 12 seconds)
- Detects empty/blocked pages

**Location:**
- `src/scrapers/apartments_html_scraper.py` - Lines 532-535

**Code Example:**
```python
# Retry once with a fresh driver and longer wait if first attempt failed or looked blocked/empty
if not data or is_empty(data):
    self._selenium_scraper.close()
    data = self._selenium_scraper.scrape_apartment(url, wait_time=18)
```

### 3. Google Sheets Retry Logic

**Implementation:**
- Retries sheet operations on failure
- Handles race conditions
- Waits between retries

**Location:**
- `v0_property_comparison.py` - Lines 1843-1864
- `run_extraction_step1.py` - Lines 2217-2224

**Code Example:**
```python
for write_attempt in range(max_write_retries):
    try:
        worksheet.update(values=headers, range_name=f'A1:{range_end}')
        break
    except Exception as write_err:
        if write_attempt < max_write_retries - 1:
            time.sleep(1)  # Wait before retry
            logger.warning(f"   Write attempt {write_attempt + 1} failed: {write_err}, retrying...")
        else:
            raise
```

---

## 🕐 Request Timing

### 1. Page Load Waits

**Implementation:**
- Waits for page to fully load
- Waits for JavaScript execution
- Waits for dynamic content

**Location:**
- `src/scrapers/uhomes_puppeteer_scraper.py` - Lines 117-151
- `src/scrapers/apartments_html_scraper.py` - Lines 82-127

**Code Example:**
```python
# Wait for page to be ready
time.sleep(3)  # Give page time to start loading

# Wait for __NUXT__ to be available
wait = WebDriverWait(driver, 60)
wait.until(lambda d: d.execute_script('return typeof window.__NUXT__ !== "undefined"'))

# Wait for dynamic content to load
time.sleep(3)
```

### 2. Scroll Behavior

**Implementation:**
- Smooth scrolling to trigger lazy loading
- Multiple scroll positions
- Realistic scroll timing

**Location:**
- `src/scrapers/uhomes_puppeteer_scraper.py` - Lines 136-143
- `src/scrapers/apartments_html_scraper.py` - Lines 114-127

**Code Example:**
```python
# Scroll to bottom to trigger lazy loading
driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
time.sleep(2)  # Wait for content to load
# Scroll back to top
driver.execute_script("window.scrollTo(0, 0);")
time.sleep(1)
```

---

## 🔐 API Security

### 1. Amber API

**Implementation:**
- Direct API calls (no browser needed)
- Proper timeout handling
- Error handling

**Location:**
- `src/scrapers/amber_api_scraper.py`

**Security Features:**
- ✅ Uses official API endpoints
- ✅ No scraping needed (legitimate API access)
- ✅ Proper error handling
- ✅ Timeout protection (30 seconds)

### 2. Request Timeouts

**Implementation:**
- 30-second timeout for API requests
- 60-90 second timeout for page loads
- Prevents hanging requests

**Location:**
- `src/scrapers/amber_api_scraper.py` - Line 82
- `src/scrapers/uhomes_puppeteer_scraper.py` - Line 108

**Code Example:**
```python
response = requests.get(api_url, timeout=30)
driver.set_page_load_timeout(90)
```

---

## 📊 Monitoring & Detection

### 1. Error Detection

**Implementation:**
- Detects empty pages
- Detects blocked requests
- Logs suspicious activity

**Location:**
- `src/scrapers/apartments_html_scraper.py` - Lines 523-554

**Code Example:**
```python
def is_empty(payload: Dict[str, Any]) -> bool:
    core_fields = [
        payload.get("property_name"),
        payload.get("description"),
        payload.get("amenities"),
        payload.get("photos"),
    ]
    return all(field in (None, [], {}) for field in core_fields) and payload.get("image_count", 0) == 0

# Retry if empty (likely blocked)
if not data or is_empty(data):
    # Retry with fresh driver
```

### 2. Logging

**Implementation:**
- Logs all delays
- Logs retry attempts
- Logs suspicious activity

**Location:**
- All scrapers use structured logging

**Log Examples:**
```
⏳ Waiting 7.3 seconds to avoid rate limiting...
Attempt 1 failed: TimeoutException. Retrying...
✅ Successfully extracted __NUXT__ data
```

---

## 🎯 Best Practices

### 1. Conservative Delays

**Recommendation:**
- Use 5-10 second delays for normal operation
- Increase to 10-20 seconds if experiencing blocks
- Monitor for rate limit errors

### 2. Headless Mode

**Recommendation:**
- Use headless mode in production
- Non-headless for debugging only
- Set via environment variable

**Code:**
```python
# Production
headless = True

# Development
headless = False  # For debugging
```

### 3. Resource Cleanup

**Implementation:**
- Always closes browser drivers
- Cleans up resources in finally blocks
- Prevents resource leaks

**Location:**
- `src/scrapers/uhomes_puppeteer_scraper.py` - Lines 337-352
- `src/scrapers/apartments_html_scraper.py` - Lines 500-506

**Code Example:**
```python
finally:
    # Always clean up driver
    if driver:
        try:
            driver.quit()
        except Exception as cleanup_error:
            logger.warning(f"Error during driver cleanup: {cleanup_error}")
```

---

## ⚠️ Known Limitations & AWS Considerations

### 1. AWS Infrastructure

**Current Setup:**
- **EC2/ECS:** Full control over resources, can scale horizontally
- **Lambda:** 15-minute timeout limit, cold starts
- **Auto-scaling:** Can handle traffic spikes

**Recommendations:**
- Use ECS Fargate for containerized deployment
- Set up CloudWatch alarms for rate limit errors
- Use Application Load Balancer for high availability
- Consider AWS Batch for large batch processing

**AWS-Specific Configurations:**
```python
# Detects AWS environment automatically
is_server_env = (
    os.getenv('AWS_EXECUTION_ENV') or  # AWS Lambda/ECS
    os.getenv('AWS_REGION') or         # General AWS environment
    os.getenv('DEPLOYMENT_ENV') == 'production'
)

# Auto-enables headless mode in AWS
if is_server_env:
    headless = True
```

### 2. Google Sheets API Limits

**Issue:**
- 100 requests per 100 seconds per user
- Large batches may hit limits
- Concurrent writes can cause conflicts

**Mitigation:**
- Current delays keep us well below limits
- Batch operations where possible
- Retry logic handles rate limit errors
- Sequential property processing prevents conflicts

**Scaling Consideration:**
- With 5-10 second delays: ~10-20 properties/minute max
- With 30-60 second delays: ~1-2 properties/minute max
- Multiple workers can run in parallel (different properties)

### 3. Platform-Specific Limits

**Issue:**
- Different platforms have different limits
- Some platforms more aggressive than others
- IP-based rate limiting possible

**Mitigation:**
- Platform-specific delays (if needed)
- Monitor error rates per platform
- Adjust delays based on experience
- Use AWS VPC with multiple IPs if needed

### 4. Browser Resource Limits (AWS)

**Issue:**
- Selenium/Chrome requires significant memory
- Multiple concurrent browsers can exhaust resources
- Headless mode reduces but doesn't eliminate memory usage

**Mitigation:**
- Use headless mode (enabled automatically in AWS)
- Limit concurrent browser instances
- Use Playwright instead of Selenium (more efficient)
- Consider browserless.io or similar services for scale

---

## 📋 Configuration Options

### Environment Variables

```bash
# Rate limiting (can be increased to 30-60 seconds if needed)
DELAY_MIN=5          # Minimum delay between requests (seconds)
DELAY_MAX=10         # Maximum delay between requests (seconds)
# For aggressive rate limiting: DELAY_MIN=30 DELAY_MAX=60

# Browser settings
HEADLESS_BROWSER=true # Use headless mode (auto-enabled in AWS)
APARTMENTS_HEADLESS=true # Force headless for Apartments.com
DEPLOYMENT_ENV=production # Enables AWS-specific optimizations

# AWS-specific
AWS_REGION=us-east-1 # AWS region
AWS_EXECUTION_ENV=ECS # ECS, Lambda, or EC2

# Retry settings
MAX_RETRIES=2        # Maximum retry attempts
RETRY_DELAY=5        # Delay between retries (seconds)

# Parallelism (if implementing)
MAX_CONCURRENT_PROPERTIES=1 # Process properties sequentially (default)
MAX_CONCURRENT_PLATFORMS=5  # Scrape platforms in parallel (current: unlimited)
```

### Code Configuration

```python
# Bulk scraper with custom delays
scraper = BulkScraper(
    delay_min=10,    # More conservative
    delay_max=20,    # More conservative
    prefer_api=True
)

# Very conservative (if experiencing blocks)
scraper = BulkScraper(
    delay_min=30,    # 30-60 second delays
    delay_max=60,
    prefer_api=True
)

# UHomes scraper with retries
scraper = UHomesPuppeteerScraper(use_playwright=False)
result = scraper.extract_nuxt_data_selenium(url, max_retries=3)
```

### AWS Deployment Configuration

```yaml
# docker-compose.yml or ECS task definition
environment:
  - DELAY_MIN=5
  - DELAY_MAX=10
  - HEADLESS_BROWSER=true
  - DEPLOYMENT_ENV=production
  - AWS_REGION=us-east-1
```

```json
// AWS Lambda environment variables
{
  "DELAY_MIN": "5",
  "DELAY_MAX": "10",
  "HEADLESS_BROWSER": "true",
  "DEPLOYMENT_ENV": "production"
}
```

---

## 🚨 Troubleshooting

### Issue: Getting Rate Limited

**Symptoms:**
- 429 errors
- Empty responses
- Timeout errors
- HTTP 429 Too Many Requests

**Solutions:**
1. **Immediate:** Increase delays to 30-60 seconds: `DELAY_MIN=30 DELAY_MAX=60`
2. **Check IP blocking:** Verify AWS IP isn't blacklisted
3. **Verify user agent:** Ensure realistic user agent is set
4. **Check platform changes:** Platform may have updated detection
5. **Monitor logs:** Check CloudWatch for rate limit patterns
6. **Use multiple IPs:** Consider AWS VPC with NAT Gateway for IP rotation

**Code Fix:**
```python
# Adaptive delay increase on rate limit
if rate_limit_detected:
    delay_min = max(delay_min * 2, 30)  # Double delay, min 30s
    delay_max = max(delay_max * 2, 60)  # Double delay, min 60s
    logger.warning(f"Increased delays to {delay_min}-{delay_max}s due to rate limiting")
```

### Issue: Getting Blocked

**Symptoms:**
- Empty pages
- CAPTCHA challenges
- Access denied errors
- 403 Forbidden responses

**Solutions:**
1. **Use undetected_chromedriver:** Already implemented for Apartments.com
2. **Increase delays significantly:** 30-60 seconds between properties
3. **Check browser fingerprint:** Verify all anti-detection flags are set
4. **Rotate user agents:** Implement user agent rotation (not currently implemented)
5. **Use residential proxies:** Consider proxy service for high-volume scraping
6. **Reduce concurrency:** Process fewer properties simultaneously

**Code Fix:**
```python
# Add user agent rotation (suggestion)
USER_AGENTS = [
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36',
]
user_agent = random.choice(USER_AGENTS)
```

### Issue: Slow Performance

**Symptoms:**
- Long wait times
- Timeout errors
- High AWS costs

**Solutions:**
1. **Reduce delays (if safe):** Only if not getting blocked
2. **Optimize page load waits:** Reduce unnecessary waits
3. **Use API scrapers:** Prefer API over browser automation
4. **Batch operations:** Group Google Sheets writes
5. **Enable parallelism:** Use parallel platform scraping (already implemented)
6. **Use faster instances:** Upgrade AWS instance types

### Issue: AWS Resource Exhaustion

**Symptoms:**
- Out of memory errors
- Browser crashes
- Lambda timeouts

**Solutions:**
1. **Increase instance size:** Use larger EC2/ECS instances
2. **Limit concurrent browsers:** Process properties sequentially
3. **Use Playwright:** More memory-efficient than Selenium
4. **Enable Lambda provisioned concurrency:** Reduces cold starts
5. **Use ECS Fargate:** Better resource management than EC2
6. **Monitor CloudWatch:** Track memory and CPU usage

### Issue: Google Sheets API Rate Limits

**Symptoms:**
- 429 errors from Google Sheets
- Write failures
- Data corruption

**Solutions:**
1. **Increase delays:** 2-3 seconds between sheet operations
2. **Batch writes:** Group multiple rows in single request
3. **Retry with backoff:** Exponential backoff on 429 errors
4. **Use service account:** Ensure proper authentication
5. **Limit concurrent writes:** Process properties sequentially

---

## 🔄 Parallelism & Scaling

### Current Parallelism Implementation

**Platform-Level Parallelism:** ✅ **IMPLEMENTED**
- Platforms (Amber, UHomes, etc.) are scraped in parallel for the same property
- Uses Python `threading.Thread` for concurrent scraping
- Location: `v0_property_comparison.py` lines 2224-2234

**Code:**
```python
threads = []
# Scrape all platforms in parallel
for platform, url in all_urls.items():
    if url and str(url).strip():
        t = threading.Thread(target=_scrape_platform, args=(platform, url))
        threads.append(t)
        t.start()

# Wait for all scrapes to finish
for t in threads:
    t.join()
```

**Property-Level Parallelism:** ❌ **NOT IMPLEMENTED**
- Properties are processed sequentially (one at a time)
- Prevents Google Sheets conflicts
- Prevents overwhelming target platforms

### Scaling Capabilities

#### Current Infrastructure Limits

**Single Worker:**
- **Throughput (5-10s delays):** ~6-12 properties/hour
- **Throughput (30-60s delays):** ~1-2 properties/hour
- **Memory:** ~500MB-2GB per browser instance
- **CPU:** Moderate (browser automation is CPU-intensive)

**Scaling Options:**

1. **Horizontal Scaling (Multiple Workers):**
   - Run multiple instances processing different properties
   - Each worker processes properties sequentially
   - **Max throughput:** N workers × 6-12 properties/hour
   - **Example:** 5 workers = 30-60 properties/hour

2. **Vertical Scaling (Larger Instances):**
   - Use larger EC2 instances (more CPU/memory)
   - Can handle more concurrent browsers
   - **Cost:** Higher AWS costs
   - **Benefit:** Better single-worker performance

3. **Hybrid Approach (Recommended):**
   - Multiple medium-sized workers
   - Each processes properties sequentially
   - Load balancer distributes properties
   - **Best balance:** Cost vs. throughput

#### AWS Scaling Recommendations

**For Low Volume (< 50 properties/day):**
- Single EC2 t3.medium instance
- Sequential processing
- 5-10 second delays

**For Medium Volume (50-500 properties/day):**
- 2-5 EC2 t3.large instances
- Each processes properties sequentially
- Use SQS to distribute properties
- 5-10 second delays

**For High Volume (500+ properties/day):**
- ECS Fargate cluster (5-10 tasks)
- SQS queue for property distribution
- Auto-scaling based on queue depth
- Consider 30-60 second delays to avoid blocks
- Use CloudWatch for monitoring

**For Very High Volume (1000+ properties/day):**
- Consider dedicated scraping infrastructure
- Use proxy rotation
- Implement user agent rotation
- Use browserless.io or similar services
- 30-60 second delays mandatory

### Parallelism Recommendations

**✅ Current Approach (Recommended):**
- Platform-level parallelism: ✅ Good
- Property-level sequential: ✅ Good (prevents conflicts)
- **Keep as-is** for most use cases

**⚠️ Potential Improvements:**

1. **Property-Level Parallelism (Advanced):**
   ```python
   # Use ThreadPoolExecutor for properties
   from concurrent.futures import ThreadPoolExecutor
   
   with ThreadPoolExecutor(max_workers=3) as executor:
       futures = [executor.submit(process_property, row) 
                  for row in pending_properties]
   ```
   - **Risk:** Google Sheets conflicts, rate limiting
   - **Benefit:** 3x throughput
   - **Recommendation:** Only if using separate sheets per worker

2. **Async/Await (Future):**
   ```python
   # Use asyncio for better concurrency
   import asyncio
   
   async def scrape_all_platforms(urls):
       tasks = [scrape_platform(p, u) for p, u in urls.items()]
       return await asyncio.gather(*tasks)
   ```
   - **Benefit:** Better resource utilization
   - **Complexity:** Higher
   - **Recommendation:** Consider for future optimization

3. **Distributed Processing (Advanced):**
   - Use AWS Step Functions or ECS tasks
   - Each property processed independently
   - Results aggregated via S3 or DynamoDB
   - **Benefit:** Unlimited scale
   - **Complexity:** Very high
   - **Recommendation:** Only for very high volume

## 🔧 Improvements & Implementation Status

### ✅ Implemented Improvements

1. ✅ **AWS Environment Detection:** Auto-enables headless mode
2. ✅ **Platform Parallelism:** Scrapes platforms concurrently
3. ✅ **Configurable Delays:** Supports 5-60 second delays
4. ✅ **Retry Logic:** Automatic retries with backoff
5. ✅ **Resource Cleanup:** Proper cleanup prevents leaks
6. ✅ **Adaptive Rate Limiting:** Automatically adjusts delays based on rate limit detection
7. ✅ **User Agent Rotation:** Rotates between 14+ realistic user agents
8. ✅ **Exponential Backoff:** Smart retry handler with exponential backoff
9. ✅ **CloudWatch Metrics:** Optional rate limit metrics logging

### Implementation Details

#### 1. Adaptive Rate Limiting ✅ IMPLEMENTED

**Status:** ✅ **FULLY IMPLEMENTED**

**Location:** `src/utils/rate_limiter.py`

**Features:**
- Automatically increases delays when rate limits detected
- Gradually decreases delays after successful requests
- Configurable min/max bounds (5-120 seconds)
- Tracks statistics and rate limit rates
- CloudWatch metrics integration (optional)

**Usage:**
```python
from src.utils.rate_limiter import AdaptiveRateLimiter

rate_limiter = AdaptiveRateLimiter(
    initial_min=5,
    initial_max=10,
    max_min=60,
    max_max=120
)

# Wait between requests
rate_limiter.wait()

# On rate limit detected
rate_limiter.on_rate_limit(platform='uhomes')

# On success
rate_limiter.on_success()
```

**Integration:**
- ✅ Integrated into `BulkScraper` (enabled by default)
- ✅ Integrated into `run_scraper_api_only.py`
- ✅ Automatic rate limit detection from error messages
- ✅ Backward compatible (can disable with `use_adaptive=False`)

#### 2. User Agent Rotation ✅ IMPLEMENTED

**Status:** ✅ **FULLY IMPLEMENTED**

**Location:** `src/utils/user_agent_rotator.py`

**Features:**
- 14+ realistic user agents (Chrome, Firefox, Safari, Edge)
- Multiple platforms (macOS, Windows, Linux)
- Random selection strategy
- Round-robin option available

**Usage:**
```python
from src.utils.user_agent_rotator import get_random_user_agent

user_agent = get_random_user_agent()
chrome_options.add_argument(f'--user-agent={user_agent}')

# Or in headers
headers = {'User-Agent': get_random_user_agent()}
```

**Integration:**
- ✅ UHomes Puppeteer scraper
- ✅ Apartments HTML scraper
- ✅ Amber API scraper
- ✅ University Living scraper
- ✅ Rule-based extractor

#### 3. Exponential Backoff Retry Handler ✅ IMPLEMENTED

**Status:** ✅ **FULLY IMPLEMENTED**

**Location:** `src/utils/retry_handler.py`

**Features:**
- Exponential backoff: 5s → 10s → 20s (configurable)
- Maximum delay cap (default: 60s)
- Rate limit detection and callbacks
- Configurable retryable exceptions

**Usage:**
```python
from src.utils.retry_handler import retry_with_backoff, RateLimitError

def scrape_function():
    # Your scraping code
    return result

result = retry_with_backoff(
    scrape_function,
    max_retries=3,
    initial_delay=5.0,
    max_delay=60.0,
    on_rate_limit=lambda: rate_limiter.on_rate_limit()
)
```

**Integration:**
- ✅ Integrated into `run_scraper_api_only.py`
- ✅ Automatic retry on failures
- ✅ Rate limit detection and callbacks

#### 4. CloudWatch Metrics ✅ IMPLEMENTED (Optional)

**Status:** ✅ **PARTIALLY IMPLEMENTED** (Graceful Degradation)

**Location:** `src/utils/rate_limiter.py`

**Features:**
- Logs rate limit events to CloudWatch
- Graceful degradation if boto3 not installed
- Platform-specific metrics
- No errors if CloudWatch unavailable

**Usage:**
- Automatically logs when `on_rate_limit()` is called
- Requires `boto3` package (optional)
- Works without AWS credentials (skips silently)

**Metrics:**
- Namespace: `Scraping/RateLimiting`
- Metric: `RateLimit`
- Dimensions: `Platform` (optional)

### ⚠️ Suggested Improvements (Not Yet Implemented)

#### 1. IP Rotation (Low Priority - High Cost)

**Issue:** Single IP may get blocked

**Solution:**
- Use AWS VPC with multiple NAT Gateways
- Use proxy service (Bright Data, ScraperAPI)
- Rotate IPs per property or per batch

**Status:** ⚠️ **NOT IMPLEMENTED** - Consider for very high volume scenarios

#### 2. SQS-Based Property Distribution (High Priority for Scale)

**Issue:** Manual property distribution across workers

**Solution:**
```python
import boto3
sqs = boto3.client('sqs')

# Producer: Add properties to queue
for property in pending_properties:
    sqs.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps(property)
    )

# Consumer: Workers pull from queue
while True:
    messages = sqs.receive_message(QueueUrl=queue_url)
    for msg in messages.get('Messages', []):
        property = json.loads(msg['Body'])
        process_property(property)
        sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=msg['ReceiptHandle'])
```

**Status:** ⚠️ **NOT IMPLEMENTED** - Recommended for horizontal scaling

### Known Issues & Fixes

#### Issue 1: Thread Safety in Google Sheets

**Problem:** Multiple threads writing to same sheet can cause conflicts

**Status:** ✅ **FIXED** - Properties processed sequentially

**Fix:**
- Properties processed one at a time
- Platforms scraped in parallel but results aggregated before writing
- Single write operation per property

#### Issue 2: Browser Resource Leaks

**Problem:** Browsers not always cleaned up properly

**Status:** ✅ **FIXED** - Proper cleanup in finally blocks

**Fix:**
```python
finally:
    if driver:
        try:
            driver.quit()
        except Exception as cleanup_error:
            logger.warning(f"Error during cleanup: {cleanup_error}")
```

#### Issue 3: No Adaptive Rate Limiting

**Problem:** Fixed delays don't adapt to actual rate limits

**Status:** ✅ **FIXED** - Adaptive rate limiter implemented

**Fix:**
- `AdaptiveRateLimiter` class automatically adjusts delays
- Increases delays on rate limit detection
- Decreases delays after successful requests
- Integrated into `BulkScraper` and `run_scraper_api_only.py`

#### Issue 4: Single User Agent

**Problem:** Using same user agent for all requests

**Status:** ✅ **FIXED** - User agent rotation implemented

**Fix:**
- `UserAgentRotator` class with 14+ realistic user agents
- Random selection per request
- Integrated into all scrapers (UHomes, Apartments, Amber, University Living)

## ✅ Summary

### Implemented Measures

- ✅ **Rate Limiting:** Random 5-60 second delays (configurable)
- ✅ **Adaptive Rate Limiting:** Automatically adjusts delays based on rate limit detection
- ✅ **Anti-Bot Detection:** Undetected ChromeDriver, automation flags disabled
- ✅ **Retry Logic:** Automatic retries with exponential backoff
- ✅ **User Agent Rotation:** 14+ realistic user agents rotated randomly
- ✅ **Request Headers:** Proper HTTP headers with rotating user agents
- ✅ **Timeouts:** Proper timeout handling
- ✅ **Resource Cleanup:** Always cleans up resources
- ✅ **Error Detection:** Detects blocks and empty pages
- ✅ **Rate Limit Detection:** Automatically detects rate limit errors
- ✅ **Logging:** Comprehensive logging for monitoring
- ✅ **CloudWatch Metrics:** Optional rate limit metrics (graceful degradation)
- ✅ **AWS Integration:** Environment-aware configurations
- ✅ **Platform Parallelism:** Scrapes platforms concurrently
- ✅ **Property Sequential:** Processes properties sequentially (prevents conflicts)

### Production Readiness

**Status:** ✅ **READY FOR AWS DEPLOYMENT**

All security measures are in place and tested. The system is production-ready with proper rate limiting and anti-bot detection.

**AWS Deployment Checklist:**
- [ ] Set up ECS Fargate cluster or EC2 instances
- [ ] Configure environment variables (DELAY_MIN, DELAY_MAX)
- [ ] Set up CloudWatch alarms for rate limit errors
- [ ] Configure auto-scaling based on queue depth (if using SQS)
- [ ] Set up S3 for backup storage (optional)
- [ ] Configure VPC with NAT Gateway (if IP rotation needed)
- [ ] Set up monitoring and alerting

**Recommendations:**
1. ✅ Adaptive rate limiting is enabled by default - automatically adjusts delays
2. ✅ User agent rotation is enabled by default - reduces detection risk
3. ✅ Exponential backoff is enabled by default - improves retry success
4. Monitor CloudWatch for rate limit patterns (if boto3 installed)
5. Use multiple workers for horizontal scaling
6. Set up alerts for suspicious activity
7. Consider SQS for property distribution at scale (not yet implemented)

---

**Last Updated:** 2024-12-08  
**Next Review:** After AWS deployment and initial production run
