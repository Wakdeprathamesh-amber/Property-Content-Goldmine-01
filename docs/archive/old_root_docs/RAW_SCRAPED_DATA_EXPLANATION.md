# Raw_Scraped_Data Sheet: Column Explanation

## Why We Have 3 Content Formats

### 1. `Markdown_Content` (Human-Readable)
**Purpose**: Quick preview and debugging
- **Format**: Markdown text with headings, lists, paragraphs
- **Use Case**: 
  - Manual review by humans
  - Display in UI/dashboards
  - Quick checks without parsing JSON
- **Size**: Truncated to ~50K chars (Google Sheets limit)
- **Example**: 
  ```
  # Property Name
  Address, City
  
  ## Description
  Full property description...
  ```

### 2. `Raw_JSON_Data` (Complete Raw Data)
**Purpose**: Full fidelity data, primary extraction source
- **Format**: Complete JSON object from scraper
- **Use Case**:
  - **Primary source** for extraction step
  - Contains ALL data scraped from platform
  - Used by `RuleBasedExtractor` to extract sections
- **Size**: May be truncated in sheet, full data in backup files
- **Backup Location**: `scraped_json_backup/{Property_ID}_{platform}_raw.json`
- **Example**: 
  ```json
  {
    "property_name": "...",
    "amenities": {...},
    "floor_plans": [...],
    "reviews": {...}
  }
  ```

### 3. `Metadata_JSON` (Compact Summary)
**Purpose**: Quick access to key fields without parsing full JSON
- **Format**: Compact dictionary with essential fields
- **Use Case**:
  - Quick lookups and filtering
  - Summary views
  - Dashboard displays
  - Avoid parsing large JSON for simple queries
- **Size**: Small (~1-2K chars)
- **Example**:
  ```json
  {
    "title": "Property Name",
    "description": "Short description...",
    "images": ["url1", "url2"],
    "links": ["url1", "url2"]
  }
  ```

---

## Why Separate Structured JSON Columns?

We have separate columns for structured data (`Hero_Features_JSON`, `Payment_Details_JSON`, etc.) to:

1. **Avoid Truncation**: Google Sheets has cell size limits (~50K chars). Large JSON objects get truncated.
2. **Enable Efficient Extraction**: Extraction step can read specific sections without parsing entire `Raw_JSON_Data`
3. **Better Querying**: Can filter/search by specific sections
4. **Easier Debugging**: Can inspect individual sections without scrolling through huge JSON

**Example Flow:**
```
Raw_JSON_Data (may be truncated)
    ↓
Extract structured sections
    ↓
Store in separate columns:
    - Hero_Features_JSON
    - Payment_Details_JSON
    - Offers_JSON
    - etc.
    ↓
Extraction step reads from these columns
```

---

## All Columns Explained

### Core Identification (5 columns)
| Column | Purpose |
|--------|---------|
| `Property_ID` | Links to Input_Properties |
| `Platform` | Which platform (amber, uhomes, apartments) |
| `Property_Name` | Property name (quick reference) |
| `City` | Location (filtering/searching) |
| `Country` | Location (usually 'UK') |

### Content Formats (3 columns)
| Column | Purpose | Size |
|--------|---------|------|
| `Markdown_Content` | Human-readable preview | ~50K chars |
| `Raw_JSON_Data` | Complete raw data (extraction source) | May be truncated |
| `Metadata_JSON` | Compact summary (quick lookups) | ~1-2K chars |

### Structured Data (8 columns)
| Column | Purpose |
|--------|---------|
| `Hero_Features_JSON` | Hero section features (360 tour, video tour, map) |
| `Payment_Details_JSON` | Payment details (installments, deposit, guarantor) |
| `Offers_JSON` | Offers/promotions list |
| `Nearby_Properties_JSON` | Nearby properties list |
| `Room_Types_JSON` | Room types data |
| `Property_Metadata_JSON` | Additional property metadata |
| `Videos_JSON` | Videos list with details |
| `Virtual_Tours_JSON` | Virtual tours list |

### Quick Counts (6 columns)
| Column | Purpose |
|--------|---------|
| `Images_Count` | Total image count (quick reference) |
| `Images_URLs` | First 10 image URLs (comma-separated) |
| `Videos_Count` | Video count |
| `Virtual_Tours_Count` | Virtual tour count |
| `Links_Count` | Link count |
| `Word_Count` | Word count (from markdown) |

### Metadata (2 columns)
| Column | Purpose |
|--------|---------|
| `Scraper_Used` | Which scraper was used (debugging) |
| `Scraped_At` | Timestamp |

**Total: 24 columns**

---

## Data Flow

```
Scraper scrapes URL
    ↓
Returns: {
    'markdown': '...',      → Markdown_Content
    'raw_json': {...},       → Raw_JSON_Data
    'metadata': {...}        → Metadata_JSON
}
    ↓
Extract structured sections from raw_json
    ↓
Store in separate columns:
    - Hero_Features_JSON
    - Payment_Details_JSON
    - Offers_JSON
    - etc.
    ↓
Extract counts
    ↓
Store in count columns:
    - Images_Count
    - Videos_Count
    - etc.
```

---

## Why Not Just One Column?

**If we only had `Raw_JSON_Data`:**
- ❌ Would get truncated for large properties
- ❌ Extraction step would need to parse entire JSON every time
- ❌ No quick preview for humans
- ❌ No quick lookups without parsing

**Current structure (3 formats + structured columns):**
- ✅ Multiple access patterns (markdown, raw JSON, metadata)
- ✅ Avoids truncation (separate columns)
- ✅ Efficient extraction (read specific sections)
- ✅ Quick lookups (metadata, counts)
- ✅ Human-readable (markdown)

---

## Summary

**The 3 content formats serve different purposes:**
1. **Markdown_Content**: For humans to read
2. **Raw_JSON_Data**: For extraction step to process
3. **Metadata_JSON**: For quick lookups and filtering

**All columns are necessary** for:
- Efficient data storage (avoid truncation)
- Multiple access patterns (human vs machine)
- Efficient extraction (read specific sections)
- Quick lookups (counts, metadata)

**Current structure is optimal** ✅
