# How to Find Reviews API Endpoint for Amber

Follow these steps to check if Amber has a reviews API endpoint:

## Method 1: Check Network Tab in Browser Console

1. **Open Chrome/Edge Browser Developer Tools:**
   - Press `F12` or `Right-click → Inspect`
   - Go to the **Network** tab

2. **Navigate to an Amber Property Page:**
   - Go to: `https://amberstudent.com/places/chapter-highbury-london-1707319989447`
   - Wait for the page to fully load

3. **Filter Network Requests:**
   - In the Network tab, filter by:
     - Type: `XHR` or `Fetch`
     - Or search for: `review` or `rating`

4. **Look for API Calls:**
   - Check requests to domains like:
     - `base.amberstudent.com/api/...`
     - Look for URLs containing: `review`, `rating`, `feedback`, `testimonial`

5. **Check Response:**
   - Click on any review-related request
   - Go to the **Response** tab
   - Copy the JSON response and share it

## Method 2: Check Browser Console

1. **Open Console Tab:**
   - Press `F12` → Go to **Console** tab

2. **Check Window Object:**
   - Type and press Enter:
   ```javascript
   window
   ```
   - Look for any review-related objects

3. **Check for Reviews Data:**
   - Type:
   ```javascript
   document.querySelector('[class*="review"]')
   ```
   - Or:
   ```javascript
   document.querySelectorAll('[data-review], [class*="review"]')
   ```

4. **Try to Find API Calls:**
   - Type:
   ```javascript
   // Check if there's a reviews endpoint
   fetch('https://base.amberstudent.com/api/v0/inventories/chapter-highbury-london-1707319989447/reviews')
     .then(r => r.json())
     .then(console.log)
     .catch(console.error)
   ```

## Method 3: Check Page Source

1. **View Page Source:**
   - `Right-click → View Page Source` or `Ctrl+U`

2. **Search for "review":**
   - `Ctrl+F` and search for "review"
   - Look for:
     - API endpoints
     - JSON data
     - Review-related classes/IDs

## What to Look For:

- API endpoints like:
  - `/api/v0/inventories/{id}/reviews`
  - `/api/v0/reviews?inventory_id={id}`
  - `/api/v1/properties/{id}/reviews`

- JavaScript objects containing review data
- HTML elements with review data attributes

## What to Share:

If you find anything, please share:
1. The API endpoint URL
2. The JSON response from that endpoint
3. Or any review-related data you find

---

If no API endpoint exists, we'll extract reviews from HTML instead.

