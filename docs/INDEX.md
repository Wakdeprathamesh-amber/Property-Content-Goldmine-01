# Documentation Index

Complete documentation for the Property Content Goldmine system.

**Last Updated:** 2024-12-08  
**Status:** All bugs fixed, system production-ready

---

## 🚀 Quick Start

1. **[Quick Start Guide](QUICK_START.md)** - Add properties and run pipeline
2. **[UI Setup Guide](UI_SETUP_GUIDE.md)** - Run from Google Sheets
3. **[Main README](../README.md)** - Project overview

---

## 📖 Core Documentation

### Pipeline Flow
- **[01_SCRAPING.md](01_SCRAPING.md)** - How scraping works
- **[02_EXTRACTION.md](02_EXTRACTION.md)** - Content extraction process
- **[03_V0_COMPARISON.md](03_V0_COMPARISON.md)** - Comparison logic
- **[04_GOOGLE_SHEETS.md](04_GOOGLE_SHEETS.md)** - Sheet structure and usage
- **[05_ARCHITECTURE.md](05_ARCHITECTURE.md)** - System architecture

### Advanced Features
- **[PIPELINE_EQUIVALENCE.md](PIPELINE_EQUIVALENCE.md)** - CLI vs UI comparison

### Policies System
- **[POLICIES_GUIDE.md](POLICIES_GUIDE.md)** - Complete guide: Overview, methodology, architecture, accuracy analysis
- **[POLICIES_IMPLEMENTATION.md](POLICIES_IMPLEMENTATION.md)** - Technical implementation: Platform-specific details, fixes, best practices

### Deployment & Operations
- **[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)** - AWS production deployment
- **[DEV_PROD_WORKFLOW.md](DEV_PROD_WORKFLOW.md)** - Development workflow
- **[SETUP_AND_TESTING.md](SETUP_AND_TESTING.md)** - Setup and testing
- **[UI_SETUP_GUIDE.md](UI_SETUP_GUIDE.md)** - Google Sheets UI setup

### Security & Performance
- **[SECURITY_AND_RATE_LIMITING.md](SECURITY_AND_RATE_LIMITING.md)** - Security measures, rate limiting, scaling, parallelism
- **[IMPROVEMENTS_GUIDE.md](IMPROVEMENTS_GUIDE.md)** - Guide to implemented improvements

### Reference
- **[MULTI_COMPETITOR_IMPLEMENTATION.md](MULTI_COMPETITOR_IMPLEMENTATION.md)** - Multi-competitor support
- **[AI_PROMPT_MANAGEMENT.md](AI_PROMPT_MANAGEMENT.md)** - AI prompt configuration

---

## 📚 Quick Reference

### Common Tasks

**Add a property:**
1. Add row to `Input_Properties` sheet
2. Set `Status = PENDING`
3. Run pipeline (CLI or UI)

**Check policy counts:**
```bash
python3 verify_policy_counts.py
```

**Clear sheets:**
```bash
python3 clear_extraction_and_v0.py --yes
```

**Setup UI:**
1. Start API server: `python3 run_local_server.py`
2. Start ngrok: `ngrok http 8000`
3. Install Google Apps Script
4. Use "Amber AI" menu

---

## 🔍 Understanding Results

### Policy Counts
- **Amber_Count**: Policies Amber has
- **Competitor_Count**: Policies competitor has
- **Diff_Count**: Policies competitor has that Amber doesn't
- **Diff_Keys**: Specific policy keys to add

### Status Flow
```
PENDING → SCRAPING → SCRAPED → EXTRACTING → EXTRACTED → COMPARING → DONE
```

---

## 📁 Archive

Historical documentation and analysis files are in `archive/`:
- Old implementation notes
- Competitor analysis
- Development reports

---

**For the latest updates, see the main [README.md](../README.md)**
