# HTML Source Analysis Guide for University Living

## Quick Start

### Option 1: Save HTML to File and Analyze

1. **Get HTML Source:**
   - Open a University Living property page in your browser
   - Right-click → "View Page Source" (or Cmd+Option+U / Ctrl+U)
   - Select all (Cmd+A / Ctrl+A) and copy (Cmd+C / Ctrl+C)

2. **Save to File:**
   ```bash
   # Create a file and paste the HTML
   # Save as: universityliving_property_source.html
   ```

3. **Run Analyzer:**
   ```bash
   python analyze_html_source.py universityliving_property_source.html
   ```

### Option 2: Pipe HTML Directly

```bash
# If you have the HTML in a variable or file
cat universityliving_property_source.html | python analyze_html_source.py --stdin
```

---

## What the Analyzer Checks

The analyzer searches for:

1. **`__NEXT_DATA__`** ⭐ (Most Important for Next.js)
   - Next.js embeds page data here
   - If found, we can extract data directly from HTML!

2. **`__NUXT__`** (Nuxt.js framework)
   - Similar to __NEXT_DATA__ but for Nuxt.js

3. **`__INITIAL_STATE__`** (React/Redux)
   - Some React apps store initial state here

4. **JSON-LD** (Structured Data)
   - Schema.org structured data
   - May contain property information

5. **Embedded JSON** (Any JSON in script tags)
   - Other JSON data that might be useful

6. **API Endpoints** (URLs in HTML)
   - Potential API endpoints mentioned in the HTML

---

## Expected Results

### ✅ Best Case: `__NEXT_DATA__` Found

**If found:**
- Data is server-side rendered
- Can extract directly from HTML (no browser needed)
- **Accuracy: 90-95%**
- **Effort: 1 week**

**Output:**
```
✅ Found __NEXT_DATA__!
   Keys: ['props', 'page', 'query', 'buildId', ...]
   Props keys: ['pageProps', ...]
   PageProps keys: ['property', 'roomTypes', ...]
```

**Files created:**
- `universityliving_html_analysis.json` - Summary of findings
- `universityliving_next_data.json` - Full __NEXT_DATA__ content

### ⚠️ Alternative: API Endpoints Found

**If API endpoints found:**
- Can replicate API calls
- **Accuracy: 90-95%**
- **Effort: 1-2 weeks**

**Output:**
```
✅ Found 5 potential API endpoints
   - /api/property/house-of-social
   - /api/v1/property/...
```

### ❌ Worst Case: No Structured Data

**If nothing found:**
- Need browser automation + DOM parsing
- **Accuracy: 75-85%**
- **Effort: 2-3 weeks**

---

## Manual Check (If You Prefer)

### Step 1: Check for `__NEXT_DATA__`

1. Open property page
2. Right-click → "View Page Source"
3. Press Cmd+F (Mac) or Ctrl+F (Windows)
4. Search for: `__NEXT_DATA__`
5. If found, it looks like:
   ```html
   <script id="__NEXT_DATA__" type="application/json">
   {"props":{"pageProps":{"property":{...}}}}
   </script>
   ```

### Step 2: Check Structure

If `__NEXT_DATA__` is found, check its structure:

```javascript
// In browser console (after page loads):
console.log(window.__NEXT_DATA__);
console.log(window.__NEXT_DATA__.props);
console.log(window.__NEXT_DATA__.props.pageProps);
```

---

## Next Steps Based on Results

### If `__NEXT_DATA__` Found:

1. **Examine the data structure:**
   ```bash
   # View the extracted data
   cat universityliving_next_data.json | python -m json.tool | less
   ```

2. **Identify property data location:**
   - Look for keys like: `property`, `listing`, `roomTypes`, `amenities`
   - Check nested structure

3. **Create scraper:**
   - Similar to `uhomes_puppeteer_scraper.py` but extract from HTML
   - No browser automation needed!

### If API Endpoints Found:

1. **Test API endpoint:**
   ```bash
   # Try calling the API
   curl "https://www.universityliving.com/api/property/house-of-social"
   ```

2. **Check response structure:**
   - Is it JSON?
   - What data does it contain?
   - Any authentication needed?

3. **Create API scraper:**
   - Similar to `amber_api_scraper.py`

### If Nothing Found:

1. **Use browser automation:**
   - Use `universityliving_scraper_prototype.py`
   - Extract from DOM

2. **Test with Selenium:**
   ```bash
   python test_universityliving.py
   ```

---

## Troubleshooting

### Issue: "File not found"

**Solution:** Make sure you saved the HTML file in the project directory.

### Issue: "No __NEXT_DATA__ found"

**Possible reasons:**
- Page is client-side rendered only
- Data loads via API after page load
- Different framework used

**Next steps:**
- Check Network tab for API calls
- Use browser automation approach

### Issue: "JSON decode error"

**Solution:** The HTML might have malformed JSON. Try:
1. Check if HTML is complete (not truncated)
2. Try a different property page
3. Use browser automation as fallback

---

## Example Output

```
================================================================================
ANALYZING HTML SOURCE
================================================================================

🔍 Checking for __NEXT_DATA__...
✅ Found __NEXT_DATA__!
   Keys: ['props', 'page', 'query', 'buildId', 'isFallback', 'gssp', 'customServer']
   Props keys: ['pageProps', 'apolloState']
   PageProps keys: ['property', 'roomTypes', 'amenities', 'location']

🔍 Checking for __NUXT__...
❌ __NUXT__ not found

🔍 Checking for __INITIAL_STATE__...
❌ __INITIAL_STATE__ not found

🔍 Checking for JSON-LD...
✅ Found 2 JSON-LD blocks
   Block 1 keys: ['@context', '@type', 'name', 'address']

🔍 Checking for embedded JSON in script tags...
✅ Found 3 embedded JSON blocks
   Block 1 keys: ['property', 'roomTypes']

🔍 Checking for API endpoints in script tags...
✅ Found 5 potential API endpoints
   - /api/property/house-of-social
   - /api/v1/property/...

================================================================================
SUMMARY
================================================================================
✅ __NEXT_DATA__: Found
✅ __NUXT__: Not found
✅ __INITIAL_STATE__: Not found
✅ JSON-LD: 2 blocks
✅ Embedded JSON: 3 blocks
✅ API Endpoints: 5 found

💾 Findings saved to: universityliving_html_analysis.json
💾 Full __NEXT_DATA__ saved to: universityliving_next_data.json

================================================================================
🎉 SUCCESS! __NEXT_DATA__ found!
================================================================================
This means we can extract data directly from HTML without browser automation!
Check universityliving_next_data.json for the full data structure.
```

---

## Files Created

After running the analyzer:

- `universityliving_html_analysis.json` - Summary of all findings
- `universityliving_next_data.json` - Full __NEXT_DATA__ content (if found)

---

**Last Updated:** December 2024

