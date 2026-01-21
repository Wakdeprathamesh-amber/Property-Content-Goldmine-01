# Google Sheets UI Test Checklist - Apartments.com Scraper

## ✅ Pre-Flight Checks

### 1. Sheet Headers Setup
- [ ] Run `python3 setup_sheet_headers.py` to ensure `Apartments_URL` column exists
- [ ] Verify `Input_Properties` sheet has these columns:
  - `Property_ID`
  - `Amber_URL`
  - `Apartments_URL` ✅ (NEW)
  - `Status`
  - `Created_At`
  - `Last_Updated`

### 2. Google Apps Script Setup
- [ ] Copy `google_apps_script_template.gs` into your Google Sheet
- [ ] Update `RENDER_URL` (local ngrok URL or production AWS URL)
- [ ] Update `SHARED_SECRET` to match your server `.env` file
- [ ] Save the script
- [ ] Refresh your Google Sheet - you should see "Amber AI" menu

### 3. Server Setup (Local Testing)
- [ ] Start local server: `python3 run_local_server.py` (or `python3 app.py`)
- [ ] Start ngrok: `ngrok http 8000`
- [ ] Copy ngrok HTTPS URL to Google Apps Script `RENDER_URL`
- [ ] Verify server is running: Click "📊 Check API Health" in Google Sheets menu

### 4. Test Property Setup
Add a test property to `Input_Properties` sheet:
- [ ] `Property_ID`: `P_TEST_APARTMENTS`
- [ ] `Amber_URL`: (your Amber property URL)
- [ ] `Apartments_URL`: `https://www.apartments.com/presidential-towers-chicago-il/dsd9v8j/`
- [ ] `Status`: `PENDING`
- [ ] `Created_At`: (current timestamp)

---

## 🧪 Testing Steps

### Step 1: Health Check
1. In Google Sheets, go to: **Amber AI → 📊 Check API Health**
2. Should show: `✅ API Healthy`

### Step 2: Run Comparison
1. In Google Sheets, go to: **Amber AI → 🚀 Run Comparison**
2. Click "YES" to confirm
3. Should show: `✅ Run started` message

### Step 3: Monitor Progress
Watch the `Status` column in `Input_Properties`:
- `PENDING` → `SCRAPING` → `EXTRACTING` → `COMPARING` → `DONE`

**Expected Timeline:**
- SCRAPING: 30-60 seconds per platform (Amber + Apartments)
- EXTRACTING: 5-10 seconds
- COMPARING: 5-10 seconds
- **Total: ~2-3 minutes per property**

### Step 4: Verify Results

#### Check `Raw_Scraped_Data` Sheet:
- [ ] Should have 2 rows for `P_TEST_APARTMENTS`:
  - One with `Platform = amber`
  - One with `Platform = apartments` ✅
- [ ] `apartments` row should have:
  - `Property_Name`: (property name from Apartments.com)
  - `Markdown_Content`: (formatted text)
  - `Raw_JSON_Data`: (full scraped data)
  - `Scraper_Used`: `apartments_selenium` ✅

#### Check `Content_Extraction` Sheet:
- [ ] Should have rows for `Platform = apartments`
- [ ] Should have sections: Hero & Media, Amenities, Room Types, FAQs, etc.

#### Check Comparison Sheet:
- [ ] Should have `V0_Amber_vs_Apartments` sheet (auto-created)
- [ ] Should have comparison data with metrics

---

## 🔍 Troubleshooting

### Issue: "API Unreachable" in Health Check
**Solutions:**
- Verify server is running: `python3 run_local_server.py`
- Check ngrok is running: `ngrok http 8000`
- Verify `RENDER_URL` in Apps Script matches ngrok URL
- Check firewall/network settings

### Issue: Status Stuck at "SCRAPING"
**Solutions:**
- Check server logs for errors
- Verify Chrome/ChromeDriver is installed
- Check if Apartments.com URL is accessible
- Look for errors in `error_message` column

### Issue: "Unauthorized" Error
**Solutions:**
- Verify `SHARED_SECRET` in Apps Script matches `.env` file
- Check server logs for authentication errors

### Issue: Apartments.com Scraping Fails
**Solutions:**
- Check if Chrome browser is installed
- Verify ChromeDriver is available
- Check server logs for Selenium errors
- Try running locally: `python3 test_apartments_scraper.py <url>`

### Issue: No `V0_Amber_vs_Apartments` Sheet Created
**Solutions:**
- Verify extraction completed successfully
- Check `Content_Extraction` sheet has `Platform = apartments` rows
- Check server logs for comparison errors

---

## 📊 Expected Data Flow

```
Google Sheets UI
    ↓ (Click "Run Comparison")
Google Apps Script
    ↓ (POST to /run-comparison-json)
FastAPI Server (app.py)
    ↓ (process_pending_properties())
v0_property_comparison.py
    ↓ (get_competitor_urls())
    ↓ (scrape_url_api_only())
ScraperFactory
    ↓ (detects "apartments" platform)
ApartmentsHTMLScraper ✅
    ↓ (Selenium scraping)
Raw_Scraped_Data Sheet
    ↓ (extraction)
Content_Extraction Sheet
    ↓ (comparison)
V0_Amber_vs_Apartments Sheet ✅
```

---

## ✅ Success Criteria

You'll know it's working when:
1. ✅ Status changes: `PENDING` → `SCRAPING` → `EXTRACTING` → `COMPARING` → `DONE`
2. ✅ `Raw_Scraped_Data` has row with `Platform = apartments`
3. ✅ `Content_Extraction` has rows for `Platform = apartments`
4. ✅ `V0_Amber_vs_Apartments` sheet exists with comparison data
5. ✅ No errors in `error_message` column

---

## 🚀 Ready to Test!

If all pre-flight checks pass, you're ready to test from Google Sheets UI!

1. Add test property with `Apartments_URL`
2. Click "🚀 Run Comparison"
3. Watch the magic happen! ✨
