# Platform Discovery Tool Guide

## Overview

The Platform Discovery Tool analyzes competitor property pages to assess scraping feasibility, accuracy potential, and implementation difficulty.

---

## Quick Start

### 1. Analyze a Single Property URL

```bash
python3 analyze_competitors.py https://uniacco.com/property/12345
```

This will:
- Detect the platform
- Analyze HTML structure
- Check for JavaScript state variables
- Look for API endpoints
- Assess anti-scraping measures
- Generate feasibility score and recommendations

### 2. Analyze Multiple Platforms

Create a JSON file with property URLs:

```json
{
  "urls": {
    "uniacco": "https://uniacco.com/property/12345",
    "universityliving": "https://www.universityliving.com/property/67890",
    "casita": "https://www.casita.com/property/abc123"
  }
}
```

Then run:

```bash
python3 analyze_competitors.py --config competitor_urls.json
```

### 3. Analyze All Platforms (with sample URLs)

```bash
python3 analyze_competitors.py --all
```

**Note:** Update `analyze_competitors.py` with actual property URLs first.

---

## What It Analyzes

### 1. Data Sources
- ✅ JavaScript state variables (`__NUXT__`, `__NEXT_DATA__`, `__INITIAL_STATE__`, etc.)
- ✅ API endpoints (GraphQL, REST)
- ✅ Structured HTML (data attributes, JSON-LD)
- ✅ Framework detection (React, Vue, Next.js, Nuxt.js)

### 2. Anti-Scraping Measures
- ⚠️ Cloudflare protection
- ⚠️ CAPTCHA challenges
- ⚠️ Rate limiting
- ⚠️ Bot detection

### 3. Technical Details
- Framework type
- HTML structure
- Data attributes
- Structured data (JSON-LD)

---

## Output

### Console Output

```
📊 Analysis Results for UniAcco
============================================================

✅ Feasibility Score: 85/100
📈 Difficulty: MEDIUM
🎯 Accuracy Potential: 85%
📦 Data Source: js_state
🔧 Recommended Method: Extract from __NEXT_DATA__

📡 Data Sources Found:
  ✅ JavaScript State: __NEXT_DATA__
  ✅ API Endpoints: Found
     Sample endpoints: ['/api/properties', '/graphql']

🔍 Technical Details:
  Framework: Next.js
  ⚠️  Anti-Scraping Measures:
     - Cloudflare Protection

💡 Recommendations:
  1. ✅ UniAcco has structured JS data (__NEXT_DATA__). Use browser automation to extract (similar to UHomes). Estimated accuracy: 85%

💾 Full analysis saved to: analysis_uniacco.json
```

### JSON Output

The tool saves detailed analysis to JSON files:

- `analysis_{platform}.json` - Individual platform analysis
- `competitor_priority_report.json` - Priority report (when analyzing multiple)

---

## Understanding the Scores

### Feasibility Score (0-100)

- **80-100:** Easy - Structured data available (API or JS state)
- **60-79:** Medium - Requires browser automation, some structured data
- **40-59:** Hard - Heavy DOM parsing, anti-scraping measures
- **0-39:** Very Hard - Strong anti-scraping, not recommended

### Accuracy Potential (0-100%)

- **90-100%:** API or structured JS data (like UHomes)
- **75-89%:** Structured HTML/data attributes
- **60-74%:** DOM parsing with good selectors
- **<60%:** Complex DOM parsing, unreliable

### Difficulty Levels

- **easy:** Similar to UHomes (structured data)
- **medium:** Requires browser automation
- **hard:** Heavy DOM parsing, anti-scraping
- **very_hard:** Strong anti-scraping, consider API service

---

## Priority Report

When analyzing multiple platforms, the tool generates a priority report:

```
🎯 Priority Order:
============================================================

1. UniAcco (uniacco)
   Score: 85/100 | Difficulty: medium
   Accuracy Potential: 85%
   Estimated Effort: 2 weeks
   Phase: Phase 1 (High Priority)
   Data Source: js_state
   💡 ✅ UniAcco has structured JS data (__NEXT_DATA__)...

2. University Living (universityliving)
   Score: 75/100 | Difficulty: medium
   Accuracy Potential: 80%
   Estimated Effort: 2 weeks
   Phase: Phase 1 (High Priority)
   Data Source: js_state
   💡 ✅ University Living has structured JS data...
```

---

## How to Get Property URLs

### Method 1: Manual Discovery

1. Go to competitor website
2. Search for a property
3. Open property page
4. Copy the URL

### Method 2: Search Results

1. Search for properties on competitor site
2. Right-click on property → Copy link
3. Use that URL for analysis

### Method 3: Sample Properties

Use properties you already know exist:
- Properties you've compared manually
- Properties from your database
- Public property listings

---

## Interpreting Results

### High Score (80-100) = Easy

**What it means:**
- Structured data available (API or JS state)
- Similar to UHomes scraping
- High accuracy potential (85-95%)

**Next steps:**
- Create scraper similar to UHomes
- Extract from JS state variable
- Map data to our 10 sections

### Medium Score (60-79) = Medium

**What it means:**
- Requires browser automation
- Some structured data available
- Good accuracy potential (70-85%)

**Next steps:**
- Use browser automation (Selenium/Playwright)
- Extract structured data or parse DOM
- May need API reverse engineering

### Low Score (40-59) = Hard

**What it means:**
- Heavy DOM parsing required
- Anti-scraping measures present
- Moderate accuracy potential (60-75%)

**Next steps:**
- Consider if worth the effort
- May need proxy rotation
- Consider API service alternative

### Very Low Score (0-39) = Very Hard

**What it means:**
- Strong anti-scraping
- Complex structure
- Low accuracy potential (<60%)

**Next steps:**
- Consider using scraping API service
- Or skip if not critical
- May require significant resources

---

## Troubleshooting

### "Failed to fetch page"

**Possible causes:**
- URL is incorrect
- Website requires authentication
- Anti-scraping blocking requests
- Network issues

**Solutions:**
- Verify URL is correct
- Try in browser first
- May need browser automation

### "Unknown platform"

**Possible causes:**
- URL doesn't match known platforms
- New platform not in registry

**Solutions:**
- Check URL format
- Add platform to `PLATFORMS` dict in `platform_discovery.py`

### "No JS state variables found"

**What it means:**
- Platform doesn't use common JS state patterns
- May require DOM parsing
- May have API endpoints (check Network tab)

**Next steps:**
- Check Network tab in browser DevTools
- Look for API calls
- Consider DOM parsing approach

---

## Best Practices

1. **Test Multiple Properties**
   - Don't rely on single property
   - Test 3-5 properties per platform
   - Look for consistency

2. **Validate in Browser**
   - Always check in browser DevTools
   - Verify data sources manually
   - Confirm accuracy estimates

3. **Check Network Tab**
   - Look for API endpoints
   - Check for GraphQL queries
   - Identify data sources

4. **Document Findings**
   - Save analysis JSON files
   - Note any special cases
   - Document data structure

---

## Example Workflow

```bash
# 1. Get property URLs
# (Manually find URLs from competitor sites)

# 2. Create config file
cat > urls.json << EOF
{
  "urls": {
    "uniacco": "https://uniacco.com/property/12345",
    "universityliving": "https://www.universityliving.com/property/67890"
  }
}
EOF

# 3. Run analysis
python3 analyze_competitors.py --config urls.json

# 4. Review results
cat competitor_priority_report.json | jq '.priority_order'

# 5. Start implementation based on priority
```

---

## Next Steps After Analysis

1. **Review Priority Report**
   - Check feasibility scores
   - Review recommendations
   - Plan implementation order

2. **Validate Findings**
   - Open property pages manually
   - Verify data sources
   - Test extraction manually

3. **Start Implementation**
   - Begin with highest priority platform
   - Follow recommendations
   - Test with sample properties

4. **Iterate**
   - Measure accuracy
   - Refine extraction logic
   - Move to next platform

---

## Files Created

- `analysis_{platform}.json` - Individual platform analysis
- `competitor_priority_report.json` - Priority report (multi-platform)

---

**Last Updated:** December 2024

