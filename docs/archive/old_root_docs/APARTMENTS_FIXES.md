# Apartments.com Integration Fixes

## Issues Found & Fixed

### 1. ✅ Extraction Error: `'NoneType' object is not iterable`
**Problem**: `_extract_amenities()` didn't handle `apartments` platform, causing it to try to iterate over `None` when accessing `api_data.get('features', [])`.

**Fix**: Added apartments.com handling in `_extract_amenities()`:
- Extracts from `amenities` dict with `community`, `apartment`, `highlights` keys
- Handles the different data structure properly

**File**: `run_extraction_step1.py` (line ~1232)

---

### 2. ✅ Missing Apartments Support in RuleBasedExtractor
**Problem**: `RuleBasedExtractor.extract_from_api_data()` didn't handle `apartments` platform, so `rule_extracted` was empty.

**Fix**: 
- Added `_extract_apartments_api()` method to extract basic counts from apartments.com data
- Updated `extract_from_api_data()` to route `apartments` platform to new method

**File**: `src/rule_based_extractor.py`

---

### 3. ✅ Duplicate Header Error: `Extracted_At`
**Problem**: `Content_Extraction` sheet had duplicate `Extracted_At` headers, causing `get_all_records()` to fail.

**Fix**: 
- Enhanced `read_sheet()` to handle duplicate headers gracefully
- Added `expected_headers` parameter to deduplicate headers
- Updated `v0_property_comparison.py` to use expected headers when reading Content_Extraction

**Files**: 
- `src/sheets_manager.py` (enhanced `read_sheet()`)
- `v0_property_comparison.py` (uses expected headers)

---

### 4. ✅ Missing Apartments Support in Other Extraction Methods
**Problem**: Several extraction methods didn't handle apartments.com data structure:
- `_extract_about_property()` - didn't handle `description` field
- `_extract_room_types()` - didn't handle `floor_plans` and `available_units`
- `_extract_faqs()` - didn't handle `frequently_asked_questions`
- `_extract_hero_media()` - didn't handle media counts

**Fix**: Added apartments.com handling to all these methods:
- `_extract_about_property()`: Extracts from `description` field
- `_extract_room_types()`: Extracts from `floor_plans` and `available_units`
- `_extract_faqs()`: Extracts from `frequently_asked_questions`
- `_extract_hero_media()`: Uses direct counts from `api_data`

**File**: `run_extraction_step1.py`

---

## Data Structure Mapping

### Apartments.com → System Format

| Apartments Field | System Field | Notes |
|-----------------|--------------|-------|
| `amenities.community` | `amenities` (property-level) | Community amenities |
| `amenities.apartment` | `amenities` (all) | Unit-level amenities |
| `amenities.highlights` | `amenities` (property-level) | Featured amenities |
| `floor_plans` | `room_types` | Floor plan data |
| `available_units` | `tenancies` | Available units with pricing |
| `frequently_asked_questions` | `faqs` | FAQ list |
| `description` | `about_property` | Property description |
| `image_count` | `image_count` | Direct count |
| `video_count` | `video_count` | Direct count |
| `virtual_tour_count` | `virtual_tour_count` | Direct count |
| `total_renter_reviews` | `reviews` | Review data |

---

## Testing Status

### ✅ Fixed Issues
- [x] Amenities extraction error
- [x] RuleBasedExtractor missing apartments support
- [x] Duplicate header error
- [x] About Property extraction
- [x] Room Types extraction
- [x] FAQs extraction
- [x] Hero Media extraction

### 🧪 Ready to Test
The system should now:
1. ✅ Scrape apartments.com successfully
2. ✅ Extract all sections without errors
3. ✅ Handle duplicate headers gracefully
4. ✅ Compare Amber vs Apartments

---

## Next Test

Run the same property (P003) again from Google Sheets UI:
1. The scraping should work (already working)
2. The extraction should now succeed (was failing before)
3. The comparison should complete (was failing due to extraction error)

**Expected Result**: Status should go `PENDING` → `SCRAPING` → `EXTRACTING` → `COMPARING` → `DONE` ✅
