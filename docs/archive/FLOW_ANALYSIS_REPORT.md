# Content Extraction → V0 Comparison Flow Analysis Report

## Overview
This document analyzes the complete flow from content extraction to V0 sheet display to identify any mismatches or missing elements.

## Flow Architecture

### 1. Extraction Phase (`run_extraction_step1.py`)
**Source**: `Raw_Scraped_Data` sheet  
**Output**: `Content_Extraction` sheet

**Sections Extracted (11 total)**:
1. Hero & Media
2. Offers
3. About Property
4. Room Types
5. Amenities
6. Payment
7. Cancellation
8. FAQs
9. Nearby Properties
10. University Links
11. Reviews

**Key Data Structures**:
- Each section stored as JSON in `Content_JSON` column
- Additional metadata in separate columns (Item_Count, Word_Count, etc.)

### 2. V0 Comparison Phase (`v0_property_comparison.py`)
**Source**: `Content_Extraction` sheet  
**Output**: `V0_Amber_vs_{Competitor}` sheets

**Sections Compared (8 total)**:
1. Hero & Media
2. Offers
3. About Property
4. Room Types
5. Amenities
6. Payment & Cancellation (combined)
7. FAQs
8. Reviews

**Excluded Sections**:
- Nearby Properties (not compared)
- University Links (not compared)

## Field Mapping Verification

### ✅ Hero & Media
**Extraction Fields**:
- `image_count`
- `video_count`
- `virtual_tour_count`
- `live_count`
- `by_tenant_count`
- `has_map`

**V0 Comparison Fields**:
- ✅ Matches exactly

### ✅ Room Types
**Extraction Fields**:
- `room_type_count`
- `total_tenancies`
- `total_available_tenancies` ⭐
- `category_counts` (Studio, Ensuite, Non Ensuite)
- `category_tenancy_counts` ⭐
- `category_available_tenancy_counts` ⭐
- `room_types` (array with tenancies)

**V0 Comparison Fields**:
- ✅ All fields matched correctly
- ✅ Includes fallback logic for available tenancies

### ✅ Amenities
**Extraction Fields**:
- `amenity_count`
- `amenities` (array)
- Property-level only (UHomes filters by sub_type)

**V0 Comparison Fields**:
- ✅ Matches correctly
- ✅ Uses AI analysis for semantic matching

### ✅ Offers
**Extraction Fields**:
- `offer_count`
- `offers` (array)

**V0 Comparison Fields**:
- ✅ Matches correctly

### ✅ About Property
**Extraction Fields**:
- `word_count`
- `content`
- `highlights`
- `all_descriptions`

**V0 Comparison Fields**:
- ✅ Matches correctly
- ✅ Uses AI analysis for content comparison

### ✅ Payment & Cancellation
**Extraction Fields**:
- `Payment`: `installment_options`, `payment_methods`, `guarantor_required`, `deposit`, etc.
- `Cancellation`: `has_cancellation_policy`, `policy_text`, `detail_count`, etc.

**V0 Comparison Fields**:
- ✅ Combined into single section
- ✅ Uses AI analysis

### ✅ FAQs
**Extraction Fields**:
- `faq_count`
- `faqs` (array with question/answer)

**V0 Comparison Fields**:
- ✅ Matches correctly
- ✅ Uses AI analysis for gap identification

### ✅ Reviews
**Extraction Fields**:
- `review_count`
- `has_reviews`
- `avg_score`
- `score_desc`

**V0 Comparison Fields**:
- ✅ Matches correctly

## Potential Issues Found

### 1. ⚠️ Reviews Section Extraction
**Issue**: Reviews section may not be extracted consistently across platforms.

**Check Required**:
- Amber: Reviews come from HTML extraction (stored in `structured_data['reviews']`)
- UHomes: Reviews from API (`reviews.review_count`)
- University Living: Reviews from API (`rating`, `totalRated`)

**Status**: Extraction logic looks correct, but needs verification that all platforms populate this section.

### 2. ✅ Room Types Tenancy Matching
**Status**: Logic correctly uses:
- Price matching (±5% tolerance)
- Date overlap/closeness (±7 days)
- Duration matching (±2 weeks)

**No issues found**.

### 3. ✅ Available vs Total Tenancies
**Status**: Correctly separated:
- `total_tenancies`: All inventory
- `total_available_tenancies`: Only available (booking_status == 1 or is_available == True)
- `category_available_tenancy_counts`: Per-category available counts

**No issues found**.

### 4. ⚠️ Content_JSON Parsing
**Potential Issue**: If JSON parsing fails, comparison will have empty data.

**Mitigation**: Try-except blocks are in place, but should log warnings.

### 5. ✅ Hero & Media Counts
**Status**: 
- Images: Property-level only (excludes room images)
- Videos: All videos
- Virtual Tours: All virtual tours (360°, 3D, Matterport)
- Lives: UHomes-specific
- By Tenants: UHomes-specific

**No issues found**.

## Recommendations

### 1. Add Error Handling
- Log when Content_JSON parsing fails
- Log when expected fields are missing

### 2. Add Validation
- Verify all sections are extracted before comparison
- Check that required fields exist

### 3. Improve Logging
- Log field mismatches during comparison
- Show which sections were successfully compared

## Conclusion

**Overall Status**: ✅ **Flow is correctly implemented**

The extraction and comparison flow is well-structured with proper field mappings. The main areas to verify are:
1. Reviews section extraction across all platforms
2. Content_JSON parsing error handling
3. Missing data scenarios

All identified issues are minor and relate to edge cases or error handling, not core logic mismatches.

