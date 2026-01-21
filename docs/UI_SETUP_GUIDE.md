# UI Setup Guide: Running from Google Sheets

## Overview

You can run the **entire pipeline** (Scrape → Extract → Compare) directly from Google Sheets UI without using command line!

---

## ✅ Prerequisites Check

Before setting up UI, verify:

- [x] ✅ Hybrid extraction system implemented
- [x] ✅ Policy extraction working accurately
- [x] ✅ Comparison logic complete
- [x] ✅ Google Sheets configured
- [ ] ⚠️ API server running (needed for UI)
- [ ] ⚠️ Google Apps Script installed (needed for UI)

---

## Option 1: Local Testing with ngrok (Recommended for Development)

### Step 1: Start Local API Server

```bash
cd "/Users/amberuser/Desktop/Property Content Goldmine/AI-POC-s"
python3 run_local_server.py
```

This starts the FastAPI server on `http://localhost:8000`

### Step 2: Start ngrok Tunnel

In a **new terminal**:

```bash
ngrok http 8000
```

Copy the **HTTPS URL** (e.g., `https://abc123.ngrok-free.app`)

### Step 3: Install Google Apps Script

1. Open your Google Sheet: `Property_Comparison_Data_DEV`
2. Go to **Extensions → Apps Script**
3. Delete any existing code
4. Open `google_apps_script_template.gs` from the project
5. **Update the URL**:
   ```javascript
   const RENDER_URL = 'https://YOUR-NGROK-URL.ngrok-free.app/run-comparison-json';
   const SHARED_SECRET = 'amber-comparison';  // Must match .env
   ```
6. Click **Save** (Ctrl+S / Cmd+S)
7. Click **Run** → Select `onOpen` → Click **Run**
8. Grant permissions when prompted

### Step 4: Test UI

1. Refresh your Google Sheet
2. You should see **"Amber AI"** menu in the toolbar
3. Click **Amber AI → 🚀 Run Comparison**
4. Confirm the dialog
5. Watch the `Status` column update automatically!

---

## Option 2: Production with Render (Recommended for Production)

### Step 1: Deploy to Render

1. Push code to GitHub
2. Create new Web Service on Render
3. Set environment variables:
   - `SPREADSHEET_NAME=Property_Comparison_Data_DEV`
   - `SHARED_SECRET=your-secret-here`
   - `OPENAI_API_KEY=...` (for AI validation)
   - `ANTHROPIC_API_KEY=...` (alternative)

### Step 2: Install Google Apps Script

1. Open your Google Sheet
2. Go to **Extensions → Apps Script**
3. Copy the script from `google_apps_script_template.gs`
4. **Update for production**:
   ```javascript
   const RENDER_URL = 'https://your-app-name.onrender.com/run-comparison-json';
   const SHARED_SECRET = 'your-secret-here';  // Must match Render env var
   ```
5. Save and run `onOpen`

### Step 3: Use UI

Same as Option 1 - use the **Amber AI** menu!

---

## How It Works

### User Flow

```
1. User adds property to Input_Properties sheet
   ↓
2. Sets Status = PENDING
   ↓
3. Clicks "Amber AI → Run Comparison" menu
   ↓
4. Google Apps Script calls API endpoint
   ↓
5. API runs FULL PIPELINE:
   - Scrapes all platforms
   - Extracts with hybrid approach (rules + AI)
   - Compares properties
   - Updates Status automatically
   ↓
6. Results appear in V0_Amber_vs_{Competitor} sheets
```

### What Happens Behind the Scenes

1. **API receives request** → Validates secret
2. **Marks properties as RUNNING** → Updates Status column
3. **Runs scraping** → `run_scraper_api_only.py` logic
4. **Runs extraction** → `run_extraction_step1.py` with AI validation
5. **Runs comparison** → `v0_property_comparison.py` logic
6. **Updates Status** → Sets to DONE or FAILED
7. **Returns response** → Shows success message

---

## Current Status

### ✅ What's Ready

- [x] **Hybrid extraction system** - Rules + AI validation
- [x] **Policy extraction** - Accurate with predefined templates
- [x] **Comparison logic** - Diff counts and keys working
- [x] **API endpoints** - `/run-comparison-json` endpoint ready
- [x] **Full pipeline** - `process_pending_properties()` runs everything
- [x] **Google Apps Script** - Template ready
- [x] **Status updates** - Automatic status tracking

### ⚠️ What's Needed for UI

1. **API Server Running**
   - Local: `python3 run_local_server.py` + ngrok
   - Production: Deploy to Render

2. **Google Apps Script Installed**
   - Copy script to Google Sheet
   - Configure URL and secret
   - Run `onOpen` function

3. **Environment Variables**
   - `SHARED_SECRET` must match in both places
   - API keys for AI validation (optional but recommended)

---

## Quick Setup Checklist

### For Local Testing:

- [ ] Start local server: `python3 run_local_server.py`
- [ ] Start ngrok: `ngrok http 8000`
- [ ] Copy ngrok HTTPS URL
- [ ] Update `google_apps_script_template.gs` with URL
- [ ] Install script in Google Sheet
- [ ] Run `onOpen` function
- [ ] Test with **Amber AI → Run Comparison**

### For Production:

- [ ] Deploy to Render
- [ ] Set environment variables
- [ ] Get Render URL
- [ ] Update Google Apps Script with Render URL
- [ ] Install script in Google Sheet
- [ ] Test with **Amber AI → Run Comparison**

---

## Testing the UI

### Test 1: Health Check

1. Click **Amber AI → 📊 Check API Health**
2. Should show: `✅ API Healthy`

### Test 2: Run Comparison

1. Add a test property:
   ```
   Property_ID: P005
   Amber_URL: [valid URL]
   Uhomes_URL: [valid URL]
   Status: PENDING
   ```

2. Click **Amber AI → 🚀 Run Comparison**
3. Confirm dialog
4. Watch `Status` column:
   - `PENDING` → `RUNNING` → `SCRAPING` → `SCRAPED` → `EXTRACTING` → `EXTRACTED` → `COMPARING` → `DONE`

5. Check results:
   - `Raw_Scraped_Data` sheet
   - `Content_Extraction` sheet
   - `V0_Amber_vs_Uhomes` sheet

---

## Troubleshooting

### Menu Not Appearing

**Issue**: "Amber AI" menu doesn't show

**Solutions**:
1. Refresh the Google Sheet
2. Check if `onOpen` function ran successfully
3. Check Apps Script for errors
4. Ensure script is saved

### API Not Responding

**Issue**: Error when clicking "Run Comparison"

**Solutions**:
1. Check if API server is running
2. Verify ngrok URL is correct (if local)
3. Check `SHARED_SECRET` matches
4. Test `/health` endpoint manually
5. Check API logs for errors

### Status Not Updating

**Issue**: Status stuck at `RUNNING`

**Solutions**:
1. Check API logs for errors
2. Verify Google Sheets permissions
3. Check if pipeline is actually running
4. Look for error messages in `error_message` column

### Comparison Not Working

**Issue**: Status is `DONE` but no results

**Solutions**:
1. Check `Raw_Scraped_Data` - is data present?
2. Check `Content_Extraction` - is data extracted?
3. Verify both Amber and competitor data exist
4. Check comparison logs

---

## Security Notes

### Shared Secret

- **Local**: Use a simple secret (e.g., `amber-comparison`)
- **Production**: Use a strong, random secret
- **Never commit** secrets to git
- Store in environment variables

### API Access

- The API endpoint requires the secret
- Only people with the Google Sheet can trigger runs
- Results are stored in the same Google Sheet
- No external access to results

---

## Next Steps

Once UI is set up:

1. **Add properties** to `Input_Properties` sheet
2. **Set Status to PENDING**
3. **Click "Run Comparison"** from menu
4. **Watch results** appear automatically!

---

## Summary

✅ **System is ready for UI!**

The hybrid extraction system is fully implemented and accurate. You just need to:
1. Start the API server (local or Render)
2. Install Google Apps Script
3. Start using the UI!

The UI will run the **exact same pipeline** as command line, with all the accuracy improvements from the hybrid approach.
