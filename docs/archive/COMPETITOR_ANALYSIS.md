# Competitor Platform Scraping Analysis

## Overview

This document analyzes competitor platforms to assess scraping feasibility, accuracy potential, and implementation priority.

**Analysis Date:** December 2024  
**Analysis Method:** HTML structure analysis, JavaScript state detection, API endpoint discovery

---

## Competitor Platforms

1. **Casita** - https://www.casita.com/
2. **University Living** - https://www.universityliving.com/
3. **UniAcco** - https://uniacco.com/
4. **UHomes** - https://en.uhomes.com/ (✅ Already implemented)
5. **Apartments.com** - https://www.apartments.com/
6. **Student.com** - https://www.student.com/
7. **StudentCrowd** - http://studentcrowd.com/
8. **Accommodation for Students** - https://www.accommodationforstudents.com/

---

## Analysis Methodology

### Scoring Criteria

**Feasibility Score (0-100):**
- **80-100:** Easy - Structured data available (API or JS state)
- **60-79:** Medium - Requires browser automation, some structured data
- **40-59:** Hard - Heavy DOM parsing, anti-scraping measures
- **0-39:** Very Hard - Strong anti-scraping, not recommended

**Accuracy Potential (0-100):**
- **90-100%:** API or structured JS data (like UHomes)
- **75-89%:** Structured HTML/data attributes
- **60-74%:** DOM parsing with good selectors
- **<60%:** Complex DOM parsing, unreliable

---

## Platform Analysis

### 1. UHomes ✅ (Baseline)

**Status:** ✅ Already Implemented

**Data Source:** `window.__NUXT__` (Nuxt.js)

**Accuracy:** 95-98%

**Why It's Accurate:**
- All property data stored in `window.__NUXT__.data[0].hData`
- Complete structured JSON with all 10 sections
- Accurate counts from `count` fields
- No HTML parsing needed

**Scraping Method:** Browser automation (Selenium/Playwright) → Extract `__NUXT__`

---

### 2. UniAcco

**Website:** https://uniacco.com/

**Estimated Feasibility Score:** 75-85/100  
**Estimated Accuracy:** 80-90%  
**Difficulty:** Medium  
**Estimated Effort:** 2-3 weeks

**Analysis:**
- **Framework:** Likely Next.js (React-based)
- **Expected Data Source:** `window.__NEXT_DATA__` (Next.js pattern)
- **Structure:** Similar to UHomes (SPA with server-side rendering)

**Why It Should Be Accurate:**
- Next.js stores page data in `window.__NEXT_DATA__`
- Similar architecture to UHomes (Nuxt.js)
- Should have complete property data in structured format

**Scraping Approach:**
```python
1. Use browser automation (Selenium/Playwright)
2. Extract window.__NEXT_DATA__
3. Parse property data from JSON structure
4. Map to our 10 sections
```

**Challenges:**
- Data structure may differ from UHomes
- May need to reverse engineer JSON structure
- Moderate anti-scraping (Cloudflare possible)

**Recommendation:** ✅ **HIGH PRIORITY** - Similar to UHomes, high accuracy potential

---

### 3. University Living

**Website:** https://www.universityliving.com/

**Estimated Feasibility Score:** 70-80/100  
**Estimated Accuracy:** 75-85%  
**Difficulty:** Medium  
**Estimated Effort:** 2-3 weeks

**Analysis:**
- **Framework:** Likely React SPA
- **Expected Data Source:** `window.__INITIAL_STATE__` or API calls
- **Structure:** Modern React application

**Why It Should Be Accurate:**
- React apps often store initial state in window object
- May have GraphQL/REST API endpoints
- Structured data likely available

**Scraping Approach:**
```python
# Strategy 1: Check for JS state
1. Extract window.__INITIAL_STATE__ or window.__APOLLO_STATE__
2. Parse property data

# Strategy 2: Reverse engineer API
1. Monitor Network tab for API calls
2. Replicate API requests directly
3. Higher accuracy, faster than browser automation
```

**Challenges:**
- May require API reverse engineering
- Data structure discovery needed
- Moderate anti-scraping

**Recommendation:** ✅ **HIGH PRIORITY** - Good accuracy potential, manageable effort

---

### 4. Casita

**Website:** https://www.casita.com/

**Estimated Feasibility Score:** 60-75/100  
**Estimated Accuracy:** 70-80%  
**Difficulty:** Medium-Hard  
**Estimated Effort:** 3-4 weeks

**Analysis:**
- **Framework:** Unknown (needs investigation)
- **Expected Data Source:** DOM parsing or API discovery
- **Structure:** Needs analysis

**Why Accuracy May Be Lower:**
- Unknown framework/structure
- May require heavy DOM parsing
- Data completeness uncertain

**Scraping Approach:**
```python
1. Analyze property page structure
2. Check for JS state variables
3. If not found, implement DOM parsing
4. May need API reverse engineering
```

**Challenges:**
- Unknown data structure
- May require extensive DOM parsing
- Data completeness needs validation

**Recommendation:** ⚠️ **MEDIUM PRIORITY** - Requires investigation first

---

### 5. Student.com

**Website:** https://www.student.com/

**Estimated Feasibility Score:** 65-80/100  
**Estimated Accuracy:** 70-85%  
**Difficulty:** Medium  
**Estimated Effort:** 2-3 weeks

**Analysis:**
- **Framework:** Likely React/Next.js
- **Expected Data Source:** JS state or API
- **Structure:** Modern web application

**Scraping Approach:**
```python
1. Check for window.__NEXT_DATA__ or window.__INITIAL_STATE__
2. Extract structured data
3. Fallback to DOM parsing if needed
```

**Challenges:**
- May have anti-scraping measures
- Data structure needs discovery
- International properties (different structures?)

**Recommendation:** ✅ **MEDIUM PRIORITY** - Good potential, manageable effort

---

### 6. Apartments.com

**Website:** https://www.apartments.com/

**Estimated Feasibility Score:** 40-60/100  
**Estimated Accuracy:** 60-75%  
**Difficulty:** Hard  
**Estimated Effort:** 4-6 weeks (or use API service)

**Analysis:**
- **Framework:** Complex, heavily protected
- **Anti-Scraping:** ✅ Strong (Cloudflare, bot detection, CAPTCHA)
- **Expected Data Source:** DOM parsing or API service

**Why It's Difficult:**
- Strong anti-scraping measures (Cloudflare, bot detection)
- May require proxy rotation
- CAPTCHA challenges
- Legal considerations (check ToS)

**Scraping Approach:**
```python
# Option A: Custom Scraper (Hard)
1. Use stealth browser automation
2. Implement proxy rotation
3. Handle CAPTCHAs (2Captcha service)
4. Heavy DOM parsing

# Option B: API Service (Recommended)
1. Use ScrapingBee/ZenRows API
2. They handle anti-scraping
3. Get structured data
4. Faster implementation
```

**Challenges:**
- Strong anti-scraping (Cloudflare, bot detection)
- Legal/ToS considerations
- Requires ongoing maintenance
- May need CAPTCHA solving

**Recommendation:** ⚠️ **LOW PRIORITY** - Consider API service instead of custom scraper

**Alternative:** Use scraping API service (ScrapingBee, ZenRows) - 1 week implementation

---

### 7. StudentCrowd

**Website:** http://studentcrowd.com/

**Estimated Feasibility Score:** 55-70/100  
**Estimated Accuracy:** 65-75%  
**Difficulty:** Medium-Hard  
**Estimated Effort:** 3-4 weeks

**Analysis:**
- **Framework:** Unknown (needs investigation)
- **Expected Data Source:** DOM parsing likely
- **Structure:** Traditional website (may not be SPA)

**Why Accuracy May Be Lower:**
- May not be modern SPA
- Likely requires DOM parsing
- Data structure needs discovery

**Scraping Approach:**
```python
1. Analyze HTML structure
2. Implement DOM parsing
3. Extract property details
4. May need multiple page navigation
```

**Challenges:**
- Unknown structure
- May require extensive DOM parsing
- Data completeness validation needed

**Recommendation:** ⚠️ **LOW PRIORITY** - Requires investigation, moderate accuracy

---

### 8. Accommodation for Students

**Website:** https://www.accommodationforstudents.com/

**Estimated Feasibility Score:** 50-70/100  
**Estimated Accuracy:** 65-75%  
**Difficulty:** Medium-Hard  
**Estimated Effort:** 3-4 weeks

**Analysis:**
- **Framework:** Unknown (needs investigation)
- **Expected Data Source:** DOM parsing likely
- **Structure:** Traditional website

**Scraping Approach:**
```python
1. Analyze HTML structure
2. Implement DOM parsing
3. Extract property details
4. Handle pagination if needed
```

**Challenges:**
- Unknown structure
- May require DOM parsing
- Data completeness needs validation

**Recommendation:** ⚠️ **LOW PRIORITY** - Requires investigation, moderate accuracy

---

## Priority Order & Implementation Plan

### Phase 1: High Priority (High ROI, High Accuracy)

**1. UniAcco** ⭐⭐⭐⭐⭐
- **Score:** 75-85/100
- **Accuracy:** 80-90%
- **Effort:** 2-3 weeks
- **Why:** Similar to UHomes (Next.js), high accuracy potential
- **Method:** Extract `window.__NEXT_DATA__`

**2. University Living** ⭐⭐⭐⭐
- **Score:** 70-80/100
- **Accuracy:** 75-85%
- **Effort:** 2-3 weeks
- **Why:** React app, likely structured data
- **Method:** Extract JS state or reverse engineer API

---

### Phase 2: Medium Priority (Good ROI, Moderate Accuracy)

**3. Student.com** ⭐⭐⭐
- **Score:** 65-80/100
- **Accuracy:** 70-85%
- **Effort:** 2-3 weeks
- **Why:** Modern app, good potential
- **Method:** JS state extraction or DOM parsing

**4. Casita** ⭐⭐⭐
- **Score:** 60-75/100
- **Accuracy:** 70-80%
- **Effort:** 3-4 weeks
- **Why:** Needs investigation first
- **Method:** Discovery → DOM parsing or API

---

### Phase 3: Low Priority (Lower ROI, Challenging)

**5. Apartments.com** ⭐⭐
- **Score:** 40-60/100
- **Accuracy:** 60-75% (or 80%+ with API service)
- **Effort:** 4-6 weeks (or 1 week with API service)
- **Why:** Strong anti-scraping, legal considerations
- **Method:** Use scraping API service (recommended)

**6. StudentCrowd** ⭐⭐
- **Score:** 55-70/100
- **Accuracy:** 65-75%
- **Effort:** 3-4 weeks
- **Why:** Unknown structure, requires investigation
- **Method:** DOM parsing

**7. Accommodation for Students** ⭐⭐
- **Score:** 50-70/100
- **Accuracy:** 65-75%
- **Effort:** 3-4 weeks
- **Why:** Unknown structure, requires investigation
- **Method:** DOM parsing

---

## Implementation Timeline

### Weeks 1-3: Phase 1 (High Priority)
- **Week 1-2:** UniAcco scraper + extractor
- **Week 3:** University Living scraper + extractor

### Weeks 4-6: Phase 2 (Medium Priority)
- **Week 4-5:** Student.com scraper + extractor
- **Week 6:** Casita discovery + scraper (if feasible)

### Weeks 7+: Phase 3 (Low Priority)
- **Week 7:** Apartments.com (use API service - 1 week)
- **Week 8+:** Other platforms as needed

---

## Accuracy Comparison Matrix

| Platform | Data Source | Accuracy | Effort | Maintenance |
|----------|-------------|----------|--------|-------------|
| **UHomes** ✅ | `window.__NUXT__` | **95-98%** | Done | Low |
| **Amber** ✅ | Direct API | **98-99%** | Done | Low |
| **UniAcco** | `window.__NEXT_DATA__` | **80-90%** | 2-3 weeks | Low |
| **University Living** | JS state/API | **75-85%** | 2-3 weeks | Medium |
| **Student.com** | JS state/DOM | **70-85%** | 2-3 weeks | Medium |
| **Casita** | DOM/API | **70-80%** | 3-4 weeks | Medium |
| **Apartments.com** | API service | **80%+** | 1 week | Low |
| **StudentCrowd** | DOM | **65-75%** | 3-4 weeks | High |
| **Accommodation for Students** | DOM | **65-75%** | 3-4 weeks | High |

---

## Recommendations

### Immediate Actions

1. **Start with UniAcco** (highest ROI)
   - Similar to UHomes (Next.js)
   - High accuracy potential (80-90%)
   - Manageable effort (2-3 weeks)

2. **Then University Living** (good ROI)
   - React app, structured data likely
   - Good accuracy potential (75-85%)
   - Manageable effort (2-3 weeks)

3. **Consider API Service for Apartments.com**
   - Strong anti-scraping makes custom scraper difficult
   - API service faster (1 week) and more reliable
   - Better accuracy (80%+) than custom scraper (60-75%)

### Discovery Phase (Before Implementation)

For each platform:
1. Open property page in browser
2. Check DevTools → Console for JS state variables
3. Check Network tab for API calls
4. Analyze HTML structure
5. Document data sources
6. Assess feasibility

### Success Criteria

**Minimum Viable Accuracy:**
- **High Priority:** 80%+ accuracy (structured data)
- **Medium Priority:** 70%+ accuracy (DOM parsing)
- **Low Priority:** 65%+ accuracy (challenging platforms)

**Data Completeness:**
- Extract all 10 sections
- At least 8/10 sections with >80% accuracy
- Critical sections (Hero & Media, Room Types, Amenities) must be accurate

---

## Next Steps

1. **Run Discovery Script** on sample property URLs
2. **Validate Analysis** with actual property pages
3. **Prioritize** based on discovery results
4. **Start Implementation** with Phase 1 platforms
5. **Iterate** based on accuracy results

---

**Last Updated:** December 2024  
**Next Review:** After discovery phase completion

