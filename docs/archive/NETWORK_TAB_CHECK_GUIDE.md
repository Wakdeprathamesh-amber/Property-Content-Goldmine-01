# Network Tab Check Guide - University Living

## Quick Guide: How to Check for API Endpoints

### Step-by-Step Instructions

1. **Open Property Page**
   - Go to: https://www.universityliving.com/united-kingdom/manchester/property/house-of-social

2. **Open DevTools**
   - Press `F12` (Windows/Linux) or `Cmd+Option+I` (Mac)
   - Or: Right-click → Inspect

3. **Go to Network Tab**
   - Click "Network" tab in DevTools

4. **Clear Existing Requests**
   - Click the 🚫 (clear) icon to clear previous requests

5. **Filter Requests**
   - Click filter dropdown
   - Select **"XHR"** or **"Fetch"**
   - This shows only API calls (not images, CSS, etc.)

6. **Reload Page**
   - Press `Cmd+R` (Mac) or `Ctrl+R` (Windows/Linux)
   - Watch the Network tab fill with requests

7. **Look for API Calls**
   - Look for requests with:
     - `/api/` in the URL
     - `property` or `listing` in the name
     - JSON responses (check Preview tab)

---

## What to Look For

### ✅ Good Signs (API Found)

**Request names like:**
- `property`
- `listing`
- `api/property`
- `api/v1/property`
- `graphql`

**Request URLs like:**
- `https://www.universityliving.com/api/property/house-of-social`
- `https://www.universityliving.com/api/v1/properties/house-of-social`
- `https://www.universityliving.com/graphql`

**Response type:**
- `application/json`
- JSON data in Preview tab

---

### ❌ No API Found

**If you see:**
- Only image requests (`jpg`, `png`)
- Only CSS/JS files
- No `/api/` URLs
- No JSON responses

**Then:** We'll use DOM parsing approach

---

## Quick Console Script

**Paste this in Console tab (while Network tab is open):**

```javascript
// Monitor API calls
console.log('='.repeat(60));
console.log('MONITORING API CALLS');
console.log('='.repeat(60));

// Intercept fetch
const originalFetch = window.fetch;
window.fetch = function(...args) {
    const url = args[0];
    console.log('🔍 Fetch:', url);
    
    if (url.includes('api') || url.includes('property') || url.includes('listing')) {
        console.log('✅ POTENTIAL API CALL:', url);
        console.log('   Method:', args[1]?.method || 'GET');
    }
    
    return originalFetch.apply(this, args)
        .then(response => {
            if (url.includes('api') || url.includes('property')) {
                response.clone().json().then(data => {
                    console.log('📦 API Response:', Object.keys(data));
                }).catch(() => {});
            }
            return response;
        });
};

// Intercept XHR
const originalOpen = XMLHttpRequest.prototype.open;
XMLHttpRequest.prototype.open = function(method, url, ...args) {
    if (url.includes('api') || url.includes('property') || url.includes('listing')) {
        console.log('✅ XHR API CALL:', method, url);
    }
    return originalOpen.apply(this, [method, url, ...args]);
};

console.log('✅ Monitoring active. Reload page and watch console.');
```

**Then reload the page and check console output.**

---

## What to Share

**After checking Network tab, share:**

1. **Screenshot of Network tab** (filtered by XHR)
   - Shows request names/URLs

2. **List of API endpoints** (if found)
   - Request URL
   - Request method (GET/POST)
   - Response structure (screenshot of Preview tab)

3. **Console output** (if you ran the script)
   - Any logged API calls

---

## Example: What Good Results Look Like

### If API Found ✅

**Network Tab:**
```
Name                    Type    Status
property.json          xhr     200
api/property/...       fetch   200
```

**Console:**
```
✅ POTENTIAL API CALL: https://www.universityliving.com/api/property/house-of-social
📦 API Response: ['data', 'meta', 'property']
```

**Then:** We'll create API scraper (fast, accurate)

---

### If No API Found ❌

**Network Tab:**
```
Name                    Type    Status
house-of-social.html   document 200
main.js                 script   200
styles.css              stylesheet 200
image1.jpg              image    200
```

**Console:**
```
(No API calls logged)
```

**Then:** We'll use DOM parsing scraper (prototype ready)

---

## Next Steps Based on Results

### If API Found:
1. Share API endpoint URL
2. I'll create API scraper
3. Test with sample properties
4. Integrate into pipeline

### If No API Found:
1. Use prototype DOM scraper
2. Test extraction accuracy
3. Refine parsing logic
4. Integrate into pipeline

---

**The Network tab check is the critical step that determines our approach!**

