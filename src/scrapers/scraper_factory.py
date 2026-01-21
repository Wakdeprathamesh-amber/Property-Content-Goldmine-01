"""
Scraper Factory
Chooses the appropriate scraper based on platform and availability
Supports multiple competitors with extensible architecture
"""

from typing import Dict, Any, Optional
from urllib.parse import urlparse
from src.utils.logger import setup_logger

# Import scrapers
# Lazy import for FirecrawlScraper (optional dependency)
try:
    from src.scrapers.firecrawl_scraper import FirecrawlScraper
except ImportError:
    FirecrawlScraper = None  # Not available if firecrawl not installed

from src.scrapers.amber_api_scraper import AmberAPIScraper
from src.scrapers.uhomes_puppeteer_scraper import UHomesPuppeteerScraper
from src.scrapers.universityliving_html_scraper import UniversityLivingHTMLScraper
from src.scrapers.apartments_html_scraper import ApartmentsHTMLScraper


# =============================================================================
# PLATFORM DETECTION CONFIGURATION
# =============================================================================
# Add new platforms here with their URL patterns

PLATFORM_PATTERNS = {
    'amber': ['amberstudent.com'],
    'uhomes': ['uhomes.com'],
    'universityliving': ['universityliving.com'],
    'uniacco': ['uniacco.com'],
    'casita': ['casita.com'],
    'studentcom': ['student.com'],
    'apartments': ['apartments.com'],
    'accommodationforstudents': ['accommodationforstudents.com'],
    'studentcrowd': ['studentcrowd.com'],
}


class ScraperFactory:
    """
    Factory to create and manage scrapers
    Automatically chooses best scraper based on platform
    """
    
    def __init__(self, prefer_api: bool = True, use_playwright: bool = False):
        """
        Initialize scraper factory
        
        Args:
            prefer_api: Prefer API scrapers over Firecrawl (default: True)
            use_playwright: Use Playwright for UHomes instead of Selenium (default: False)
        """
        self.logger = setup_logger(self.__class__.__name__)
        self.prefer_api = prefer_api
        self.use_playwright = use_playwright
        
        # Initialize scrapers (lazy loading)
        self._amber_api_scraper = None
        self._uhomes_puppeteer_scraper = None
        self._universityliving_html_scraper = None
        self._apartments_html_scraper = None
        self._firecrawl_scraper = None
    
    def detect_platform(self, url: str) -> str:
        """
        Detect platform from URL
        
        Args:
            url: Property URL
            
        Returns:
            Platform name (e.g., 'amber', 'uhomes', 'universityliving') or 'unknown'
        """
        url_lower = url.lower()
        
        for platform, patterns in PLATFORM_PATTERNS.items():
            for pattern in patterns:
                if pattern in url_lower:
                    return platform
        
        return 'unknown'
    
    def get_amber_scraper(self, use_api: Optional[bool] = None) -> Any:
        """
        Get Amber scraper (API or Firecrawl)
        
        Args:
            use_api: Force API usage (None = use prefer_api setting)
            
        Returns:
            Amber scraper instance
        """
        use_api = use_api if use_api is not None else self.prefer_api
        
        if use_api:
            try:
                if self._amber_api_scraper is None:
                    self._amber_api_scraper = AmberAPIScraper()
                return self._amber_api_scraper
            except Exception as e:
                self.logger.warning(f"Amber API scraper failed, falling back to Firecrawl: {e}")
                # Fallback to Firecrawl
                return self.get_firecrawl_scraper()
        else:
            return self.get_firecrawl_scraper()
    
    def get_uhomes_scraper(self, use_puppeteer: Optional[bool] = None) -> Any:
        """
        Get UHomes scraper (Puppeteer or Firecrawl)
        
        Args:
            use_puppeteer: Force Puppeteer usage (None = use prefer_api setting)
            
        Returns:
            UHomes scraper instance
        """
        use_puppeteer = use_puppeteer if use_puppeteer is not None else self.prefer_api
        
        if use_puppeteer:
            try:
                if self._uhomes_puppeteer_scraper is None:
                    self._uhomes_puppeteer_scraper = UHomesPuppeteerScraper(use_playwright=self.use_playwright)
                return self._uhomes_puppeteer_scraper
            except Exception as e:
                self.logger.warning(f"UHomes Puppeteer scraper failed, falling back to Firecrawl: {e}")
                # Fallback to Firecrawl
                return self.get_firecrawl_scraper()
        else:
            return self.get_firecrawl_scraper()
    
    def get_universityliving_scraper(self) -> UniversityLivingHTMLScraper:
        """
        Get University Living scraper (HTML-based, no browser needed)
        
        Returns:
            University Living scraper instance
        """
        try:
            if self._universityliving_html_scraper is None:
                self._universityliving_html_scraper = UniversityLivingHTMLScraper()
            return self._universityliving_html_scraper
        except Exception as e:
            self.logger.warning(f"University Living scraper failed, falling back to Firecrawl: {e}")
            return self.get_firecrawl_scraper()

    def get_apartments_scraper(self) -> ApartmentsHTMLScraper:
        """
        Get Apartments.com scraper (Selenium-based HTML scraper).
        """
        try:
            if self._apartments_html_scraper is None:
                # Check environment for headless mode
                # AWS/server environments should use headless=True
                # Local development can use headless=False for better debugging
                import os
                
                # Default to headless in production/server environments
                is_server_env = (
                    os.getenv('AWS_EXECUTION_ENV') or  # AWS Lambda/ECS
                    os.getenv('AWS_REGION') or         # General AWS environment
                    os.getenv('DEPLOYMENT_ENV') == 'production' or
                    os.getenv('HEADLESS_BROWSER', '').lower() in ['true', '1', 'yes']
                )
                
                # Allow explicit override via environment variable
                headless_override = os.getenv('APARTMENTS_HEADLESS')
                if headless_override is not None:
                    headless = headless_override.lower() in ['true', '1', 'yes']
                else:
                    headless = is_server_env
                
                self.logger.info(f"Initializing Apartments.com scraper with headless={headless}")
                if not headless:
                    self.logger.warning(
                        "Running Apartments.com scraper in non-headless mode. "
                        "This may cause issues in server environments. "
                        "Set APARTMENTS_HEADLESS=true to force headless mode."
                    )
                
                self._apartments_html_scraper = ApartmentsHTMLScraper(headless=headless)
            return self._apartments_html_scraper
        except Exception as e:
            self.logger.warning(
                f"Apartments.com scraper failed to initialise, falling back to Firecrawl: {e}"
            )
            return self.get_firecrawl_scraper()
    
    def get_firecrawl_scraper(self) -> FirecrawlScraper:
        """
        Get Firecrawl scraper (fallback option)
        
        Returns:
            Firecrawl scraper instance
            
        Raises:
            ImportError: If firecrawl package is not installed
            ValueError: If FIRECRAWL_API_KEY is not set
        """
        if FirecrawlScraper is None:
            raise ImportError("firecrawl package is not installed. Install it with: pip install firecrawl-py")
        if self._firecrawl_scraper is None:
            import os
            api_key = os.getenv('FIRECRAWL_API_KEY')
            if not api_key:
                raise ValueError("FIRECRAWL_API_KEY not found. Cannot use Firecrawl scraper.")
            self._firecrawl_scraper = FirecrawlScraper(api_key=api_key)
        return self._firecrawl_scraper
    
    def get_scraper_for_platform(self, platform: str, force_firecrawl: bool = False) -> Any:
        """
        Get the appropriate scraper for a platform
        
        Args:
            platform: Platform name (amber, uhomes, universityliving, etc.)
            force_firecrawl: Force use of Firecrawl instead of specialized scrapers
            
        Returns:
            Scraper instance
        """
        if force_firecrawl:
            return self.get_firecrawl_scraper()
        
        # Map platform to scraper getter
        scraper_map = {
            'amber': self.get_amber_scraper,
            'uhomes': self.get_uhomes_scraper,
            'universityliving': self.get_universityliving_scraper,
            'apartments': self.get_apartments_scraper,
            # Add more scrapers as they are implemented:
            # 'uniacco': self.get_uniacco_scraper,
            # 'casita': self.get_casita_scraper,
            # etc.
        }
        
        if platform in scraper_map:
            return scraper_map[platform]()
        else:
            # Unknown or unimplemented platform, use Firecrawl as fallback
            self.logger.warning(f"No specialized scraper for platform '{platform}', using Firecrawl")
            return self.get_firecrawl_scraper()
    
    def scrape_url(self, url: str, platform: Optional[str] = None, force_firecrawl: bool = False) -> Dict[str, Any]:
        """
        Scrape URL using appropriate scraper
        
        Args:
            url: Property URL
            platform: Platform name (auto-detected if None)
            force_firecrawl: Force use of Firecrawl instead of specialized scrapers
            
        Returns:
            Scraped data dict
        """
        # Detect platform if not provided
        if platform is None:
            platform = self.detect_platform(url)
        
        self.logger.info(f"Scraping {platform} URL: {url}")
        
        # Get appropriate scraper
        scraper = self.get_scraper_for_platform(platform, force_firecrawl)
        
        # Scrape
        result = scraper.scrape_url(url)
        
        # Add platform info
        result['platform'] = platform
        result['scraper_used'] = result.get('scraper', 'unknown')
        
        return result
    
    def get_supported_platforms(self) -> Dict[str, bool]:
        """
        Get list of platforms and whether they have specialized scrapers
        
        Returns:
            Dict mapping platform name to whether it has a specialized scraper
        """
        specialized = {'amber', 'uhomes', 'universityliving', 'apartments'}
        return {
            platform: platform in specialized
            for platform in PLATFORM_PATTERNS.keys()
        }


if __name__ == "__main__":
    # Test factory
    factory = ScraperFactory(prefer_api=True)
    
    print("\n" + "="*60)
    print("Supported Platforms")
    print("="*60)
    for platform, has_scraper in factory.get_supported_platforms().items():
        status = "✅ Specialized scraper" if has_scraper else "⚠️  Firecrawl fallback"
        print(f"  {platform}: {status}")
    
    # Test platform detection
    print("\n" + "="*60)
    print("Platform Detection Test")
    print("="*60)
    test_urls = [
        "https://amberstudent.com/places/ben-russell-court-leicester-1608300341147",
        "https://en.uhomes.com/uk/aberdeen/detail-apartments-530876",
        "https://www.universityliving.com/united-kingdom/manchester/property/house-of-social",
        "https://www.uniacco.com/uk/london/property/test",
        "https://www.casita.com/property/test",
        "https://unknown-site.com/property/test",
    ]
    
    for url in test_urls:
        platform = factory.detect_platform(url)
        print(f"  {url[:50]}... -> {platform}")
    
    # Optional: Test scraping (uncomment to run)
    # print("\n" + "="*60)
    # print("Scraping Test")
    # print("="*60)
    #
    # # Test Amber
    # amber_url = "https://amberstudent.com/places/ben-russell-court-leicester-1608300341147"
    # print(f"\nTesting Amber scraper: {amber_url}")
    # result = factory.scrape_url(amber_url)
    # print(f"Success: {result['success']}, Scraper: {result.get('scraper_used')}")
    #
    # # Test UHomes
    # uhomes_url = "https://en.uhomes.com/uk/aberdeen/detail-apartments-530876"
    # print(f"\nTesting UHomes scraper: {uhomes_url}")
    # result = factory.scrape_url(uhomes_url)
    # print(f"Success: {result['success']}, Scraper: {result.get('scraper_used')}")
    #
    # # Test University Living
    # ul_url = "https://www.universityliving.com/united-kingdom/manchester/property/house-of-social"
    # print(f"\nTesting University Living scraper: {ul_url}")
    # result = factory.scrape_url(ul_url)
    # print(f"Success: {result['success']}, Scraper: {result.get('scraper_used')}")


