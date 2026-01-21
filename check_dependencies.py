"""
Check if all required dependencies for Apartments.com scraper are installed
"""

import sys

def check_dependency(module_name, package_name=None):
    """Check if a Python module is installed"""
    if package_name is None:
        package_name = module_name
    
    try:
        __import__(module_name)
        print(f"✅ {package_name}")
        return True
    except ImportError:
        print(f"❌ {package_name} - MISSING")
        print(f"   Install with: pip install {package_name}")
        return False

def main():
    print("\n" + "="*60)
    print("DEPENDENCY CHECK FOR APARTMENTS.COM SCRAPER")
    print("="*60)
    
    all_ok = True
    
    print("\n📦 Core Dependencies:")
    all_ok &= check_dependency("selenium", "selenium")
    all_ok &= check_dependency("bs4", "beautifulsoup4")
    all_ok &= check_dependency("json")  # Built-in
    
    print("\n📦 Optional (but recommended):")
    uc_ok = check_dependency("undetected_chromedriver", "undetected-chromedriver")
    if not uc_ok:
        print("   (Will fall back to regular Chrome driver)")
    
    print("\n📦 System Requirements:")
    print("   - Chrome browser installed")
    print("   - ChromeDriver installed (or undetected-chromedriver will handle it)")
    
    print("\n" + "="*60)
    if all_ok:
        print("✅ All core dependencies are installed!")
        print("\n💡 To install missing dependencies:")
        print("   pip install -r requirements.txt")
    else:
        print("⚠️  Some dependencies are missing")
        print("\n💡 Install all dependencies:")
        print("   pip install -r requirements.txt")
    print("="*60 + "\n")
    
    return all_ok

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
