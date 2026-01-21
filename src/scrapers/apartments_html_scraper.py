"""
Apartments.com HTML scraper (Selenium-based) integrated with the multi-competitor pipeline.

This wraps the OptimizedSeleniumScraper you provided and normalises its output into the
standard format expected by ScraperFactory / run_scraper_api_only:

{
    "success": bool,
    "markdown": str,
    "metadata": dict,
    "raw_json": dict,
    "scraper": "apartments_selenium",
}
"""

from __future__ import annotations

from typing import Any, Dict, Optional
import textwrap

from selenium.webdriver.chrome.options import Options
from src.utils.user_agent_rotator import get_random_user_agent
from selenium.common.exceptions import TimeoutException, NoSuchElementException  # noqa: F401
from selenium.webdriver.support.ui import WebDriverWait  # noqa: F401
from selenium.webdriver.support import expected_conditions as EC  # noqa: F401
from selenium.webdriver.common.by import By  # noqa: F401
from selenium import webdriver
import json
import time

# Dependency check for BeautifulSoup
try:
    from bs4 import BeautifulSoup
except ImportError:
    raise ImportError(
        "BeautifulSoup4 is required but not installed. "
        "Please install it with: pip install beautifulsoup4>=4.12.0"
    )

try:
    import undetected_chromedriver as uc
except ImportError:  # Optional – we'll fall back to normal Chrome if missing
    uc = None


class OptimizedSeleniumScraper:
    """
    Selenium scraper for a single Apartments.com property page.

    NOTE: This is adapted from the user's standalone script, with logging/printing kept
    minimal and no CLI entrypoint. It returns a rich `apartment_data` dict.
    """

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver: Optional[webdriver.Chrome] = None

    def setup_driver(self) -> bool:
        """Setup Chrome driver (prefer undetected_chromedriver if available)."""
        try:
            # Get rotating user agent
            user_agent = get_random_user_agent()
            
            if uc is not None:
                options = uc.ChromeOptions()
                if self.headless:
                    options.add_argument("--headless=new")
                options.add_argument("--window-size=1920,1080")
                options.add_argument("--disable-blink-features=AutomationControlled")
                options.add_argument(f"--user-agent={user_agent}")
                self.driver = uc.Chrome(options=options, version_main=None)
            else:
                chrome_options = Options()
                if self.headless:
                    chrome_options.add_argument("--headless=new")
                chrome_options.add_argument("--window-size=1920,1080")
                chrome_options.add_argument("--disable-blink-features=AutomationControlled")
                chrome_options.add_argument(f"--user-agent={user_agent}")
                self.driver = webdriver.Chrome(options=chrome_options)

            return True

        except Exception:
            # Let caller handle failure
            self.driver = None
            return False

    def wait_for_page_load(self, timeout: int = 30) -> bool:
        """Wait for key elements to appear."""
        if not self.driver:
            return False
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CLASS_NAME, "propertyName"))
            )
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CLASS_NAME, "rentInfoDetail"))
            )
            time.sleep(3)
            return True
        except TimeoutException:
            return False

    # --- Top-level scrape method -------------------------------------------------

    def scrape_apartment(self, url: str, wait_time: int = 12) -> Optional[Dict[str, Any]]:
        """Scrape a single Apartments.com URL and return a rich data dict."""
        if not self.driver and not self.setup_driver():
            return None

        try:
            self.driver.set_page_load_timeout(60)
            clean_url = url.split("#")[0]  # strip fragments that can hide content
            self.driver.get(clean_url)
            time.sleep(3)
            self.wait_for_page_load()
            time.sleep(wait_time)

            # Scroll a bit to trigger lazy-loaded content
            self.driver.execute_script(
                "window.scrollTo({top: document.body.scrollHeight/4, behavior: 'smooth'});"
            )
            time.sleep(2)
            self.driver.execute_script(
                "window.scrollTo({top: document.body.scrollHeight/2, behavior: 'smooth'});"
            )
            time.sleep(2)
            self.driver.execute_script(
                "window.scrollTo({top: document.body.scrollHeight, behavior: 'smooth'});"
            )
            time.sleep(3)
            self.driver.execute_script("window.scrollTo({top: 0, behavior: 'smooth'});")
            time.sleep(2)

            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, "html.parser")

            apartment_data: Dict[str, Any] = {
                "url": url,
                "property_name": self._extract_property_name(soup),
                "address": self._extract_address(soup),
                "pricing": self._extract_pricing(soup),
                "amenities": self._extract_amenities(soup),
                "amenities_count": self._count_amenities(soup),
                "description": self._extract_description(soup),
                "about_word_count": self._count_about_words(soup),
                "contact_info": self._extract_contact_info(soup),
                "photos": self._extract_photos(soup),
                "image_count": self._count_images(soup),
                "video_count": self._count_videos(soup),
                "virtual_tours": self._extract_virtual_tours(soup),
                "virtual_tour_count": self._count_virtual_tours(soup),
                "features": self._extract_features(soup),
                "offers": self._extract_offers(soup),
                "pet_policy": self._extract_pet_policy(soup),
                "fees": self._extract_fees(soup),
                "fees_and_policy": self._extract_fees_and_policy(soup),
                "floor_plans": self._extract_floor_plans(soup),
                "room_type_count": self._count_room_types(soup),
                "tenancy_count": self._count_tenancy(soup),
                "available_units": self._extract_available_units(soup),
                "frequently_asked_questions": self._extract_faqs(soup),
                "faq_count": self._count_faqs(soup),
                "total_renter_reviews": self._extract_renter_reviews(soup),
            }

            return apartment_data
        except Exception:
            return None

    # --- Individual extraction helpers (trimmed, same logic as user script) -----

    def _extract_property_name(self, soup: BeautifulSoup) -> Optional[str]:
        name = soup.find("h1", class_="propertyName", id="propertyName")
        return name.get_text(strip=True) if name else None

    def _extract_address(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        try:
            address: Dict[str, Any] = {}
            container = soup.find("div", class_="propertyAddressContainer")
            if not container:
                return None
            street = container.find("span", {"itemprop": "streetAddress"})
            locality = container.find("span", {"itemprop": "addressLocality"})
            region = container.find("span", {"itemprop": "addressRegion"})
            postal = container.find("span", {"itemprop": "postalCode"})
            if street:
                address["street"] = street.get_text(strip=True)
            if locality:
                address["city"] = locality.get_text(strip=True)
            if region:
                address["state"] = region.get_text(strip=True)
            if postal:
                address["zip"] = postal.get_text(strip=True)
            parts = []
            if "street" in address:
                parts.append(address["street"])
            if "city" in address:
                parts.append(address["city"])
            if "state" in address and "zip" in address:
                parts.append(f"{address['state']} {address['zip']}")
            if parts:
                address["full_address"] = ", ".join(parts)
            return address or None
        except Exception:
            return None

    def _extract_pricing(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        try:
            pricing: Dict[str, Any] = {}
            price_elems = soup.find_all("p", class_="rentInfoDetail")
            if price_elems and len(price_elems) >= 4:
                rent_text = price_elems[0].get_text(strip=True)
                pricing["rent"] = rent_text.split("View Fees")[0].strip()
                pricing["bedrooms"] = price_elems[1].get_text(strip=True)
                pricing["bathrooms"] = price_elems[2].get_text(strip=True)
                pricing["square_footage"] = price_elems[3].get_text(strip=True)
            return pricing or None
        except Exception:
            return None

    def _extract_amenities(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        try:
            amenities = {"community": [], "apartment": [], "highlights": []}
            section = soup.find("section", class_="amenitiesSection")
            if not section:
                return None
            amenity_labels = section.find_all("p", class_="amenityLabel")
            amenities["highlights"] = [a.get_text(strip=True) for a in amenity_labels]
            section_titles = section.find_all("h2", class_="sectionTitle")
            for title in section_titles:
                title_text = title.get_text(strip=True).lower()
                amenity_list = title.find_next("ul", class_="combinedAmenitiesList")
                if not amenity_list:
                    continue
                items = [
                    li.get_text(strip=True)
                    for li in amenity_list.find_all("li", class_="specInfo")
                ]
                if "community" in title_text:
                    amenities["community"] = items
                elif "apartment" in title_text or "unit" in title_text:
                    amenities["apartment"] = items
            return (
                amenities
                if (amenities["community"] or amenities["apartment"] or amenities["highlights"])
                else None
            )
        except Exception:
            return None

    def _extract_description(self, soup: BeautifulSoup) -> Optional[str]:
        try:
            desc_section = soup.find("section", {"id": "descriptionSection"})
            if not desc_section:
                return None
            paragraphs = desc_section.find_all("p")
            description = " ".join(
                [p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)]
            )
            return description or None
        except Exception:
            return None

    def _extract_contact_info(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        contact: Dict[str, Any] = {}
        phone_elem = soup.find("a", class_="phoneNumber")
        if phone_elem:
            contact["phone"] = phone_elem.get_text(strip=True)
        hours_elem = soup.find("div", class_="officeHours")
        if hours_elem:
            contact["office_hours"] = hours_elem.get_text(strip=True)
        return contact or None

    def _extract_photos(self, soup: BeautifulSoup) -> Optional[list]:
        try:
            photos = []
            carousel_imgs = soup.find_all("img", class_="carouselPhoto")
            for img in carousel_imgs:
                src = img.get("src") or img.get("data-src")
                if src and src.startswith("http"):
                    photos.append(src)
            if not photos:
                all_imgs = soup.find_all("img")
                for img in all_imgs:
                    src = img.get("src") or img.get("data-src")
                    if src and "apartments.com" in src:
                        photos.append(src)
            return photos or None
        except Exception:
            return None

    # --- Counts & other helpers (kept concise but compatible with your script) ---

    def _count_images(self, soup: BeautifulSoup) -> int:
        try:
            count = 0
            photo_btn = soup.find("button", class_="js-carouselPhotoBtn")
            if photo_btn:
                import re

                m = re.search(r"(\d+)", photo_btn.get_text(strip=True))
                if m:
                    return int(m.group(1))
            carousel_imgs = soup.find_all("img", class_="carouselPhoto")
            if carousel_imgs:
                count = len(carousel_imgs)
            return count
        except Exception:
            return 0

    def _count_videos(self, soup: BeautifulSoup) -> int:
        try:
            count = 0
            video_btn = soup.find("button", class_="js-carouselVideoBtn")
            if video_btn:
                import re

                m = re.search(r"(\d+)", video_btn.get_text(strip=True))
                if m:
                    return int(m.group(1))
            videos = soup.find_all("video")
            if videos:
                count = len(videos)
            return count
        except Exception:
            return 0

    def _extract_virtual_tours(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        try:
            tours: Dict[str, Any] = {"count": 0, "type": None, "links": []}
            tour_btn = soup.find("button", class_="js-carouselTourBtn")
            if tour_btn:
                import re

                m = re.search(r"(\d+)", tour_btn.get_text(strip=True))
                if m:
                    tours["count"] = int(m.group(1))
            matterport_section = soup.find("section", {"id": "matterport3dSection"})
            if matterport_section:
                tours["type"] = "Matterport 3D"
                iframes = matterport_section.find_all("iframe")
                for iframe in iframes:
                    src = iframe.get("src")
                    if src:
                        tours["links"].append(src)
            return tours if (tours["count"] > 0 or tours["links"]) else None
        except Exception:
            return None

    def _count_virtual_tours(self, soup: BeautifulSoup) -> int:
        try:
            tour_btn = soup.find("button", class_="js-carouselTourBtn")
            if tour_btn:
                import re

                m = re.search(r"(\d+)", tour_btn.get_text(strip=True))
                if m:
                    return int(m.group(1))
            return 0
        except Exception:
            return 0

    def _extract_features(self, soup: BeautifulSoup) -> Optional[list]:
        section = soup.find("div", class_="specials")
        if not section:
            return None
        items = section.find_all("li")
        features = [i.get_text(strip=True) for i in items]
        return features or None

    def _extract_pet_policy(self, soup: BeautifulSoup) -> Optional[str]:
        section = soup.find("div", class_="petPolicyDetails") or soup.find(
            "section", {"id": "petPolicySection"}
        )
        return section.get_text(strip=True) if section else None

    def _extract_fees(self, soup: BeautifulSoup) -> Optional[list]:
        fees_wrapper = soup.find("div", class_="feesWrapper")
        if not fees_wrapper:
            return None
        fee_items = fees_wrapper.find_all("div", class_="fee")
        fees = [f.get_text(strip=True) for f in fee_items]
        return fees or None

    def _extract_floor_plans(self, soup: BeautifulSoup) -> Optional[list]:
        availability_section = soup.find("section", {"id": "availabilitySection"})
        if not availability_section:
            return None
        plans = []
        containers = availability_section.find_all("div", class_="priceGridModelWrapper")
        for c in containers:
            plan: Dict[str, Any] = {}
            model_name = c.find("span", class_="modelName")
            if model_name:
                plan["name"] = model_name.get_text(strip=True)
            rent_label = c.find("span", class_="rentLabel")
            if rent_label:
                plan["price_range"] = rent_label.get_text(strip=True)
            if plan:
                plans.append(plan)
        return plans or None

    def _extract_available_units(self, soup: BeautifulSoup) -> Optional[list]:
        availability_section = soup.find("section", {"id": "availabilitySection"})
        if not availability_section:
            return None
        units = []
        unit_containers = availability_section.find_all("li", class_="unitContainer")
        for container in unit_containers:
            unit: Dict[str, Any] = {}
            unit_col = container.find("div", class_="unitColumn")
            if unit_col:
                span = unit_col.find("span", title=True)
                if span:
                    unit["unit_number"] = span.get("title") or span.get_text(strip=True)
            if unit:
                units.append(unit)
        return units or None

    def _extract_offers(self, soup: BeautifulSoup) -> Optional[list]:
        specials_section = soup.find("section", {"id": "specialsSection"})
        if not specials_section:
            return None
        offer_items = specials_section.find_all("div", class_="special")
        offers = [o.get_text(strip=True) for o in offer_items if o.get_text(strip=True)]
        return offers or None

    def _extract_fees_and_policy(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        # Kept minimal; your full script had much more detail
        fees = self._extract_fees(soup)
        pet_policy = self._extract_pet_policy(soup)
        if not fees and not pet_policy:
            return None
        return {"fees": fees or [], "pet_policy": pet_policy}

    def _extract_faqs(self, soup: BeautifulSoup) -> Optional[list]:
        faqs = []
        question_spans = soup.find_all("span", class_="question")
        for q in question_spans:
            question = q.get_text(strip=True)
            parent = q.find_parent("div")
            ans = None
            if parent:
                ans_div = parent.find("div", class_="answer")
                if ans_div:
                    ans = ans_div.get_text(strip=True)
            if question and ans:
                faqs.append({"question": question, "answer": ans})
        return faqs or None

    def _extract_renter_reviews(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        try:
            reviews_data: Dict[str, Any] = {
                "total_reviews": 0,
                "average_rating": None,
            }
            import re

            text_search = soup.find_all(
                string=re.compile(r"\d+\s*Renter\s*Review", re.IGNORECASE)
            )
            for text in text_search:
                m = re.search(r"(\d+)\s*Renter\s*Review", text, re.IGNORECASE)
                if m:
                    reviews_data["total_reviews"] = int(m.group(1))
                    break
            if reviews_data["total_reviews"] == 0:
                review_label = soup.find("p", class_="renterReviewsLabel")
                if review_label:
                    m = re.search(r"(\d+)", review_label.get_text(strip=True))
                    if m:
                        reviews_data["total_reviews"] = int(m.group(1))
            return reviews_data if reviews_data["total_reviews"] > 0 else None
        except Exception:
            return None

    # --- Count helpers that reuse extractors ------------------------------------

    def _count_about_words(self, soup: BeautifulSoup) -> int:
        desc = self._extract_description(soup)
        return len(desc.split()) if desc else 0

    def _count_room_types(self, soup: BeautifulSoup) -> int:
        plans = self._extract_floor_plans(soup)
        return len(plans) if plans else 0

    def _count_tenancy(self, soup: BeautifulSoup) -> int:
        units = self._extract_available_units(soup)
        return len(units) if units else 0

    def _count_amenities(self, soup: BeautifulSoup) -> int:
        data = self._extract_amenities(soup)
        if not data:
            return 0
        total = 0
        for key in ("community", "apartment", "highlights"):
            if data.get(key):
                total += len(data[key])
        return total

    def _count_faqs(self, soup: BeautifulSoup) -> int:
        faqs = self._extract_faqs(soup)
        return len(faqs) if faqs else 0

    def close(self) -> None:
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None


class ApartmentsHTMLScraper:
    """
    Wrapper that exposes a simple `scrape_url(url)` API returning the standard dict
    shape used across this project.
    """

    def __init__(self, headless: bool = True):
        self._selenium_scraper = OptimizedSeleniumScraper(headless=headless)

    def scrape_url(self, url: str) -> Dict[str, Any]:
        try:
            # First attempt
            data = self._selenium_scraper.scrape_apartment(url, wait_time=12)

            def is_empty(payload: Dict[str, Any]) -> bool:
                core_fields = [
                    payload.get("property_name"),
                    payload.get("description"),
                    payload.get("amenities"),
                    payload.get("photos"),
                ]
                return all(field in (None, [], {}) for field in core_fields) and payload.get("image_count", 0) == 0

            # Retry once with a fresh driver and longer wait if first attempt failed or looked blocked/empty
            if not data or is_empty(data):
                self._selenium_scraper.close()
                data = self._selenium_scraper.scrape_apartment(url, wait_time=18)

            # If Selenium failed entirely, return a clear error so the caller can mark this scrape as failed.
            if not data:
                return {
                    "success": False,
                    "error": "No data returned from Apartments Selenium scraper",
                    "scraper": "apartments_selenium",
                }

            # Detect "empty" pages where we clearly didn't get real content
            if is_empty(data):
                return {
                    "success": False,
                    "error": (
                        "Apartments Selenium scraper appears to have been blocked "
                        "or received an empty page (no name, description, amenities, or photos)."
                    ),
                    "scraper": "apartments_selenium",
                }

            # Build markdown summary for Raw_Scraped_Data
            lines = []
            title = data.get("property_name") or "Unknown Property"
            lines.append(f"# {title}")
            address = data.get("address") or {}
            if address.get("full_address"):
                lines.append("")
                lines.append(address["full_address"])
            desc = data.get("description")
            if desc:
                lines.append("")
                lines.append("## Description")
                lines.append(textwrap.fill(desc, width=100))

            markdown = "\n".join(lines)

            # Compact metadata for quick access
            reviews = data.get("total_renter_reviews") or {}
            metadata: Dict[str, Any] = {
                "title": title,
                "description": (desc or "")[:500],
                "location": address.get("city"),
                "location_details": address,
                "images": data.get("photos") or [],
                "videos": [],  # not extracted as URLs yet
                "hero_features": {
                    "image_count": data.get("image_count", 0),
                    "video_count": data.get("video_count", 0),
                    "virtual_tour_count": data.get("virtual_tour_count", 0),
                },
                "amenities": data.get("amenities") or {},
                "offers": data.get("offers") or [],
                "floor_plans": data.get("floor_plans") or [],
                "available_units": data.get("available_units") or [],
                "reviews": {
                    "review_count": reviews.get("total_reviews", 0),
                    "avg_score": reviews.get("average_rating"),
                },
            }

            raw_json = data

            return {
                "success": True,
                "markdown": markdown,
                "metadata": metadata,
                "raw_json": raw_json,
                "scraper": "apartments_selenium",
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error scraping Apartments.com: {e}",
                "scraper": "apartments_selenium",
            }
        finally:
            # For now we close the browser per call; you can optimise later to reuse it.
            self._selenium_scraper.close()

