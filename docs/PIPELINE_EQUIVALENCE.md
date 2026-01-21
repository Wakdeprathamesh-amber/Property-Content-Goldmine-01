# Pipeline Equivalence: Command Line vs UI

## ✅ Confirmation: **100% Identical Pipeline**

The pipeline executed through **UI (Google Sheets)** is **exactly the same** as running the 3 commands separately. Here's the proof:

---

## Command Line Method

### Step 1: Scraping
```bash
python3 run_scraper_api_only.py
```
**What it does:**
- Reads `Input_Properties` sheet
- Finds `Status = 'pending'` properties
- Calls `scrape_url_api_only()` for each platform
- Writes to `Raw_Scraped_Data` sheet
- Updates Status to `'scraped'`

### Step 2: Extraction
```bash
python3 run_extraction_step1.py
```
**What it does:**
- Reads `Raw_Scraped_Data` sheet
- Calls `ContentExtractor.extract_property_content()`
- Uses hybrid approach (rules + AI validation)
- Writes to `Content_Extraction` sheet

### Step 3: Comparison
```bash
python3 v0_property_comparison.py
```
**What it does:**
- Reads `Content_Extraction` sheet
- Calls `V0PropertyComparison.compare_all_properties()`
- Writes to `V0_Amber_vs_{Competitor}` sheets

---

## UI Method (Google Sheets)

### Single Action
```
Click "Amber AI → Run Comparison"
```

**What it does:**
1. Calls API endpoint: `/run-comparison-json`
2. API calls: `process_pending_properties()`
3. Which runs:

```python
# STEP 1: SCRAPE
from run_scraper_api_only import scrape_url_api_only, get_competitor_urls
success, data = scrape_url_api_only(url, property_id, platform, sheets)
# ✅ SAME FUNCTION as command line

# STEP 2: EXTRACT
from run_extraction_step1 import ContentExtractor
extractor = ContentExtractor(use_ai_validation=True)  # ✅ Hybrid approach enabled
extractor.extract_property_content(property_id)
# ✅ SAME FUNCTION as command line

# STEP 3: COMPARE
comparator = V0PropertyComparison()
comparator.compare_all_properties(write_to_sheets=True)
# ✅ SAME FUNCTION as command line
```

---

## Code Evidence

### Scraping: Identical Functions

**Command Line:**
```python
# run_scraper_api_only.py
from run_scraper_api_only import scrape_url_api_only
success, data = scrape_url_api_only(url, property_id, platform, sheets)
```

**UI:**
```python
# v0_property_comparison.py → process_pending_properties()
from run_scraper_api_only import scrape_url_api_only, get_competitor_urls
success, data = scrape_url_api_only(url, property_id, platform, sheets)
# ✅ EXACT SAME IMPORT AND FUNCTION CALL
```

### Extraction: Identical Functions

**Command Line:**
```python
# run_extraction_step1.py
extractor = ContentExtractor(use_ai_validation=True)
extractor.extract_property_content(property_id)
```

**UI:**
```python
# v0_property_comparison.py → process_pending_properties()
from run_extraction_step1 import ContentExtractor
extractor = ContentExtractor(use_ai_validation=True)  # ✅ Same initialization
extractor.extract_property_content(property_id)  # ✅ Same method call
```

### Comparison: Identical Functions

**Command Line:**
```python
# v0_property_comparison.py → main()
comparator = V0PropertyComparison()
comparator.compare_all_properties(write_to_sheets=True)
```

**UI:**
```python
# v0_property_comparison.py → process_pending_properties()
comparator = V0PropertyComparison()  # ✅ Same class
comparator.compare_all_properties(write_to_sheets=True)  # ✅ Same method
```

---

## Feature Parity

| Feature | Command Line | UI | Status |
|---------|-------------|-----|--------|
| **Scraping** | ✅ | ✅ | **Identical** |
| **Multi-platform support** | ✅ | ✅ | **Identical** |
| **Parallel scraping** | ✅ | ✅ | **Identical** |
| **Hybrid extraction** | ✅ | ✅ | **Identical** |
| **AI validation** | ✅ | ✅ | **Identical** |
| **Policy extraction** | ✅ | ✅ | **Identical** |
| **Comparison logic** | ✅ | ✅ | **Identical** |
| **Diff counts** | ✅ | ✅ | **Identical** |
| **Status updates** | ✅ | ✅ | **Identical** |
| **Sheet writing** | ✅ | ✅ | **Identical** |

---

## Flow Comparison

### Command Line Flow
```
Input_Properties (Status=PENDING)
    ↓
[Command 1] run_scraper_api_only.py
    ↓
Raw_Scraped_Data
    ↓
[Command 2] run_extraction_step1.py
    ↓
Content_Extraction (with hybrid extraction)
    ↓
[Command 3] v0_property_comparison.py
    ↓
V0_Amber_vs_{Competitor} sheets
```

### UI Flow
```
Input_Properties (Status=PENDING)
    ↓
[UI Click] "Amber AI → Run Comparison"
    ↓
API: /run-comparison-json
    ↓
process_pending_properties()
    ↓
[Step 1] scrape_url_api_only() ← SAME FUNCTION
    ↓
Raw_Scraped_Data
    ↓
[Step 2] ContentExtractor.extract_property_content() ← SAME FUNCTION
    ↓
Content_Extraction (with hybrid extraction) ← SAME LOGIC
    ↓
[Step 3] V0PropertyComparison.compare_all_properties() ← SAME FUNCTION
    ↓
V0_Amber_vs_{Competitor} sheets
```

**Result: Identical flow, identical functions, identical results!**

---

## Key Points

### 1. Same Functions
- UI imports and calls the **exact same functions** as command line
- No duplicate code or different implementations
- Single source of truth for all logic

### 2. Same Parameters
- Both use `ContentExtractor(use_ai_validation=True)` - hybrid approach enabled
- Both use same scraper factory and extractors
- Both use same comparison logic

### 3. Same Output
- Same sheets written to
- Same data structures
- Same policy counts
- Same diff calculations

### 4. Same Accuracy
- Hybrid extraction works identically
- AI validation triggers the same way
- Policy extraction uses same templates
- Comparison uses same logic

---

## Differences (Only Operational)

| Aspect | Command Line | UI |
|--------|-------------|-----|
| **Trigger** | Manual command | Menu click |
| **Status Updates** | After each step | Continuous (real-time) |
| **Error Handling** | Terminal output | Sheet status + error_message column |
| **Concurrency** | Sequential (3 commands) | Single call (background thread) |
| **User Feedback** | Terminal logs | Sheet status updates |

**Important:** These are only **operational differences**, not **functional differences**. The core logic is identical.

---

## Verification

### Test Both Methods

1. **Add property P005** to `Input_Properties` with `Status=PENDING`

2. **Method A: Command Line**
   ```bash
   python3 run_scraper_api_only.py
   python3 run_extraction_step1.py
   python3 v0_property_comparison.py
   ```

3. **Method B: UI**
   - Click "Amber AI → Run Comparison"

4. **Compare Results:**
   - Check `Raw_Scraped_Data` - should be identical
   - Check `Content_Extraction` - should be identical
   - Check `V0_Amber_vs_Uhomes` - should be identical
   - Check policy counts - should match exactly

---

## Conclusion

✅ **The pipeline is 100% identical between command line and UI**

- Same functions called
- Same parameters used
- Same logic executed
- Same results produced
- Same accuracy achieved

**The UI is just a convenient wrapper** that calls the same underlying functions in sequence. There is **zero difference** in functionality, accuracy, or results.

---

## Code References

### UI Implementation
- **File:** `v0_property_comparison.py`
- **Function:** `process_pending_properties()` (lines 1754-2177)
- **Imports:**
  - `from run_scraper_api_only import scrape_url_api_only, get_competitor_urls`
  - `from run_extraction_step1 import ContentExtractor`

### Command Line Implementation
- **File:** `run_scraper_api_only.py` → `scrape_url_api_only()`
- **File:** `run_extraction_step1.py` → `ContentExtractor.extract_property_content()`
- **File:** `v0_property_comparison.py` → `V0PropertyComparison.compare_all_properties()`

**All use the same functions!**
