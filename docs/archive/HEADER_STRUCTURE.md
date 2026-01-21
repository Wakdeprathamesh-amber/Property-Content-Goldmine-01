# Header Structure - V0 Comparison Sheet

## Current Structure (48 columns total)

### Row 1 (Section Headers - Merged):
1. **Property_ID** (Column A)
2. **Property_Name** (Column B)  
3. **Link** (Column C)
4. **Hero & Media** (Columns D-M, 10 columns) - Merged
5. **Offers** (Columns N-O, 2 columns) - Merged
6. **About Property** (Columns P-Q, 2 columns) - Merged
7. **Room Types** (Columns R-AF, 20 columns) - Merged
8. **Amenities** (Columns AG-AJ, 4 columns) - Merged
9. **Payment & Cancellation** (Column AK, 1 column) - Single column
10. **FAQs** (Columns AL-AN, 3 columns) - Merged ⭐
11. **Reviews** (Columns AO-AP, 2 columns) - Merged
12. **Total Improvement Areas** (Column AQ, 1 column) - Single column, spans 3 rows

### Row 2 (Sub-section Headers):

**FAQs Sub-sections:**
- Column AL: "Count" (merged across AL-AM for Amber/UHomes)
- Column AN: "Missing FAQs (AI)"

### Row 3 (Platform Headers):

**FAQs Platforms:**
- Column AL: "Amber"
- Column AM: "UHomes"  
- Column AN: "(JSON List)"

## FAQ Section Details

**Location:** Columns AL, AM, AN (indices 42, 43, 44 in 0-indexed)

**Structure:**
```
Row 1: [FAQs] merged across AL-AN
Row 2: [Count] merged AL-AM | [Missing FAQs (AI)]
Row 3: [Amber] | [UHomes] | [(JSON List)]
```

**Data:**
- Column AL: FAQ count (Amber)
- Column AM: FAQ count (UHomes)
- Column AN: Missing FAQs JSON (AI analysis result)

## Verification

To verify FAQs are visible:
1. Look at column AL (should show "FAQs" in row 1)
2. Row 2 should show "Count" (merged) and "Missing FAQs (AI)"
3. Row 3 should show "Amber", "UHomes", "(JSON List)"
4. Data rows should show FAQ counts and missing FAQs JSON

## Common Issues

1. **If FAQs header not visible**: The merge might have failed. Check if individual cells show "FAQs"
2. **If columns appear misaligned**: Refresh the sheet or check if old merged cells weren't cleared
3. **If data doesn't match headers**: Verify row generation matches header structure

