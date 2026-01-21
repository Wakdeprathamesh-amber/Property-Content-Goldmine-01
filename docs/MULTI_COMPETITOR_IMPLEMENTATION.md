# Multi-Competitor Implementation Guide

**Date:** December 2024  
**Status:** Implementation Guide  
**Purpose:** Extend system from 2 competitors (Amber vs UHomes) to support N competitors

---

## Executive Summary

This document outlines the approach for extending the Property Content Goldmine system to support multiple competitors while maintaining simplicity and excellent user experience.

### Key Decisions

1. **Input Schema:** Denormalized (columns per competitor) - Better UX
2. **Storage:** Already supports N platforms - No changes needed
3. **Visualization:** Separate sheets per competitor pair - Clean and focused

---

## Architecture Overview

### Current State
- ✅ **2 Platforms:** Amber vs UHomes (hardcoded)
- ✅ **Fixed Input:** `Amber_URL` and `Uhomes_URL` columns
- ✅ **2-Way Comparison:** Amber vs UHomes only
- ✅ **Storage:** Already supports N platforms via `Platform` column

### Target State
- 🎯 **N Platforms:** Amber vs Competitor1, Competitor2, Competitor3, ...
- 🎯 **Flexible Input:** Columns for all competitors (nulls allowed)
- 🎯 **N-Way Comparison:** Compare Amber vs each competitor separately
- 🎯 **Separate Sheets:** One sheet per competitor pair

---

## Input Schema Design

### Approach: Denormalized (Columns per Competitor)

**Rationale:**
- ✅ **Better UX:** Users see all competitors at a glance
- ✅ **Easier to Use:** No need to understand normalized data structure
- ✅ **Clear Intent:** Shows which competitors are being compared
- ✅ **Flexible:** Null values are fine - system skips scraping for null URLs
- ✅ **Familiar:** Similar to current structure

### Input_Properties Sheet Structure

**Headers:**
```
Property_ID | Amber_URL | Uhomes_URL | UniversityLiving_URL | UniAcco_URL | Apartments_URL | Casita_URL | StudentCom_URL | Status | Created_At
```

**Example Data:**
```
P001 | https://amberstudent.com/... | https://uhomes.com/... | https://universityliving.com/... | NULL | NULL | NULL | NULL | PENDING | 2024-12-08
P002 | https://amberstudent.com/... | https://uhomes.com/... | NULL | https://uniacco.com/... | NULL | NULL | NULL | PENDING | 2024-12-08
```

**Key Points:**
- Each competitor gets its own column
- NULL values are allowed (system skips scraping)
- Only competitors with URLs are processed
- Easy to add new competitors (just add column)

### Implementation

**File:** `setup_sheet_headers.py`

```python
def setup_input_properties_headers():
    """Set up Input_Properties with all competitor columns"""
    
    headers = [
        'Property_ID',
        'Amber_URL',
        'Uhomes_URL',
        'UniversityLiving_URL',  # NEW
        'UniAcco_URL',           # NEW
        'Apartments_URL',        # NEW
        'Casita_URL',            # NEW (if needed)
        'StudentCom_URL',        # NEW (if needed)
        'AccommodationForStudents_URL',  # NEW (if needed)
        'Status',
        'Created_At'
    ]
    
    sheets.setup_headers('Input_Properties', headers)
```

**File:** `run_scraper_api_only.py` (or scraping orchestrator)

```python
def get_competitor_urls(row):
    """Extract competitor URLs from input row, skipping nulls"""
    competitors = {}
    
    # Define competitor columns (can be config-driven)
    competitor_columns = {
        'amber': 'Amber_URL',
        'uhomes': 'Uhomes_URL',
        'universityliving': 'UniversityLiving_URL',
        'uniacco': 'UniAcco_URL',
        'apartments': 'Apartments_URL',
        'casita': 'Casita_URL',
        'studentcom': 'StudentCom_URL',
        # ... add more as needed
    }
    
    for platform, column in competitor_columns.items():
        url = row.get(column)
        if url and pd.notna(url) and str(url).strip():
            competitors[platform] = url.strip()
    
    return competitors

def scrape_property(input_row):
    """Scrape property for all competitors with URLs"""
    
    property_id = input_row['Property_ID']
    competitor_urls = get_competitor_urls(input_row)
    
    scraped_data = []
    
    for platform, url in competitor_urls.items():
        if url:  # Only scrape if URL exists
            try:
                scraper = factory.get_scraper(platform)
                result = scraper.scrape_url(url)
                
                scraped_data.append({
                    'Property_ID': property_id,
                    'Platform': platform,
                    'Property_Name': result.get('property_name'),
                    # ... other fields
                })
            except Exception as e:
                logger.error(f"Failed to scrape {platform} for {property_id}: {e}")
    
    return scraped_data
```

---

## Storage Layer

### Raw Data Storage

**Current Structure:** ✅ Already supports N platforms

**Sheet:** `Raw_Scraped_Data`

**Columns:**
- `Property_ID`
- `Platform` (amber, uhomes, universityliving, etc.)
- `Property_Name`
- `City`
- `Country`
- `Markdown_Content`
- `Raw_JSON_Data`
- ... (other fields)

**Example Data:**
```
Property_ID | Platform          | Property_Name | City      | ...
P001        | amber            | Property A    | Manchester| ...
P001        | uhomes            | Property A    | Manchester| ...
P001        | universityliving  | Property A    | Manchester| ...
P001        | uniacco           | Property A    | Manchester| ...
```

**Key Points:**
- ✅ Each platform gets separate row
- ✅ `Platform` column identifies the source
- ✅ No changes needed - already supports N platforms

### Extracted Data Storage

**Current Structure:** ✅ Already supports N platforms

**Sheet:** `Content_Extraction`

**Columns:**
- `Property_ID`
- `Platform` (amber, uhomes, universityliving, etc.)
- `Property_Name`
- `Section_Name` (Hero & Media, Room Types, etc.)
- `Content_JSON`
- `Item_Count`
- ... (other fields)

**Example Data:**
```
Property_ID | Platform          | Section_Name | Content_JSON | ...
P001        | amber            | Hero & Media | {...}       | ...
P001        | uhomes            | Hero & Media | {...}       | ...
P001        | universityliving  | Hero & Media | {...}       | ...
P001        | amber            | Room Types   | {...}       | ...
P001        | uhomes            | Room Types   | {...}       | ...
P001        | universityliving  | Room Types   | {...}       | ...
```

**Key Points:**
- ✅ Each platform × section gets separate row
- ✅ `Platform` column identifies the source
- ✅ No changes needed - already supports N platforms

---

## Comparison & Visualization

### Approach: Separate Sheets per Competitor Pair

**Rationale:**
- ✅ **Clean View:** Focused comparison, easy to read
- ✅ **No Column Limits:** Each sheet has 2 columns per metric (Amber | Competitor)
- ✅ **Consistent Structure:** Same 3-row header as current V0_Comparison_Results
- ✅ **Easy to Navigate:** One sheet per competitor pair

### Sheet Structure

**Sheet Names:**
```
V0_Comparison_Amber_vs_UHomes
V0_Comparison_Amber_vs_UniversityLiving
V0_Comparison_Amber_vs_UniAcco
V0_Comparison_Amber_vs_Apartments
...
```

**Each Sheet Structure:**
- **Row 1:** Section names (merged across columns)
  - Hero & Media, Offers, About Property, Room Types, Amenities, Payment, Cancellation, FAQs, Nearby Properties, University Links

- **Row 2:** Sub-section names
  - Images, Videos, Virtual Tours, Lives, By Tenants
  - Count, Word Count, Room Type Count, Available Tenancies, etc.

- **Row 3:** Platform names
  - Amber | Competitor (alternating)

- **Row 4+:** Data rows (one per property)

**Example:**
```
Row 1: [Hero & Media] merged | [Offers] merged | [Room Types] merged | ...
Row 2: [Images] | [Videos] | [Count] | [Available Tenancies] | ...
Row 3: [Amber] | [UHomes] | [Amber] | [UHomes] | ...
Row 4: P001 | Property A | 10 | 15 | 2 | 3 | ...
```

### Implementation

**File:** `v0_property_comparison.py`

```python
class V0PropertyComparison:
    """V0 Property Comparison Tool - Supports N competitors"""
    
    def compare_property(self, property_id: str):
        """Compare property - Amber vs each competitor"""
        
        # Get all platforms for this property
        platforms = self._get_platforms_for_property(property_id)
        # Returns: ['amber', 'uhomes', 'universityliving']
        
        # Compare Amber vs each competitor
        for competitor in platforms:
            if competitor != 'amber':
                comparison = self._compare_pair(property_id, 'amber', competitor)
                
                # Write to separate sheet
                sheet_name = f"V0_Comparison_Amber_vs_{competitor.title()}"
                self._ensure_sheet_exists(sheet_name)
                self._write_comparison_sheet(sheet_name, comparison)
    
    def _get_platforms_for_property(self, property_id: str) -> List[str]:
        """Get all platforms that have data for this property"""
        # Read from Content_Extraction sheet
        df = self.sheets.read_sheet('Content_Extraction')
        property_data = df[df['Property_ID'] == property_id]
        platforms = property_data['Platform'].unique().tolist()
        return platforms
    
    def _compare_pair(self, property_id: str, platform1: str, platform2: str) -> Dict:
        """Compare two platforms for a property"""
        # Get data for both platforms
        platform1_data = self._get_platform_data(property_id, platform1)
        platform2_data = self._get_platform_data(property_id, platform2)
        
        # Compare each section
        comparisons = {}
        for section in SECTIONS:
            comparisons[section] = self._compare_section(
                section, platform1_data, platform2_data
            )
        
        return comparisons
    
    def _ensure_sheet_exists(self, sheet_name: str):
        """Create comparison sheet if it doesn't exist"""
        try:
            self.sheets.read_sheet(sheet_name)
        except ValueError:
            # Sheet doesn't exist, create it
            self.sheets.create_sheet(sheet_name, rows=1000, cols=50)
            self._setup_comparison_headers(sheet_name)
    
    def _setup_comparison_headers(self, sheet_name: str):
        """Set up 3-row header structure for comparison sheet"""
        # Same structure as current V0_Comparison_Results
        # Row 1: Section names (merged)
        # Row 2: Sub-section names
        # Row 3: Platform names (Amber | Competitor)
        pass
```

**File:** `setup_sheet_headers.py`

```python
def setup_comparison_sheets():
    """Set up comparison sheets for all competitor pairs"""
    
    competitors = [
        'UHomes',
        'UniversityLiving',
        'UniAcco',
        'Apartments',
        # ... add more as needed
    ]
    
    for competitor in competitors:
        sheet_name = f"V0_Comparison_Amber_vs_{competitor}"
        setup_comparison_sheet_headers(sheet_name)
```

---

## Data Flow

### Complete Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    INPUT LAYER                              │
│  Input_Properties (Denormalized)                            │
│  Property_ID | Amber_URL | UHomes_URL | UniversityLiving_URL | ... │
│  ✅ NULL values allowed - system skips scraping            │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                  SCRAPING LAYER                             │
│  For each competitor with URL:                              │
│  1. Detect platform from URL                                │
│  2. Get appropriate scraper from factory                    │
│  3. Scrape property data                                    │
│  4. Store in Raw_Scraped_Data (Platform column)            │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              RAW DATA STORAGE                               │
│  Raw_Scraped_Data                                           │
│  Property_ID | Platform | Property_Name | ...              │
│  ✅ Already supports N platforms                            │
│  ✅ Each platform gets separate row                        │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              EXTRACTION LAYER                               │
│  For each platform:                                         │
│  1. Get platform-specific extractor                         │
│  2. Extract all 10 sections                                 │
│  3. Store in Content_Extraction (Platform column)          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│          EXTRACTED DATA STORAGE                             │
│  Content_Extraction                                         │
│  Property_ID | Platform | Section_Name | Content_JSON | ... │
│  ✅ Already supports N platforms                            │
│  ✅ Each platform × section gets separate row              │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│            COMPARISON LAYER                                 │
│  For each competitor (excluding Amber):                    │
│  1. Compare Amber vs Competitor                            │
│  2. Generate comparison results                             │
│  3. Write to separate sheet                                 │
│     V0_Comparison_Amber_vs_{Competitor}                    │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│         COMPARISON RESULTS STORAGE                           │
│  V0_Comparison_Amber_vs_UHomes                             │
│  V0_Comparison_Amber_vs_UniversityLiving                    │
│  V0_Comparison_Amber_vs_UniAcco                            │
│  ... (one sheet per competitor pair)                        │
│  ✅ Same 3-row header structure as current                 │
│  ✅ Easy to read and compare                               │
└─────────────────────────────────────────────────────────────┘
```

---

## Implementation Checklist

### Phase 1: Input Schema Setup (1 week)

- [ ] Update `setup_sheet_headers.py` to add competitor columns
- [ ] Add columns: `UniversityLiving_URL`, `UniAcco_URL`, `Apartments_URL`, etc.
- [ ] Update `Input_Properties` sheet with new headers
- [ ] Test with sample data

**Files to Modify:**
- `setup_sheet_headers.py`

### Phase 2: Scraping Logic (1 week)

- [ ] Create `get_competitor_urls()` function
- [ ] Update scraping orchestrator to handle multiple URL columns
- [ ] Add platform detection for new competitors
- [ ] Test scraping with multiple competitors

**Files to Modify:**
- `run_scraper_api_only.py` (or scraping orchestrator)
- `src/scrapers/scraper_factory.py` (add platform detection)

### Phase 3: Extraction Logic (2 weeks)

- [ ] Refactor extraction to use platform-specific extractors (if needed)
- [ ] Create extractors for new platforms (University Living, etc.)
- [ ] Test extraction with multiple platforms

**Files to Modify:**
- `run_extraction_step1.py`
- `src/rule_based_extractor.py` (or create platform-specific extractors)

### Phase 4: Comparison Logic (2 weeks)

- [ ] Update `V0PropertyComparison` to support N competitors
- [ ] Implement `_compare_pair()` method
- [ ] Implement dynamic sheet creation
- [ ] Update header setup for new sheets
- [ ] Test comparison with multiple competitors

**Files to Modify:**
- `v0_property_comparison.py`
- `setup_sheet_headers.py` (add comparison sheet setup)

### Phase 5: Testing & Validation (1 week)

- [ ] Test with 3+ competitors
- [ ] Validate data accuracy
- [ ] Test sheet generation
- [ ] Performance testing
- [ ] User acceptance testing

---

## Code Examples

### Example 1: Getting Competitor URLs

```python
def get_competitor_urls(row):
    """Extract competitor URLs from input row, skipping nulls"""
    import pandas as pd
    
    competitors = {}
    
    # Define competitor columns
    competitor_columns = {
        'amber': 'Amber_URL',
        'uhomes': 'Uhomes_URL',
        'universityliving': 'UniversityLiving_URL',
        'uniacco': 'UniAcco_URL',
        'apartments': 'Apartments_URL',
    }
    
    for platform, column in competitor_columns.items():
        url = row.get(column)
        if url and pd.notna(url) and str(url).strip():
            competitors[platform] = url.strip()
    
    return competitors

# Usage:
input_row = {
    'Property_ID': 'P001',
    'Amber_URL': 'https://amberstudent.com/...',
    'Uhomes_URL': 'https://uhomes.com/...',
    'UniversityLiving_URL': 'https://universityliving.com/...',
    'UniAcco_URL': None,  # Will be skipped
    'Apartments_URL': None,  # Will be skipped
}

competitor_urls = get_competitor_urls(input_row)
# Returns: {'amber': 'https://...', 'uhomes': 'https://...', 'universityliving': 'https://...'}
```

### Example 2: Scraping Multiple Competitors

```python
def scrape_property(input_row, factory):
    """Scrape property for all competitors with URLs"""
    from src.utils.logger import setup_logger
    
    logger = setup_logger("Scraping")
    property_id = input_row['Property_ID']
    competitor_urls = get_competitor_urls(input_row)
    
    scraped_data = []
    
    for platform, url in competitor_urls.items():
        try:
            logger.info(f"Scraping {platform} for {property_id}")
            scraper = factory.scrape_url(url, platform=platform)
            
            scraped_data.append({
                'Property_ID': property_id,
                'Platform': platform,
                'Property_Name': scraper.get('property_name'),
                'Raw_JSON_Data': json.dumps(scraper),
                # ... other fields
            })
        except Exception as e:
            logger.error(f"Failed to scrape {platform} for {property_id}: {e}")
    
    return scraped_data
```

### Example 3: Comparison Logic

```python
def compare_property(property_id: str, sheets_manager):
    """Compare property - Amber vs each competitor"""
    
    # Get all platforms for this property
    df = sheets_manager.read_sheet('Content_Extraction')
    property_data = df[df['Property_ID'] == property_id]
    platforms = property_data['Platform'].unique().tolist()
    
    # Compare Amber vs each competitor
    for competitor in platforms:
        if competitor != 'amber':
            comparison = compare_pair(property_id, 'amber', competitor, sheets_manager)
            
            # Write to separate sheet
            sheet_name = f"V0_Comparison_Amber_vs_{competitor.title()}"
            ensure_sheet_exists(sheet_name, sheets_manager)
            write_comparison_sheet(sheet_name, comparison, sheets_manager)
```

---

## Benefits of This Approach

### 1. User Experience
- ✅ **Intuitive:** Users see all competitors in one row
- ✅ **Flexible:** Easy to add/remove competitors (just add/remove columns)
- ✅ **Clear:** Shows which competitors are being compared
- ✅ **Simple:** No need to understand normalized data structure

### 2. Implementation
- ✅ **Minimal Changes:** Storage layer already supports N platforms
- ✅ **Incremental:** Can add competitors one at a time
- ✅ **Maintainable:** Clear separation of concerns
- ✅ **Scalable:** Easy to add more competitors

### 3. Visualization
- ✅ **Clean:** Separate sheets per pair - easy to read
- ✅ **Focused:** Each sheet shows one comparison
- ✅ **Consistent:** Same structure as current V0_Comparison_Results
- ✅ **No Limits:** No column limit issues

---

## Migration Strategy

### For Existing Data

**Option 1: Manual Migration**
- Users manually add new competitor columns
- Fill in URLs for properties they want to compare
- Leave NULL for competitors not being compared

**Option 2: Automated Migration**
- Script to add new columns to existing `Input_Properties` sheet
- Existing `Amber_URL` and `Uhomes_URL` remain unchanged
- New columns added with NULL values

### For New Properties

- Use new schema from the start
- Add URLs for all competitors being compared
- Leave NULL for competitors not being compared

---

## Future Enhancements

### Phase 2: Summary Sheet (Optional)

Create a summary sheet showing all competitors at once:
```
V0_Comparison_Summary
- Property_ID | Property_Name | Amber | UHomes | UniversityLiving | UniAcco | ...
- Key metrics only (image count, room types, etc.)
```

### Phase 3: N-Way Comparison (Optional)

Compare Amber vs all competitors simultaneously:
- Identify best/worst across all platforms
- Aggregate insights
- Cross-platform analysis

---

## Conclusion

This approach provides:
- ✅ **Better UX:** Denormalized input schema
- ✅ **Minimal Changes:** Storage already supports N platforms
- ✅ **Clean Visualization:** Separate sheets per pair
- ✅ **Scalable:** Easy to add more competitors
- ✅ **Maintainable:** Clear structure and separation

**Estimated Implementation Time:** 5-7 weeks

**Next Steps:**
1. Review and approve this approach
2. Start with Phase 1 (Input Schema Setup)
3. Incrementally add competitors
4. Test and validate at each phase

---

**Last Updated:** December 2024  
**Status:** Implementation Guide - Ready for Development

