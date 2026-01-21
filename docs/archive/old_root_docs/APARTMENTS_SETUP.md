# Apartments.com Scraper - Setup & Testing Guide

## ✅ What's Been Integrated

1. **New Scraper**: `src/scrapers/apartments_html_scraper.py`
   - Wraps your Selenium-based scraper
   - Returns standard format: `{success, markdown, metadata, raw_json, scraper}`
   - Works headless (good for AWS)

2. **Factory Integration**: `src/scrapers/scraper_factory.py`
   - Apartments.com is now a **specialized scraper** (not Firecrawl fallback)
   - Auto-detects `apartments.com` URLs
   - Routes to `ApartmentsHTMLScraper`

3. **Multi-Competitor Ready**: 
   - `setup_sheet_headers.py` already has `Apartments_URL` column
   - `run_scraper_api_only.py` already supports multiple competitors
   - `v0_property_comparison.py` will create `V0_Amber_vs_Apartments` sheets

## 📦 Installation Steps

### 1. Install Python Dependencies

```bash
# Install all dependencies (including new ones)
pip install -r requirements.txt

# Or install just the new ones:
pip install beautifulsoup4 undetected-chromedriver
```

**Note**: `undetected-chromedriver` is optional but recommended. If not installed, the scraper will fall back to regular Chrome driver.

### 2. Install Chrome & ChromeDriver

**macOS:**
```bash
# Install Chrome (if not already installed)
# Download from: https://www.google.com/chrome/

# Install ChromeDriver via Homebrew
brew install chromedriver

# Or let undetected-chromedriver handle it automatically
```

**Linux (for AWS):**
```bash
# Install Chrome
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt-get install ./google-chrome-stable_current_amd64.deb

# Install ChromeDriver
wget https://chromedriver.storage.googleapis.com/LATEST_RELEASE
# Download matching version from: https://chromedriver.chromium.org/
# Or use undetected-chromedriver which handles this automatically
```

### 3. Verify Installation

```bash
# Check dependencies
python3 check_dependencies.py

# Test scraper integration (without actual scraping)
python3 test_apartments_scraper.py

# Test with actual URL (optional - requires Chrome)
python3 test_apartments_scraper.py "https://www.apartments.com/presidential-towers-chicago-il/dsd9v8j/"
```

## 🧪 Testing the Full Flow

### Step 1: Add Test Property to Google Sheet

1. Open your Google Sheet (`Property_Comparison_Data_DEV` or production)
2. Go to `Input_Properties` sheet
3. Add a new row:
   - `Property_ID`: `P_TEST_APARTMENTS`
   - `Amber_URL`: (your Amber property URL)
   - `Apartments_URL`: `https://www.apartments.com/presidential-towers-chicago-il/dsd9v8j/`
   - `Status`: `pending`

### Step 2: Run Scraping

```bash
python3 run_scraper_api_only.py
```

**Expected Output:**
- Should detect `apartments` platform
- Should use `ApartmentsHTMLScraper` (not Firecrawl)
- Should write rows to `Raw_Scraped_Data` with `Platform = apartments`

### Step 3: Run Extraction

```bash
python3 run_extraction_step1.py
```

**Expected Output:**
- Should extract content for `Platform = apartments`
- Should write to `Content_Extraction` sheet

### Step 4: Run Comparison

```bash
python3 v0_property_comparison.py
```

**Expected Output:**
- Should create `V0_Amber_vs_Apartments` sheet (if not exists)
- Should write comparison results

## 🔍 Troubleshooting

### Issue: `ModuleNotFoundError: No module named 'bs4'`
**Solution**: `pip install beautifulsoup4`

### Issue: `ChromeDriver not found`
**Solution**: 
- Install ChromeDriver: `brew install chromedriver` (macOS) or download for Linux
- Or install `undetected-chromedriver` which handles it automatically

### Issue: `undetected_chromedriver` import fails
**Solution**: This is OK! The scraper will fall back to regular Chrome driver. Install with: `pip install undetected-chromedriver`

### Issue: Scraping fails with timeout
**Solution**: 
- Apartments.com pages can take 30-60 seconds to load
- Check your internet connection
- Try running with `headless=False` to see what's happening (edit `apartments_html_scraper.py`)

### Issue: Scraper uses Firecrawl instead of ApartmentsHTMLScraper
**Solution**: 
- Check that `apartments` is in `PLATFORM_PATTERNS` ✅ (already done)
- Check that `get_apartments_scraper` is in `scraper_map` ✅ (already done)
- Verify URL contains `apartments.com`

## 📊 What Gets Scraped

The Apartments.com scraper extracts:

- **Basic Info**: Property name, address, pricing
- **Media**: Images, videos, virtual tours (with counts)
- **Amenities**: Community amenities, apartment amenities, highlights
- **Floor Plans**: Room types with pricing and availability
- **Available Units**: Individual units with specific pricing
- **FAQs**: Frequently asked questions
- **Reviews**: Total review count and average rating
- **Fees & Policies**: Pet policy, deposits, lease terms

All this data flows into your existing pipeline automatically!

## 🚀 Next Steps

1. ✅ Install dependencies (`pip install -r requirements.txt`)
2. ✅ Test locally (`python3 test_apartments_scraper.py`)
3. ✅ Add test property to Google Sheet
4. ✅ Run full pipeline (`run_scraper_api_only.py` → `run_extraction_step1.py` → `v0_property_comparison.py`)
5. ✅ Verify data in sheets
6. 🔄 (Optional) Add apartments-specific extraction rules to `RuleBasedExtractor` for richer metrics

## 📝 Files Modified/Created

- ✅ `src/scrapers/apartments_html_scraper.py` (NEW)
- ✅ `src/scrapers/scraper_factory.py` (MODIFIED - added apartments support)
- ✅ `requirements.txt` (MODIFIED - added undetected-chromedriver)
- ✅ `test_apartments_scraper.py` (NEW - test script)
- ✅ `check_dependencies.py` (NEW - dependency checker)
- ✅ `APARTMENTS_SETUP.md` (NEW - this file)
