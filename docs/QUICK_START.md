# Quick Start: Adding Properties

## ✅ System Status: READY

The hybrid policy extraction system is ready to process new properties!

---

## Current Properties

- **P001**: scraped ✅
- **P002**: scraped ✅
- **P003**: scraped ✅
- **P004**: scraped ✅

---

## How to Add New Properties

### Step 1: Open Google Sheet

Go to: `Property_Comparison_Data_DEV` → `Input_Properties` sheet

### Step 2: Add New Row

Fill in these columns:

| Column | Value | Example |
|--------|-------|---------|
| `Property_ID` | Unique ID | `P005` |
| `Amber_URL` | Full Amber URL | `https://amberstudent.com/places/...` |
| `Uhomes_URL` | UHomes URL (optional) | `https://en.uhomes.com/uk/...` |
| `UniversityLiving_URL` | UL URL (optional) | `https://www.universityliving.com/...` |
| `Apartments_URL` | Apartments URL (optional) | `https://www.apartments.com/...` |
| `Status` | **PENDING** | `PENDING` |
| `Created_At` | (leave blank) | |

**Important**: 
- At least one competitor URL is required
- Status must be `PENDING` for new properties

### Step 3: Run Pipeline

```bash
# Full pipeline (recommended)
python3 run_scraper_api_only.py      # Step 1: Scrape
python3 run_extraction_step1.py      # Step 2: Extract (with AI validation)
python3 v0_property_comparison.py   # Step 3: Compare
```

Or run individually if you only need specific steps.

---

## What Happens

1. **Scraping**: Extracts raw data from all provided URLs
2. **Extraction**: 
   - Rule-based extraction (fast, free)
   - AI validation when confidence is low (catches edge cases)
   - Merges results intelligently
3. **Comparison**: Compares Amber vs competitors, calculates policy gaps

---

## Expected Results

After running, you'll see:

### In `Input_Properties`:
- Status updates: `PENDING` → `SCRAPING` → `SCRAPED` → `EXTRACTING` → `EXTRACTED` → `COMPARING` → `DONE`

### In Output Sheets:
- **Raw_Scraped_Data**: Raw JSON data from all platforms
- **Content_Extraction**: Extracted content with policy counts
- **V0_Amber_vs_{Competitor}**: Comparison results with:
  - Policy counts (Amber vs Competitor)
  - Diff_Count (policies competitor has that Amber doesn't)
  - Diff_Keys (specific policy keys to add)

---

## Verify Results

```bash
# Check policy counts
python3 verify_policy_counts.py
```

This shows:
- Policy counts for each property
- Whether AI validation found additional policies
- Any missing data

---

## Example: Adding P005

### 1. Add to Sheet

| Property_ID | Amber_URL | Uhomes_URL | Status |
|-------------|-----------|------------|--------|
| P005 | `https://amberstudent.com/places/...` | `https://en.uhomes.com/uk/...` | `PENDING` |

### 2. Run

```bash
python3 run_scraper_api_only.py
python3 run_extraction_step1.py
python3 v0_property_comparison.py
```

### 3. Check Results

- Status should be `DONE`
- Check `V0_Amber_vs_Uhomes` for comparison
- Run `verify_policy_counts.py` to verify accuracy

---

## Troubleshooting

### Property Not Processing?
- ✅ Check Status is `PENDING`
- ✅ Verify URLs are valid
- ✅ Ensure at least one competitor URL

### Extraction Issues?
- ✅ Check `Raw_Scraped_Data` has data
- ✅ Verify AI API keys if using hybrid approach
- ✅ Check logs for errors

### Comparison Issues?
- ✅ Ensure both Amber and competitor data exist
- ✅ Check `Content_Extraction` sheet
- ✅ Verify AI analyzer is configured

---

## Full Documentation

See `docs/ADDING_PROPERTIES_GUIDE.md` for detailed instructions.

---

## Ready to Go! 🚀

The system is ready. Just:
1. Add properties to `Input_Properties` sheet
2. Set Status to `PENDING`
3. Run the pipeline
4. Check results!
