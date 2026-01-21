# University Living - Complete Analysis & Implementation Guide

**Date:** December 2024  
**Status:** ✅ Ready for Implementation  
**Platform:** https://www.universityliving.com  
**Property URL Pattern:** `/{country}/{city}/property/{property-slug}`

---

## Executive Summary

✅ **`__NEXT_DATA__` found in HTML source** - Server-side rendered data  
✅ **No browser automation needed** - Simple HTTP request + JSON parsing  
✅ **Comprehensive data available** - All 10 sections present  
✅ **Estimated accuracy:** 90-95%  
✅ **Estimated effort:** 1-2 weeks

---

## Discovery Process

### Initial Analysis
- **Framework Detection:** Next.js confirmed (via `_app.js` files in Network tab)
- **JS State Check:** No `window.__NEXT_DATA__` in console (client-side)
- **HTML Source Check:** ✅ Found `<script id="__NEXT_DATA__">` in page source
- **Conclusion:** Server-side rendered Next.js app with data embedded in HTML

### Key Finding
University Living uses **Next.js with Server-Side Rendering (SSR)**, embedding all property data in the HTML source as `__NEXT_DATA__`. This makes scraping straightforward - no browser automation required.

---

## Data Structure

### HTML Source Location
```html
<script id="__NEXT_DATA__" type="application/json">
{
  "props": {
    "pageProps": {
      "propertyDetails": { ... }
    }
  }
}
</script>
```

### Data Path
```
props → pageProps → propertyDetails
```

### Available Data Fields

| Section | Field Path | Status | Example |
|---------|-----------|--------|---------|
| **Property Name** | `name` | ✅ | "House of Social" |
| **Description** | `description` | ✅ | Full HTML description |
| **Address** | `address` | ✅ | Complete address object |
| **Location** | `location`, `coordinates` | ✅ | `[-2.2456051, 53.47210519999999]` |
| **Media** | `media[]` | ✅ | 26 images with URLs |
| **Videos** | `videoUrl`, `rooms[].videos[]` | ✅ | YouTube embed URLs |
| **Floor Plans** | `floorPlan` | ✅ | Floor plan data |
| **Room Types** | `rooms[]` | ✅ | 2+ room types with full details |
| **Amenities** | `amenities[]` | ✅ | 15+ amenities |
| **Rent Includes** | `rentIncludes[]` | ✅ | 5+ items |
| **Safety & Security** | `safetyAndSecurity[]` | ✅ | 3+ items |
| **Pricing** | `displayPrice`, `rooms[].rates[]` | ✅ | Per room, per tenancy |
| **Cancellation Policy** | `cancellationPolicySmall` | ✅ | Full policy text |
| **Booking Procedure** | `bookingProcedure` | ✅ | Full procedure |
| **Property Features** | `propertyFeatures[]` | ✅ | Comprehensive list |
| **Tags** | `tags[]` | ✅ | Multiple tags |
| **Offers** | `offers[]` | ✅ | Special offers |

### Room Type Structure
```json
{
  "title": "Essential Room",
  "category": "Ensuite",
  "area": "12",
  "areaUnit": "sqm",
  "description": "...",
  "amenities": [...],
  "rates": [
    {
      "tenancy": "51 weeks",
      "price": 283,
      "priceUnit": "£/week",
      "displayPrice": "£283/week",
      "checkInDate": "2026-09-05",
      "checkoutDate": "2027-08-28"
    }
  ],
  "images": [...],
  "videos": [...]
}
```

---

## Scraping Approach

### ✅ Recommended: HTML Source Extraction

**Method:**
1. Fetch HTML using `requests.get(url)`
2. Extract `<script id="__NEXT_DATA__">` tag using regex
3. Parse JSON content
4. Navigate to `props.pageProps.propertyDetails`
5. Map to our data schema

**Code Structure:**
```python
class UniversityLivingHTMLScraper:
    def scrape_url(self, url: str) -> Dict[str, Any]:
        # 1. Fetch HTML
        response = requests.get(url, headers={...})
        html = response.text
        
        # 2. Extract __NEXT_DATA__
        next_data = self._extract_next_data(html)
        
        # 3. Extract property details
        property_data = next_data['props']['pageProps']['propertyDetails']
        
        # 4. Return raw data (extractor will structure it)
        return property_data
    
    def _extract_next_data(self, html: str) -> Dict[str, Any]:
        pattern = r'<script[^>]*id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>'
        match = re.search(pattern, html, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        raise ValueError("__NEXT_DATA__ not found")
```

**Advantages:**
- ✅ Fast (simple HTTP request)
- ✅ Reliable (server-side rendered)
- ✅ High accuracy (structured JSON)
- ✅ Low resource usage
- ✅ Easy to implement

---

## Implementation Plan

### Phase 1: HTML Scraper (3-5 days)

**File:** `src/scrapers/universityliving_html_scraper.py`

**Tasks:**
1. Create `UniversityLivingHTMLScraper` class
2. Implement `_extract_next_data()` method
3. Implement `scrape_url()` method
4. Add error handling
5. Add logging
6. Test with sample properties

**Dependencies:**
- `requests` (already in requirements.txt)
- `json` (standard library)
- `re` (standard library)

### Phase 2: Data Extractor (3-5 days)

**File:** `src/extractors/universityliving_extractor.py` (or extend existing extractor)

**Tasks:**
1. Map `propertyDetails` to our 10-section schema:
   - Hero & Media
   - About Property
   - Location & Nearby Universities
   - Room Types
   - Amenities
   - Bills Included
   - Security & Safety
   - Payment Info
   - Cancellation Policy
   - Special Offers

2. Handle edge cases:
   - Missing fields
   - Empty arrays
   - HTML in descriptions
   - Multiple pricing options

### Phase 3: Integration (2-3 days)

**Tasks:**
1. Register in `scraper_factory.py`
2. Add platform detection logic
3. Update input schema (if needed)
4. Test end-to-end flow

### Phase 4: Testing & Validation (3-5 days)

**Tasks:**
1. Test with 5-10 sample properties
2. Validate accuracy (manual comparison)
3. Measure completeness (% fields extracted)
4. Handle edge cases
5. Refine extraction logic

---

## Data Mapping

### Section-by-Section Mapping

#### 1. Hero & Media
```python
{
    'image_count': len([m for m in media if m['type'] == 'image']),
    'video_count': len(videoUrl) + sum(len(r['videos']) for r in rooms),
    'floor_plan_count': len(floorPlan),
    'images': [m['url'] for m in media if m['type'] == 'image'],
    'videos': [videoUrl] + [v for r in rooms for v in r.get('videos', [])],
    'floor_plans': floorPlan
}
```

#### 2. About Property
```python
{
    'name': name,
    'description': description,  # May contain HTML
    'property_type': type,  # e.g., "PBSA"
    'rating': rating,
    'tags': tags
}
```

#### 3. Location & Nearby Universities
```python
{
    'address': address,
    'coordinates': coordinates,
    'postcode': postcode,
    'nearby_universities': extract_from_description(description)  # Parse from text
}
```

#### 4. Room Types
```python
[
    {
        'name': room['title'],
        'category': room['category'],
        'area': f"{room['area']} {room['areaUnit']}",
        'description': room['description'],
        'amenities': [a['title'] for a in room['amenities']],
        'pricing': [
            {
                'tenancy': rate['tenancy'],
                'price': rate['displayPrice'],
                'check_in': rate['checkInDate'],
                'check_out': rate['checkoutDate']
            }
            for rate in room['rates']
        ],
        'images': [img['url'] for img in room.get('images', [])],
        'videos': room.get('videos', [])
    }
    for room in rooms
]
```

#### 5. Amenities
```python
{
    'property_amenities': [a['title'] for a in amenities if a['type'] == 'amenities'],
    'rent_includes': [a['title'] for a in rentIncludes],
    'safety_security': [a['title'] for a in safetyAndSecurity]
}
```

#### 6-10. Other Sections
- Bills Included: `rentIncludes`
- Security & Safety: `safetyAndSecurity`
- Payment Info: `bookingProcedure`
- Cancellation Policy: `cancellationPolicySmall`
- Special Offers: `offers`

---

## Comparison with UHomes

| Aspect | UHomes | University Living |
|--------|--------|-------------------|
| **Framework** | Nuxt.js | Next.js |
| **JS State** | `window.__NUXT__` | `__NEXT_DATA__` (HTML) |
| **Data Source** | Browser automation | HTML source |
| **Scraping Method** | Extract `__NUXT__` from browser | Extract `__NEXT_DATA__` from HTML |
| **Accuracy** | 95-98% | 90-95% (estimated) |
| **Speed** | Medium (browser) | Fast (HTTP request) |
| **Resource Usage** | High (browser) | Low (HTTP request) |
| **Difficulty** | Easy | Easy |
| **Effort** | Done | 1-2 weeks |

---

## Expected Results

### Accuracy Estimate: 90-95%

**Why High Accuracy:**
- ✅ Structured JSON data (not DOM parsing)
- ✅ Server-side rendered (consistent)
- ✅ All fields available
- ✅ No dynamic loading issues

**Potential Issues:**
- ⚠️ HTML in descriptions (needs cleaning)
- ⚠️ Nearby universities in text (needs parsing)
- ⚠️ Some fields may be optional

### Completeness Estimate: 95%+

**All 10 Sections Available:**
- ✅ Hero & Media
- ✅ About Property
- ✅ Location & Nearby Universities
- ✅ Room Types
- ✅ Amenities
- ✅ Bills Included
- ✅ Security & Safety
- ✅ Payment Info
- ✅ Cancellation Policy
- ✅ Special Offers

---

## Testing Checklist

### Sample Properties to Test
1. House of Social, Manchester ✅ (already analyzed)
2. Uninist Flexi Stays, Manchester
3. Properties in different cities
4. Properties with different room types
5. Properties with/without offers

### Validation Points
- [ ] All 10 sections extracted
- [ ] Image/video counts accurate
- [ ] Room types complete
- [ ] Pricing correct
- [ ] Amenities list complete
- [ ] Address and location accurate
- [ ] Cancellation policy extracted
- [ ] Special offers captured

---

## Files & Tools

### Created During Analysis
- ✅ `analyze_html_source.py` - HTML analyzer tool (useful for future competitors)
- ✅ `docs/HTML_SOURCE_ANALYSIS_GUIDE.md` - General guide for HTML analysis

### To Be Created
- `src/scrapers/universityliving_html_scraper.py` - Main scraper
- `src/extractors/universityliving_extractor.py` - Data extractor (or extend existing)

---

## Key Insights

1. **Next.js SSR Advantage:** Data embedded in HTML makes scraping simple
2. **No Browser Needed:** Faster and more reliable than browser automation
3. **Structured Data:** JSON format ensures high accuracy
4. **Complete Coverage:** All required sections available
5. **Similar to UHomes:** Proven approach, just different framework

---

## Next Steps

1. ✅ **Analysis Complete** - All findings documented
2. **Create HTML Scraper** - Implement `UniversityLivingHTMLScraper`
3. **Create Extractor** - Map data to our schema
4. **Integration** - Register in factory, test end-to-end
5. **Testing** - Validate with multiple properties

---

## Conclusion

**University Living is ready for implementation!**

The platform uses Next.js with server-side rendering, embedding all property data in the HTML source as `__NEXT_DATA__`. This makes scraping straightforward - a simple HTTP request and JSON parsing, similar to UHomes but even simpler (no browser automation needed).

**Recommendation:** Proceed with HTML source extraction approach. Estimated 1-2 weeks for full implementation with 90-95% accuracy.

---

**Last Updated:** December 2024  
**Status:** ✅ Ready for Implementation

