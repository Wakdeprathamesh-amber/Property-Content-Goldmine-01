"""
University Living Puppeteer Scraper
Uses Selenium to extract ALL room data by calling University Living API
Extends the basic HTML scraper with API calls for paginated rooms
"""

import json
import re
import time
import requests
from typing import Dict, Any, Optional, List
from html import unescape
from src.utils.logger import setup_logger

# Try to import Selenium
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False


class UniversityLivingPuppeteerScraper:
    """
    Scrapes University Living properties using browser automation
    Handles paginated room data by clicking "View More" button
    """
    
    def __init__(self):
        """Initialize University Living Puppeteer scraper"""
        self.logger = setup_logger(self.__class__.__name__)
        
        if not SELENIUM_AVAILABLE:
            raise ImportError("Selenium not installed. Install with: pip install selenium")
        
        self.logger.info("University Living Puppeteer scraper initialized (Selenium)")
    
    def _setup_driver(self) -> webdriver.Chrome:
        """Setup Chrome WebDriver with appropriate options"""
        chrome_options = Options()
        chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # Try to use system Chrome if available (macOS)
        import platform
        if platform.system() == 'Darwin':
            chrome_options.binary_location = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
        
        service = Service()
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.set_page_load_timeout(90)
        driver.implicitly_wait(10)
        
        return driver
    
    def _extract_next_data_from_html(self, html: str) -> Dict[str, Any]:
        """Extract __NEXT_DATA__ from HTML source"""
        pattern = r'<script[^>]*id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>'
        match = re.search(pattern, html, re.DOTALL)
        
        if not match:
            pattern = r'<script[^>]*type=["\']application/json["\'][^>]*id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>'
            match = re.search(pattern, html, re.DOTALL)
        
        if not match:
            raise ValueError("__NEXT_DATA__ not found in HTML source")
        
        json_str = match.group(1).strip()
        return json.loads(json_str)
    
    def _get_property_details(self, next_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract property details from __NEXT_DATA__ structure"""
        props = next_data.get('props', {})
        page_props = props.get('pageProps', {})
        property_details = page_props.get('propertyDetails', {}) or page_props.get('property', {}) or page_props
        return property_details
    
    def _clean_html(self, html_text: str) -> str:
        """Remove HTML tags and unescape entities"""
        if not html_text:
            return ''
        clean = re.sub(r'<[^>]+>', ' ', str(html_text))
        clean = unescape(clean)
        clean = re.sub(r'\s+', ' ', clean).strip()
        return clean
    
    def _fetch_all_rooms_from_api(self, property_slug: str) -> List[Dict[str, Any]]:
        """
        Fetch ALL rooms from University Living API using /all-rooms endpoint
        
        Args:
            property_slug: University Living property slug (from URL)
            
        Returns:
            List of room dictionaries with all tenancies
        """
        all_rooms = []
        
        # University Living API endpoint - uses slug, not ID!
        api_url = f"https://api-prod.universityliving.com/v1/properties/{property_slug}/all-rooms"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.universityliving.com/',
            'Origin': 'https://www.universityliving.com',
        }
        
        try:
            self.logger.info(f"Fetching all rooms from API: {api_url}")
            
            response = requests.get(api_url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                # Handle different response structures
                if isinstance(data, list):
                    all_rooms = data
                elif isinstance(data, dict):
                    if 'rooms' in data:
                        all_rooms = data['rooms']
                    elif 'data' in data:
                        all_rooms = data['data']
                    else:
                        all_rooms = [data]
                
                self.logger.info(f"✅ Fetched {len(all_rooms)} rooms from API")
                
            elif response.status_code == 404:
                self.logger.warning("Room API endpoint returned 404")
                
            else:
                self.logger.warning(f"Room API returned status {response.status_code}")
                
        except requests.RequestException as e:
            self.logger.warning(f"Failed to fetch rooms from API: {e}")
        except Exception as e:
            self.logger.warning(f"Error processing room API response: {e}")
        
        return all_rooms
    
    def _fetch_rooms_paginated(self, property_id: str, room_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Fetch rooms in batches using room IDs
        
        Args:
            property_id: University Living property ID
            room_ids: List of room IDs to fetch
            
        Returns:
            List of room dictionaries
        """
        all_rooms = []
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json',
            'Referer': 'https://www.universityliving.com/',
        }
        
        # Batch room IDs to avoid URL length limits
        batch_size = 20
        for i in range(0, len(room_ids), batch_size):
            batch = room_ids[i:i + batch_size]
            room_ids_param = ','.join(batch)
            
            api_url = f"https://api-prod.universityliving.com/v1/properties/{property_id}/rooms?roomIds={room_ids_param}"
            
            try:
                response = requests.get(api_url, headers=headers, timeout=30)
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list):
                        all_rooms.extend(data)
                    elif isinstance(data, dict) and 'rooms' in data:
                        all_rooms.extend(data['rooms'])
                    
                time.sleep(0.5)  # Rate limiting
                
            except Exception as e:
                self.logger.warning(f"Failed to fetch room batch: {e}")
        
        return all_rooms
    
    def _click_view_more_rooms(self, driver: webdriver.Chrome, max_clicks: int = 50) -> int:
        """
        Click "View More" button until all rooms are loaded
        
        Args:
            driver: Selenium WebDriver
            max_clicks: Maximum number of clicks to prevent infinite loops
            
        Returns:
            Number of times the button was clicked
        """
        clicks = 0
        
        # Possible selectors for "View More" button on University Living
        view_more_selectors = [
            # University Living specific - "View More Room Types" button
            "//button[contains(@class, 'te-morerooms')]",
            "//button[contains(text(), 'View More Room Types')]",
            "//button[contains(text(), 'View More Room')]",
            # Text-based
            "//button[contains(text(), 'View More')]",
            "//button[contains(text(), 'view more')]",
            "//button[contains(text(), 'Show More')]",
            "//button[contains(text(), 'show more')]",
            "//button[contains(text(), 'Load More')]",
            "//button[contains(text(), 'load more')]",
            "//a[contains(text(), 'View More')]",
            "//a[contains(text(), 'Show More')]",
            # Class-based (common patterns)
            "//button[contains(@class, 'view-more')]",
            "//button[contains(@class, 'load-more')]",
            "//button[contains(@class, 'show-more')]",
            # Room section specific
            "//div[contains(@class, 'room')]//button[contains(text(), 'View')]",
            "//section[contains(@class, 'room')]//button",
            # Data attribute based
            "//button[@data-testid='view-more-rooms']",
            "//button[@data-cy='view-more']",
        ]
        
        while clicks < max_clicks:
            button_found = False
            
            for selector in view_more_selectors:
                try:
                    # Try to find the button
                    buttons = driver.find_elements(By.XPATH, selector)
                    
                    for button in buttons:
                        # Check if button is visible and clickable
                        if button.is_displayed() and button.is_enabled():
                            # Scroll to button
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                            time.sleep(0.5)
                            
                            # Click the button
                            try:
                                button.click()
                                self.logger.info(f"Clicked 'View More' button (click #{clicks + 1})")
                                clicks += 1
                                button_found = True
                                
                                # Wait for content to load
                                time.sleep(2)
                                break
                            except Exception as click_error:
                                # Try JavaScript click if normal click fails
                                try:
                                    driver.execute_script("arguments[0].click();", button)
                                    self.logger.info(f"Clicked 'View More' button via JS (click #{clicks + 1})")
                                    clicks += 1
                                    button_found = True
                                    time.sleep(2)
                                    break
                                except:
                                    continue
                    
                    if button_found:
                        break
                        
                except NoSuchElementException:
                    continue
                except Exception as e:
                    self.logger.debug(f"Error with selector {selector}: {e}")
                    continue
            
            if not button_found:
                # No more "View More" buttons found
                self.logger.info(f"No more 'View More' buttons found after {clicks} clicks")
                break
        
        return clicks
    
    def _extract_rooms_from_dom(self, driver: webdriver.Chrome) -> List[Dict[str, Any]]:
        """
        Extract room data directly from DOM after all rooms are loaded
        
        Args:
            driver: Selenium WebDriver
            
        Returns:
            List of room dictionaries
        """
        rooms = driver.execute_script('''
            try {
                const rooms = [];
                
                // Look for room card elements - University Living typically uses these patterns
                const roomSelectors = [
                    '[class*="room-card"]',
                    '[class*="RoomCard"]',
                    '[class*="room-type"]',
                    '[class*="RoomType"]',
                    '[data-testid*="room"]',
                    '.room-listing-card',
                    '.property-room',
                    '[class*="accommodation-card"]',
                ];
                
                let roomElements = [];
                for (const selector of roomSelectors) {
                    const elements = document.querySelectorAll(selector);
                    if (elements.length > 0) {
                        roomElements = elements;
                        console.log(`Found ${elements.length} rooms with selector: ${selector}`);
                        break;
                    }
                }
                
                // If no room cards found, try to extract from data attributes or JSON
                if (roomElements.length === 0) {
                    // Try to find rooms in any embedded JSON data
                    const scripts = document.querySelectorAll('script[type="application/json"]');
                    for (const script of scripts) {
                        try {
                            const data = JSON.parse(script.textContent);
                            if (data.rooms && Array.isArray(data.rooms)) {
                                return data.rooms;
                            }
                        } catch(e) {}
                    }
                }
                
                // Extract data from room elements
                roomElements.forEach((el, index) => {
                    const room = {
                        name: '',
                        category: '',
                        price: '',
                        images: [],
                        tenancies: [],
                    };
                    
                    // Extract room name
                    const nameEl = el.querySelector('[class*="title"], [class*="name"], h2, h3, h4');
                    if (nameEl) {
                        room.name = nameEl.textContent.trim();
                    }
                    
                    // Extract price
                    const priceEl = el.querySelector('[class*="price"], [class*="Price"]');
                    if (priceEl) {
                        room.price = priceEl.textContent.trim();
                    }
                    
                    // Extract images
                    const images = el.querySelectorAll('img');
                    images.forEach(img => {
                        const src = img.src || img.dataset.src;
                        if (src && !src.includes('placeholder')) {
                            room.images.push(src);
                        }
                    });
                    
                    // Try to extract tenancy info
                    const tenancyEls = el.querySelectorAll('[class*="tenancy"], [class*="duration"], [class*="lease"]');
                    tenancyEls.forEach(tel => {
                        room.tenancies.push({
                            label: tel.textContent.trim()
                        });
                    });
                    
                    if (room.name) {
                        rooms.push(room);
                    }
                });
                
                return rooms;
            } catch(e) {
                console.error('Room extraction error:', e);
                return [];
            }
        ''')
        
        return rooms or []
    
    def _extract_all_rooms_via_api(self, driver: webdriver.Chrome, property_slug: str) -> List[Dict[str, Any]]:
        """
        Try to extract all rooms by calling the API directly
        University Living might have an API endpoint for rooms
        
        Args:
            driver: Selenium WebDriver
            property_slug: Property slug from URL
            
        Returns:
            List of room dictionaries
        """
        rooms = driver.execute_script('''
            return new Promise((resolve, reject) => {
                // Try to find the property ID from the page
                let propertyId = null;
                
                // Check __NEXT_DATA__ for property ID
                try {
                    const nextData = JSON.parse(document.getElementById('__NEXT_DATA__').textContent);
                    const propertyDetails = nextData?.props?.pageProps?.propertyDetails;
                    propertyId = propertyDetails?._id || propertyDetails?.id;
                } catch(e) {}
                
                if (!propertyId) {
                    resolve([]);
                    return;
                }
                
                // Try to fetch rooms from API
                fetch(`/api/property/${propertyId}/rooms`)
                    .then(response => response.json())
                    .then(data => {
                        if (data.rooms && Array.isArray(data.rooms)) {
                            resolve(data.rooms);
                        } else {
                            resolve([]);
                        }
                    })
                    .catch(err => {
                        console.error('API fetch error:', err);
                        resolve([]);
                    });
            });
        ''')
        
        return rooms or []
    
    def extract_all_room_data(self, url: str, max_retries: int = 2) -> Dict[str, Any]:
        """
        Extract ALL room data by calling University Living API directly
        
        Args:
            url: University Living property URL
            max_retries: Maximum retry attempts
            
        Returns:
            Dictionary with all room data
        """
        for attempt in range(max_retries + 1):
            try:
                # First, fetch the page to get property ID and initial data
                self.logger.info(f"Fetching property page: {url}")
                
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                }
                
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                html = response.text
                
                # Extract __NEXT_DATA__
                next_data = self._extract_next_data_from_html(html)
                property_data = self._get_property_details(next_data)
                
                initial_rooms = property_data.get('rooms', [])
                show_more = property_data.get('showViewMoreRoom', False)
                property_id = property_data.get('propertyId') or property_data.get('_id') or property_data.get('id')
                property_slug = property_data.get('slug')
                
                # Extract slug from URL if not in property data
                if not property_slug:
                    # URL format: .../property/chapter-spitalfields
                    slug_match = re.search(r'/property/([^/\?]+)', url)
                    if slug_match:
                        property_slug = slug_match.group(1)
                
                self.logger.info(f"Property ID: {property_id}, Slug: {property_slug}")
                self.logger.info(f"Initial rooms: {len(initial_rooms)}, showViewMoreRoom: {show_more}")
                
                all_rooms = list(initial_rooms)
                api_fetch_success = False
                
                # If there are more rooms, fetch them from API using slug
                if show_more and property_slug:
                    # Try to get all rooms from API
                    api_rooms = self._fetch_all_rooms_from_api(property_slug)
                    
                    if api_rooms and len(api_rooms) > len(initial_rooms):
                        all_rooms = api_rooms
                        api_fetch_success = True
                        self.logger.info(f"✅ Got {len(all_rooms)} rooms from API")
                    else:
                        # Try to get room IDs from roomTypes and fetch those
                        room_types = property_data.get('roomTypes', [])
                        if room_types:
                            room_ids = []
                            for rt in room_types:
                                if isinstance(rt, dict):
                                    rid = rt.get('_id') or rt.get('id')
                                    if rid:
                                        room_ids.append(rid)
                            
                            if room_ids:
                                api_rooms = self._fetch_rooms_paginated(property_id, room_ids)
                                if api_rooms and len(api_rooms) > len(initial_rooms):
                                    all_rooms = api_rooms
                                    api_fetch_success = True
                                    self.logger.info(f"✅ Got {len(all_rooms)} rooms from paginated API")
                
                # Calculate total tenancies
                total_tenancies = 0
                for room in all_rooms:
                    rates = room.get('rates', []) or room.get('tenancies', [])
                    if isinstance(rates, list):
                        total_tenancies += len(rates)
                
                result = {
                    'success': True,
                    'url': url,
                    'rooms': all_rooms,
                    'room_count': len(all_rooms),
                    'total_tenancies': total_tenancies,
                    'initial_room_count': len(initial_rooms),
                    'was_paginated': show_more,
                    'api_fetch_success': api_fetch_success,
                    'property_data': property_data,
                    'property_id': property_id,
                }
                
                self.logger.info(f"✅ Extracted {len(all_rooms)} rooms with {total_tenancies} tenancies")
                return result
                
            except Exception as e:
                if attempt < max_retries:
                    self.logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying...")
                    time.sleep(5)
                    continue
                else:
                    self.logger.error(f"❌ Failed after {max_retries + 1} attempts: {e}")
                    return {
                        'success': False,
                        'url': url,
                        'error': str(e),
                        'rooms': [],
                        'room_count': 0,
                        'total_tenancies': 0,
                    }
        
        return {
            'success': False,
            'url': url,
            'error': 'Max retries exceeded',
            'rooms': [],
            'room_count': 0,
            'total_tenancies': 0,
        }
    
    def scrape_url(self, url: str) -> Dict[str, Any]:
        """
        Full scrape of University Living property with all rooms
        
        Args:
            url: University Living property URL
            
        Returns:
            Dict with all scraped data including expanded room data
        """
        # First, get all room data via browser automation
        room_result = self.extract_all_room_data(url)
        
        if not room_result['success']:
            return {
                'success': False,
                'url': url,
                'error': room_result.get('error', 'Unknown error'),
                'scraper': 'universityliving_puppeteer'
            }
        
        # Get full property data
        property_data = room_result.get('property_data', {})
        rooms = room_result.get('rooms', [])
        
        # Process rooms
        room_types = []
        total_room_images = 0
        total_tenancies = 0
        
        for room in rooms:
            room_images = room.get('images', [])
            room_floor_plans = room.get('floorPlans', [])
            rates = room.get('rates', [])
            
            total_room_images += len(room_images) + len(room_floor_plans)
            total_tenancies += len(rates)
            
            room_types.append({
                'name': room.get('title') or room.get('name', ''),
                'category': room.get('category', ''),
                'area': f"{room.get('area', '')} {room.get('areaUnit', '')}".strip(),
                'description': self._clean_html(room.get('description', '')),
                'image_count': len(room_images),
                'floor_plan_count': len(room_floor_plans),
                'tenancy_count': len(rates),
                'rates': rates,
                'images': room_images,
                'tourlink': room.get('tourlink'),
            })
        
        # Extract other data from property_data
        # Images
        images = []
        media = property_data.get('media', [])
        for item in media:
            if isinstance(item, dict):
                url_val = item.get('url') or item.get('src')
                if url_val:
                    images.append(url_val)
            elif isinstance(item, str):
                images.append(item)
        
        # Videos
        videos = []
        video_url = property_data.get('videoUrl', [])
        if isinstance(video_url, list):
            videos.extend(video_url)
        elif isinstance(video_url, str):
            videos.append(video_url)
        
        # Virtual tours (including tourlink)
        virtual_tours = []
        tourlink = property_data.get('tourlink', [])
        if isinstance(tourlink, list):
            virtual_tours.extend(tourlink)
        elif isinstance(tourlink, str):
            virtual_tours.append(tourlink)
        
        # Room tourlinks
        for room in rooms:
            if room.get('tourlink'):
                virtual_tours.append(room['tourlink'])
        
        # Offers (including specialOffer)
        offers = list(property_data.get('offers', []))
        special_offer = property_data.get('specialOffer', {})
        if special_offer.get('cashback') or special_offer.get('ulExclusiveVoucher'):
            offers.append({
                'title': 'Special Offer',
                'cashback': special_offer.get('cashback'),
                'voucher': special_offer.get('ulExclusiveVoucher'),
                'total': special_offer.get('totalCampaignOfferAmount'),
            })
        
        # FAQs
        faqs = property_data.get('faq', [])
        
        return {
            'success': True,
            'url': url,
            'scraper': 'universityliving_puppeteer',
            'raw_json': property_data,
            'metadata': {
                'title': property_data.get('name', ''),
                'description': self._clean_html(property_data.get('description', '')),
                
                # Media
                'images': images,
                'videos': videos,
                'virtual_tours': list(set(virtual_tours)),
                'floor_plans': property_data.get('floorPlan', []),
                'student_approved_media': property_data.get('studentApprovedMedia', []),
                
                # Rooms (expanded)
                'room_types': room_types,
                'room_count': len(room_types),
                'total_room_images': total_room_images,
                'total_tenancies': total_tenancies,
                
                # Offers
                'offers': offers,
                
                # FAQs
                'faqs': faqs,
                
                # Other data
                'amenities': property_data.get('amenities', []),
                'rent_includes': property_data.get('rentIncludes', []),
                'safety_security': property_data.get('safetyAndSecurity', []),
                'property_features': property_data.get('propertyFeatures', []),
                
                # Stats
                'total_beds': property_data.get('totalBeds'),
                'rating': property_data.get('rating'),
                
                # Pagination info
                'was_paginated': room_result['was_paginated'],
                'initial_room_count': room_result['initial_room_count'],
                'clicks_to_expand': room_result['clicks_to_expand'],
            }
        }


if __name__ == "__main__":
    # Test scraper
    scraper = UniversityLivingPuppeteerScraper()
    
    test_url = "https://www.universityliving.com/united-kingdom/london/property/chapter-spitalfields"
    
    print(f"\n{'='*60}")
    print(f"Testing: {test_url}")
    print('='*60)
    
    result = scraper.scrape_url(test_url)
    
    if result['success']:
        print(f"✅ Success! Property: {result['metadata']['title']}")
        print(f"   Rooms: {result['metadata']['room_count']} (was paginated: {result['metadata']['was_paginated']})")
        print(f"   Total Tenancies: {result['metadata']['total_tenancies']}")
        print(f"   Images: {len(result['metadata']['images'])}")
        print(f"   Videos: {len(result['metadata']['videos'])}")
        print(f"   Virtual Tours: {len(result['metadata']['virtual_tours'])}")
        print(f"   Offers: {len(result['metadata']['offers'])}")
        print(f"   FAQs: {len(result['metadata']['faqs'])}")
    else:
        print(f"❌ Failed: {result.get('error')}")

