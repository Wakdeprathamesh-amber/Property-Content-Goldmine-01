"""
Amber Puppeteer Scraper
Uses Selenium/Playwright to extract INITIAL_STATE data from Amber pages.

Specifically targets:
- window.__INITIAL_STATE__.propertyPageData.data

Then wraps that into a structure compatible with AmberAPIScraper helpers:
- api_data = { "data": <propertyPageData.data> }

This lets us reuse:
- json_to_markdown
- extract_hero_features
- extract_property_metadata
- extract_offers_details
etc., with minimal changes to the rest of the pipeline.
"""

import json
import time
from typing import Dict, Any, Optional

from src.utils.logger import setup_logger
from src.scrapers.amber_api_scraper import AmberAPIScraper

# Try to import Selenium first, fallback to Playwright (similar to UHomes scraper)
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.common.exceptions import TimeoutException, WebDriverException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


class AmberPuppeteerScraper(AmberAPIScraper):
    """
    Scrapes Amber properties using browser automation and INITIAL_STATE.

    Extracts:
    - window.__INITIAL_STATE__.propertyPageData.data

    Then wraps it as:
    - { "data": <that_object> }

    So existing AmberAPIScraper helpers can be reused.
    """

    def __init__(self, use_playwright: bool = False):
        """
        Initialize Amber puppeteer scraper.

        Args:
            use_playwright: Use Playwright instead of Selenium (default: False, uses Selenium).
        """
        super().__init__()  # sets up logger, api_base_url
        self.use_playwright = use_playwright

        if use_playwright:
            if not PLAYWRIGHT_AVAILABLE:
                raise ImportError(
                    "Playwright not installed. Install with: pip install playwright && playwright install"
                )
            self.logger.info("Amber Puppeteer scraper initialized (Playwright)")
        else:
            if not SELENIUM_AVAILABLE:
                raise ImportError("Selenium not installed. Install with: pip install selenium")
            self.logger.info("Amber Puppeteer scraper initialized (Selenium)")

    # ---------- Selenium path ----------

    def _extract_initial_state_selenium(self, url: str, max_retries: int = 2) -> Optional[Dict[str, Any]]:
        """
        Extract window.__INITIAL_STATE__.propertyPageData.data using Selenium with retry logic.
        """
        for attempt in range(max_retries + 1):
            driver = None
            try:
                chrome_options = Options()
                chrome_options.add_argument("--headless=new")
                chrome_options.add_argument("--no-sandbox")
                chrome_options.add_argument("--disable-dev-shm-usage")
                chrome_options.add_argument("--disable-gpu")
                chrome_options.add_argument("--disable-blink-features=AutomationControlled")
                chrome_options.add_argument("--window-size=1920,1080")
                chrome_options.add_argument(
                    "--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                )

                # Try to use system Chrome if available (macOS)
                import platform

                if platform.system() == "Darwin":
                    chrome_options.binary_location = (
                        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
                    )

                service = Service()
                driver = webdriver.Chrome(service=service, options=chrome_options)
                driver.set_page_load_timeout(90)
                driver.implicitly_wait(10)

                self.logger.info(f"Loading Amber page (puppeteer): {url}")
                driver.get(url)

                # Give page time to start loading JS bundles
                time.sleep(3)

                wait = WebDriverWait(driver, 60)

                # Wait for __INITIAL_STATE__ and propertyPageData.data to exist
                try:
                    def _has_initial_state(d):
                        try:
                            return d.execute_script(
                                "return !!(window.__INITIAL_STATE__ && "
                                "window.__INITIAL_STATE__.propertyPageData && "
                                "window.__INITIAL_STATE__.propertyPageData.data);"
                            )
                        except Exception:
                            return False

                    wait.until(_has_initial_state)
                except TimeoutException:
                    # As a fallback, wait for document ready and then check again
                    try:
                        wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
                        time.sleep(5)
                        has_state = driver.execute_script(
                            "return !!(window.__INITIAL_STATE__ && "
                            "window.__INITIAL_STATE__.propertyPageData && "
                            "window.__INITIAL_STATE__.propertyPageData.data);"
                        )
                        if not has_state:
                            raise Exception("__INITIAL_STATE__.propertyPageData.data not found after wait")
                    except Exception as e:
                        raise Exception(f"INITIAL_STATE wait failed: {e}")

                # Scroll a bit to trigger any lazy content (defensive)
                try:
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(2)
                    driver.execute_script("window.scrollTo(0, 0);")
                    time.sleep(1)
                except Exception:
                    pass

                # Extract INITIAL_STATE.propertyPageData.data as JSON
                initial_state_json = driver.execute_script(
                    """
                    try {
                        if (!window.__INITIAL_STATE__ ||
                            !window.__INITIAL_STATE__.propertyPageData ||
                            !window.__INITIAL_STATE__.propertyPageData.data) {
                            return null;
                        }
                        return JSON.stringify(window.__INITIAL_STATE__.propertyPageData.data);
                    } catch (e) {
                        return null;
                    }
                    """
                )

                if not initial_state_json:
                    raise Exception("__INITIAL_STATE__.propertyPageData.data could not be serialized")

                data = json.loads(initial_state_json)
                return data

            except (TimeoutException, WebDriverException, Exception) as e:
                self.logger.warning(f"Attempt {attempt+1} to fetch INITIAL_STATE failed: {e}")
                if attempt >= max_retries:
                    raise
                time.sleep(5)
            finally:
                if driver is not None:
                    try:
                        driver.quit()
                    except Exception:
                        pass

        return None

    # ---------- Playwright path (optional) ----------

    def _extract_initial_state_playwright(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Extract window.__INITIAL_STATE__.propertyPageData.data using Playwright.
        Only used if use_playwright=True and Playwright is installed.
        """
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError("Playwright not installed.")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                )
            )
            try:
                self.logger.info(f"Loading Amber page (Playwright): {url}")
                page.goto(url, wait_until="networkidle", timeout=90000)
                page.wait_for_timeout(3000)

                # Scroll to trigger lazy content
                try:
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
                    page.wait_for_timeout(2000)
                    page.evaluate("window.scrollTo(0, 0);")
                    page.wait_for_timeout(1000)
                except Exception:
                    pass

                initial_state_json = page.evaluate(
                    """
                    () => {
                        try {
                            if (!window.__INITIAL_STATE__ ||
                                !window.__INITIAL_STATE__.propertyPageData ||
                                !window.__INITIAL_STATE__.propertyPageData.data) {
                                return null;
                            }
                            return JSON.stringify(window.__INITIAL_STATE__.propertyPageData.data);
                        } catch (e) {
                            return null;
                        }
                    }
                    """
                )

                if not initial_state_json:
                    raise Exception("__INITIAL_STATE__.propertyPageData.data not found")

                data = json.loads(initial_state_json)
                return data
            finally:
                browser.close()

    # ---------- Public API ----------

    def _fetch_initial_state_data(self, url: str) -> Dict[str, Any]:
        """
        Fetch INITIAL_STATE.propertyPageData.data using the configured backend (Selenium/Playwright).
        """
        if self.use_playwright:
            return self._extract_initial_state_playwright(url) or {}
        return self._extract_initial_state_selenium(url) or {}

    def _wrap_initial_state_as_api_data(self, state_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Wrap INITIAL_STATE propertyPageData.data into a structure compatible with AmberAPIScraper.

        - Base API helpers expect: { \"data\": { ...fields... } }
        - We also synthesize a lightweight \"reviews\" dict from reviewData / reviews_count so
          the rule-based extractor can pick up review_count and avg_score.
        """
        data_root = state_data or {}

        # Synthesize reviews dict for compatibility with RuleBasedExtractor._extract_amber_api
        review_data = data_root.get("reviewData", {}) or {}
        review_meta = review_data.get("meta", {}) if isinstance(review_data, dict) else {}
        review_count = review_meta.get("count")
        if review_count is None:
            # Fallbacks: dedicated fields on data_root
            review_count = (
                data_root.get("reviews_count")
                or data_root.get("reviewsCount")
                or 0
            )

        reviews_rating = data_root.get("reviews_rating") or data_root.get("reviewsRating")
        try:
            avg_score = float(reviews_rating) if reviews_rating is not None else None
        except (TypeError, ValueError):
            avg_score = None

        # Build a simple reviews summary – detailed review list is in reviewData / inventoryReviewData
        reviews_summary = {
            "review_count": review_count or 0,
            "avg_score": avg_score,
            "score_desc": None,
        }

        # Attach as top-level "reviews" in data_root so RuleBasedExtractor can see it
        data_root.setdefault("reviews", reviews_summary)

        return {"data": data_root}

    def scrape_url(self, url: str) -> Dict[str, Any]:
        """
        Scrape Amber property using INITIAL_STATE via browser automation.

        Returns:
            Dict with scraped data (compatible with Firecrawl format and AmberAPIScraper output).
        """
        try:
            # Fetch INITIAL_STATE.propertyPageData.data
            state_data = self._fetch_initial_state_data(url)
            if not state_data:
                raise Exception("Could not extract INITIAL_STATE.propertyPageData.data for Amber")

            # Wrap into API-like structure
            api_data = self._wrap_initial_state_as_api_data(state_data)

            # Reuse helper methods from AmberAPIScraper
            markdown = self.json_to_markdown(api_data)

            # Extract metadata
            property_name = api_data.get("data", {}).get("name", "Unknown Property")
            images = api_data.get("data", {}).get("images", [])
            image_urls = []
            for img in images:
                u = img.get("url") or img.get("path") or img.get("base_path", "")
                if u:
                    image_urls.append(u)

            # Extract links from description HTML
            links = []
            descriptions = api_data.get("data", {}).get("description", [])
            for desc in descriptions:
                desc_value = desc.get("value", "")
                if desc_value:
                    extracted_links = self.extract_links_from_html(desc_value)
                    links.extend(extracted_links)

            # Videos & virtual tours
            videos = self.extract_videos(api_data)
            video_urls = [v.get("url", "") for v in videos if v.get("url")]

            virtual_tours = self.extract_virtual_tours(api_data)
            virtual_tour_urls = [vt.get("url", "") for vt in virtual_tours if vt.get("url")]

            # Hero features, payment, offers, nearby, metadata
            hero_features = self.extract_hero_features(api_data)
            payment_details = self.extract_payment_details(api_data)
            offers = self.extract_offers_details(api_data)
            nearby_properties = self.extract_nearby_properties(api_data)
            property_metadata = self.extract_property_metadata(api_data)

            # Reviews summary (from synthesized reviews field)
            reviews = api_data.get("data", {}).get("reviews", {}) or {}
            if reviews.get("review_count", 0) > 0:
                self.logger.info(
                    f"✅ INITIAL_STATE reviews: {reviews.get('review_count')} "
                    f"(avg_score={reviews.get('avg_score')})"
                )

            unique_links = list(set(links))

            self.logger.info(
                "✅ Scraped via INITIAL_STATE: %s chars markdown, %s images, %s videos, "
                "%s virtual tours, %s links, %s reviews",
                len(markdown),
                len(image_urls),
                len(video_urls),
                len(virtual_tour_urls),
                len(unique_links),
                reviews.get("review_count", 0),
            )

            return {
                "success": True,
                "url": url,
                "markdown": markdown,
                "html": "",  # Not used
                "metadata": {
                    "title": property_name,
                    "description": api_data.get("data", {})
                    .get("description", [{}])[0]
                    .get("value", "")
                    if api_data.get("data", {}).get("description")
                    else "",
                    "images": image_urls,
                    "links": unique_links,
                    "videos": video_urls,
                    "virtual_tours": virtual_tour_urls,
                    "hero_features": hero_features,
                    "payment_details": payment_details,
                    "offers": offers,
                    "nearby_properties": nearby_properties,
                    "property_metadata": property_metadata,
                    "highlights": property_metadata.get("highlights", []),
                    "tags": property_metadata.get("tags", []),
                    "location_details": property_metadata.get("location", {}),
                    "reviews": reviews,
                    "source_url": url,
                },
                "reviews": reviews,
                "scraper": "amber_puppeteer",
                "raw_json": api_data,
            }

        except Exception as e:
            self.logger.error(f"❌ Amber INITIAL_STATE scraping failed: {e}")
            return {
                "success": False,
                "url": url,
                "error": str(e),
                "error_type": type(e).__name__,
                "scraper": "amber_puppeteer",
            }


if __name__ == "__main__":
    # Simple manual test
    test_url = "https://amberstudent.com/places/chapter-highbury-london-1707319989447"
    scraper = AmberPuppeteerScraper(use_playwright=False)
    result = scraper.scrape_url(test_url)
    if result.get("success"):
        print(f"✅ Success! Property: {result['metadata']['title']}")
        print(f"Markdown length: {len(result['markdown'])} chars")
        print(f"Images: {len(result['metadata']['images'])}")
        print(f"Reviews (count): {result.get('reviews', {}).get('review_count')}")
    else:
        print(f"❌ Failed: {result.get('error')}")


