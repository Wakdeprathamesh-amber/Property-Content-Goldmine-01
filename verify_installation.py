"""Quick verification that everything is installed and working"""

import sys

print("\n" + "="*60)
print("INSTALLATION VERIFICATION")
print("="*60)

all_ok = True

# Check core dependencies
print("\n📦 Core Dependencies:")
try:
    import selenium
    print("✅ selenium")
except ImportError:
    print("❌ selenium")
    all_ok = False

try:
    import bs4
    print("✅ beautifulsoup4")
except ImportError:
    print("❌ beautifulsoup4")
    all_ok = False

# Check optional dependencies
print("\n📦 Optional Dependencies:")
try:
    import undetected_chromedriver as uc
    print("✅ undetected-chromedriver")
except ImportError:
    print("⚠️  undetected-chromedriver (optional - will use regular Chrome)")

# Check scraper integration
print("\n🔧 Integration Check:")
try:
    from src.scrapers.scraper_factory import ScraperFactory, PLATFORM_PATTERNS
    print("✅ ScraperFactory imported")
    
    factory = ScraperFactory()
    supported = factory.get_supported_platforms()
    
    if supported.get('apartments'):
        print("✅ Apartments.com registered as specialized scraper")
    else:
        print("❌ Apartments.com NOT registered")
        all_ok = False
    
    if 'apartments' in PLATFORM_PATTERNS:
        print("✅ Apartments.com in platform patterns")
    else:
        print("❌ Apartments.com NOT in platform patterns")
        all_ok = False
    
    # Test detection
    test_url = "https://www.apartments.com/test"
    detected = factory.detect_platform(test_url)
    if detected == 'apartments':
        print("✅ Platform detection works")
    else:
        print(f"❌ Platform detection failed (got: {detected})")
        all_ok = False
        
except Exception as e:
    print(f"❌ Integration check failed: {e}")
    all_ok = False

# Check scraper import
try:
    from src.scrapers.apartments_html_scraper import ApartmentsHTMLScraper
    print("✅ ApartmentsHTMLScraper imported")
    
    # Try to instantiate (should not fail)
    scraper = ApartmentsHTMLScraper(headless=True)
    print("✅ ApartmentsHTMLScraper instantiated")
except Exception as e:
    print(f"❌ ApartmentsHTMLScraper failed: {e}")
    all_ok = False

print("\n" + "="*60)
if all_ok:
    print("✅ ALL CHECKS PASSED - Ready to test!")
    print("\n💡 Next steps:")
    print("   1. Add Apartments_URL to your Google Sheet")
    print("   2. Run: python3 run_scraper_api_only.py")
    print("   3. Check Raw_Scraped_Data sheet")
else:
    print("⚠️  Some checks failed - see above")
print("="*60 + "\n")

sys.exit(0 if all_ok else 1)
