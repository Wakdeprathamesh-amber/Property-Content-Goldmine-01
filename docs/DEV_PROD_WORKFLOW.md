# DEV vs PROD Workflow Guide

## Overview

The codebase uses two Google Sheets:
- **`Property_Comparison_Data_DEV`** - Development/Testing environment (default)
- **`Property_Comparison_Data`** - Production environment

All development and testing should happen in the DEV spreadsheet. Only move to PROD when everything is tested and verified.

---

## Configuration

### Environment Variable

The spreadsheet is controlled by the `SPREADSHEET_NAME` environment variable:

```bash
# Development (default)
export SPREADSHEET_NAME=Property_Comparison_Data_DEV

# Production (only after testing)
export SPREADSHEET_NAME=Property_Comparison_Data
```

### Using .env File

Create a `.env` file in the project root:

```bash
# .env file
SPREADSHEET_NAME=Property_Comparison_Data_DEV
```

This file is automatically loaded by scripts using `python-dotenv`.

---

## Development Workflow

### 1. Initial Setup

1. **Ensure DEV spreadsheet exists**:
   - Create or use existing `Property_Comparison_Data_DEV` Google Sheet
   - Share it with your service account email
   - Set up headers: `python3 setup_sheet_headers.py`

2. **Set environment** (if not using .env):
   ```bash
   export SPREADSHEET_NAME=Property_Comparison_Data_DEV
   ```

### 2. Development Process

1. **Add test properties** to `Input_Properties` sheet in DEV
2. **Run pipeline**:
   ```bash
   python3 run_single_property_test.py PROP_001
   ```
3. **Verify results** in DEV spreadsheet
4. **Clear and retest** as needed:
   ```bash
   python3 force_clear_all_sheets.py
   ```

### 3. Testing Checklist

Before moving to PROD:
- [ ] All properties scrape successfully
- [ ] Content extraction is accurate
- [ ] Comparison results are correct
- [ ] AI analysis works correctly
- [ ] No errors in logs
- [ ] Sheet formatting looks good

---

## Production Workflow

### ⚠️ IMPORTANT: Only move to PROD after thorough testing in DEV!

### Moving to Production

1. **Set production environment**:
   ```bash
   export SPREADSHEET_NAME=Property_Comparison_Data
   ```

2. **Verify you're using PROD**:
   ```bash
   python3 -c "from src.config import get_spreadsheet_name; print(f'Using: {get_spreadsheet_name()}')"
   ```

3. **Run pipeline**:
   ```bash
   python3 run_single_property_test.py PROP_001
   ```

### Production Checklist

- [ ] Verified environment variable is set to PROD
- [ ] Double-checked spreadsheet name in output
- [ ] All data in DEV looks correct
- [ ] Backed up any existing PROD data (if needed)
- [ ] Tested with one property first

---

## Script Behavior

### Scripts that use DEV by default:

- `run_single_property_test.py` - Uses DEV
- `clear_all_sheets_data.py` - Uses DEV
- `force_clear_all_sheets.py` - Uses DEV
- `reset_dev_sheets.py` - Always uses DEV (explicitly)

### Scripts that respect SPREADSHEET_NAME:

- `run_scraper_api_only.py`
- `run_extraction_step1.py`
- `v0_property_comparison.py`
- `setup_sheet_headers.py`

---

## Safety Features

1. **Default to DEV**: All scripts default to DEV spreadsheet to prevent accidental PROD writes
2. **Environment Variable Check**: Scripts verify which spreadsheet they're using
3. **Clear Warnings**: Output clearly shows which spreadsheet is being used

---

## Quick Reference

```bash
# Check current environment
python3 -c "from src.config import get_spreadsheet_name, is_development, is_production; print(f'Sheet: {get_spreadsheet_name()}'); print(f'DEV: {is_development()}, PROD: {is_production()}')"

# Switch to DEV
export SPREADSHEET_NAME=Property_Comparison_Data_DEV

# Switch to PROD (use with caution!)
export SPREADSHEET_NAME=Property_Comparison_Data
```

---

## Troubleshooting

### "I'm writing to the wrong spreadsheet"
- Check `SPREADSHEET_NAME` environment variable
- Verify in script output: `✅ Connected to Google Sheet: ...`
- Use the quick reference command above to verify

### "Scripts still use PROD"
- Ensure `.env` file exists and has `SPREADSHEET_NAME=Property_Comparison_Data_DEV`
- Or set environment variable in your shell session
- Check script output for which spreadsheet it connects to

---

## Best Practices

1. **Always test in DEV first**
2. **Never run bulk operations on PROD without testing**
3. **Double-check environment before running**
4. **Keep DEV and PROD sheets separate**
5. **Use clear property IDs that indicate test vs real data**

