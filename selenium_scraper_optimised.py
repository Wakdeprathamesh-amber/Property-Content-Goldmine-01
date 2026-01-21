"""
Optimized Selenium-based scraper for apartments.com
Based on actual HTML structure analysis
"""

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
import json
import time
import undetected_chromedriver as uc


class OptimizedSeleniumScraper:
    def __init__(self, headless=False):
        """
        Initialize optimized Selenium scraper with anti-detection measures

        Args:
            headless: Run browser in headless mode (no GUI)
        """
        self.headless = headless
        self.driver = None

    def setup_driver(self):
        """Setup undetected Chrome driver to bypass bot detection"""
        try:
            # Create options for undetected chromedriver
            options = uc.ChromeOptions()

            if self.headless:
                options.add_argument('--headless=new')

            # Additional options for stability
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--disable-blink-features=AutomationControlled')

            # Use undetected chromedriver
            self.driver = uc.Chrome(options=options, version_main=None)

            print("Successfully initialized undetected Chrome driver")
            return True

        except Exception as e:
            print(f"Error setting up undetected Chrome driver: {e}")
            print("\nTrying fallback to regular Chrome driver...")

            # Fallback to regular driver
            try:
                chrome_options = Options()
                if self.headless:
                    chrome_options.add_argument('--headless=new')
                chrome_options.add_argument('--disable-blink-features=AutomationControlled')
                chrome_options.add_argument('--window-size=1920,1080')

                self.driver = webdriver.Chrome(options=chrome_options)
                return True
            except Exception as e2:
                print(f"Fallback also failed: {e2}")
                return False

    def wait_for_page_load(self, timeout=30):
        """Wait for page to fully load with multiple checks"""
        try:
            # Wait for property name to be present
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CLASS_NAME, "propertyName"))
            )

            # Wait for price information
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CLASS_NAME, "rentInfoDetail"))
            )

            # Give more time for dynamic content
            time.sleep(3)

            return True
        except TimeoutException:
            print("Warning: Timeout waiting for page elements")
            return False

    def scrape_apartment(self, url, wait_time=8):
        """
        Scrape apartment data using Selenium with optimized selectors

        Args:
            url: URL to scrape
            wait_time: Additional time to wait after page load (seconds)
        """
        if not self.driver:
            if not self.setup_driver():
                return None

        try:
            print(f"Loading page: {url}")

            # Initial page load with longer timeout
            self.driver.set_page_load_timeout(60)
            self.driver.get(url)

            # Simulate human behavior - wait a bit before interacting
            time.sleep(3)

            # Wait for page to load
            if not self.wait_for_page_load():
                print("Warning: Page may not have loaded completely")

            # Additional wait for any lazy-loaded content
            time.sleep(wait_time)

            # Scroll to load all content with human-like pauses
            print("Scrolling to load content...")
            self.driver.execute_script("window.scrollTo({top: document.body.scrollHeight/4, behavior: 'smooth'});")
            time.sleep(2)
            self.driver.execute_script("window.scrollTo({top: document.body.scrollHeight/2, behavior: 'smooth'});")
            time.sleep(2)
            self.driver.execute_script("window.scrollTo({top: document.body.scrollHeight, behavior: 'smooth'});")
            time.sleep(3)
            self.driver.execute_script("window.scrollTo({top: 0, behavior: 'smooth'});")
            time.sleep(2)

            # Get page source and parse
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')

            # Extract all data using optimized selectors
            apartment_data = {
                'url': url,
                'property_name': self._extract_property_name(soup),
                'address': self._extract_address(soup),
                'pricing': self._extract_pricing(soup),
                'amenities': self._extract_amenities(soup),
                'amenities_count': self._count_amenities(soup),
                'description': self._extract_description(soup),
                'about_word_count': self._count_about_words(soup),
                'contact_info': self._extract_contact_info(soup),
                'photos': self._extract_photos(soup),
                'image_count': self._count_images(soup),
                'video_count': self._count_videos(soup),
                'virtual_tours': self._extract_virtual_tours(soup),
                'virtual_tour_count': self._count_virtual_tours(soup),
                'features': self._extract_features(soup),
                'offers': self._extract_offers(soup),
                'pet_policy': self._extract_pet_policy(soup),
                'fees': self._extract_fees(soup),
                'fees_and_policy': self._extract_fees_and_policy(soup),
                'floor_plans': self._extract_floor_plans(soup),
                'room_type_count': self._count_room_types(soup),
                'tenancy_count': self._count_tenancy(soup),
                'available_units': self._extract_available_units(soup),
                'frequently_asked_questions': self._extract_faqs(soup),
                'faq_count': self._count_faqs(soup),
                'total_renter_reviews': self._extract_renter_reviews(soup)
            }

            return apartment_data

        except Exception as e:
            print(f"Error scraping with Selenium: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _extract_property_name(self, soup):
        """Extract property name"""
        try:
            name = soup.find('h1', class_='propertyName', id='propertyName')
            return name.get_text(strip=True) if name else None
        except:
            return None

    def _extract_address(self, soup):
        """Extract full address"""
        try:
            address = {}
            address_container = soup.find('div', class_='propertyAddressContainer')

            if address_container:
                # Get street address
                street = address_container.find('span', {'itemprop': 'streetAddress'})
                if street:
                    address['street'] = street.get_text(strip=True)

                # Get city, state, zip
                locality = address_container.find('span', {'itemprop': 'addressLocality'})
                region = address_container.find('span', {'itemprop': 'addressRegion'})
                postal = address_container.find('span', {'itemprop': 'postalCode'})

                if locality:
                    address['city'] = locality.get_text(strip=True)
                if region:
                    address['state'] = region.get_text(strip=True)
                if postal:
                    address['zip'] = postal.get_text(strip=True)

                # Build full address
                if address:
                    parts = []
                    if 'street' in address:
                        parts.append(address['street'])
                    if 'city' in address:
                        parts.append(address['city'])
                    if 'state' in address and 'zip' in address:
                        parts.append(f"{address['state']} {address['zip']}")
                    address['full_address'] = ', '.join(parts)

            return address if address else None
        except:
            return None

    def _extract_pricing(self, soup):
        """Extract pricing information"""
        try:
            pricing = {}
            price_elems = soup.find_all('p', class_='rentInfoDetail')

            if price_elems and len(price_elems) >= 4:
                # First element: Rent
                rent_text = price_elems[0].get_text(strip=True)
                pricing['rent'] = rent_text.split('View Fees')[0].strip()

                # Second element: Bedrooms
                pricing['bedrooms'] = price_elems[1].get_text(strip=True)

                # Third element: Bathrooms
                pricing['bathrooms'] = price_elems[2].get_text(strip=True)

                # Fourth element: Square footage
                pricing['square_footage'] = price_elems[3].get_text(strip=True)

            return pricing if pricing else None
        except:
            return None

    def _extract_amenities(self, soup):
        """Extract amenities with separation between community and apartment"""
        try:
            amenities = {
                'community': [],
                'apartment': [],
                'highlights': []
            }

            amenities_section = soup.find('section', class_='amenitiesSection')

            if amenities_section:
                # Get highlighted amenities (with icons)
                amenity_labels = amenities_section.find_all('p', class_='amenityLabel')
                amenities['highlights'] = [label.get_text(strip=True) for label in amenity_labels]

                # Get section titles to separate community vs apartment
                section_titles = amenities_section.find_all('h2', class_='sectionTitle')

                for i, title in enumerate(section_titles):
                    title_text = title.get_text(strip=True).lower()

                    # Find the amenities list following this title
                    amenity_list = title.find_next('ul', class_='combinedAmenitiesList')

                    if amenity_list:
                        items = [li.get_text(strip=True) for li in amenity_list.find_all('li', class_='specInfo')]

                        if 'community' in title_text:
                            amenities['community'] = items
                        elif 'apartment' in title_text or 'unit' in title_text:
                            amenities['apartment'] = items

            return amenities if (amenities['community'] or amenities['apartment'] or amenities['highlights']) else None
        except:
            return None

    def _extract_description(self, soup):
        """Extract property description"""
        try:
            desc_section = soup.find('section', {'id': 'descriptionSection'})
            if desc_section:
                # Get all paragraphs in description
                paragraphs = desc_section.find_all('p')
                description = ' '.join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])
                return description if description else None
            return None
        except:
            return None

    def _extract_contact_info(self, soup):
        """Extract contact information"""
        try:
            contact = {}

            # Look for phone number
            phone_elem = soup.find('a', class_='phoneNumber')
            if phone_elem:
                contact['phone'] = phone_elem.get_text(strip=True)

            # Look for office hours
            hours_elem = soup.find('div', class_='officeHours')
            if hours_elem:
                contact['office_hours'] = hours_elem.get_text(strip=True)

            return contact if contact else None
        except:
            return None

    def _extract_photos(self, soup):
        """Extract photo URLs"""
        try:
            photos = []

            # Look for images in carousel
            carousel_imgs = soup.find_all('img', class_='carouselPhoto')
            for img in carousel_imgs:
                src = img.get('src') or img.get('data-src')
                if src and src.startswith('http'):
                    photos.append(src)

            # Alternative: look for other image patterns
            if not photos:
                all_imgs = soup.find_all('img')
                for img in all_imgs:
                    src = img.get('src') or img.get('data-src')
                    if src and 'apartments.com' in src and any(x in src for x in ['primary-photo', 'building-photo', 'interior']):
                        photos.append(src)

            return photos if photos else None
        except:
            return None

    def _extract_features(self, soup):
        """Extract special features or highlights"""
        try:
            features = []

            features_section = soup.find('div', class_='specials')
            if features_section:
                feature_items = features_section.find_all('li')
                features = [item.get_text(strip=True) for item in feature_items]

            return features if features else None
        except:
            return None

    def _extract_pet_policy(self, soup):
        """Extract pet policy information"""
        try:
            pet_section = soup.find('div', class_='petPolicyDetails')
            if not pet_section:
                pet_section = soup.find('section', {'id': 'petPolicySection'})

            if pet_section:
                return pet_section.get_text(strip=True)
            return None
        except:
            return None

    def _extract_fees(self, soup):
        """Extract fees information"""
        try:
            fees = []

            fees_wrapper = soup.find('div', class_='feesWrapper')
            if fees_wrapper:
                fee_items = fees_wrapper.find_all('div', class_='fee')
                fees = [fee.get_text(strip=True) for fee in fee_items]

            return fees if fees else None
        except:
            return None

    def _extract_virtual_tours(self, soup):
        """Extract virtual tour information and links"""
        try:
            tours = {
                'count': 0,
                'type': None,
                'links': []
            }

            # Look for virtual tour button with count
            tour_btn = soup.find('button', class_='js-carouselTourBtn')
            if tour_btn:
                tour_text = tour_btn.get_text(strip=True)
                # Extract number from text like "34 Virtual Tours"
                import re
                count_match = re.search(r'(\d+)', tour_text)
                if count_match:
                    tours['count'] = int(count_match.group(1))

            # Check for Matterport 3D tours
            matterport_section = soup.find('section', {'id': 'matterport3dSection'})
            if matterport_section:
                tours['type'] = 'Matterport 3D'

                # Get iframe sources
                iframes = matterport_section.find_all('iframe')
                for iframe in iframes:
                    src = iframe.get('src')
                    if src:
                        tours['links'].append(src)

            # Also check the virtual tour tab/iframe
            vt_iframe = soup.find('iframe', {'id': 'virtualTourThumbsIframe'})
            if vt_iframe:
                src = vt_iframe.get('src')
                if src and src not in tours['links']:
                    tours['links'].append(src)

            return tours if (tours['count'] > 0 or tours['links']) else None
        except:
            return None

    def _extract_floor_plans(self, soup):
        """Extract floor plan information with price ranges"""
        try:
            floor_plans = []

            # Find all floor plan containers
            availability_section = soup.find('section', {'id': 'availabilitySection'})
            if not availability_section:
                return None

            floor_plan_containers = availability_section.find_all('div', class_='priceGridModelWrapper')

            for container in floor_plan_containers:
                plan = {}

                # Get floor plan name
                model_name = container.find('span', class_='modelName')
                if model_name:
                    plan['name'] = model_name.get_text(strip=True)

                # Get price range
                rent_label = container.find('span', class_='rentLabel')
                if rent_label:
                    plan['price_range'] = rent_label.get_text(strip=True)

                # Get bed/bath/sqft info
                details = container.find_all('span', class_='detailsTextWrapper')
                if details:
                    details_text = [d.get_text(strip=True) for d in details]
                    for detail in details_text:
                        if 'Bath' in detail:
                            plan['bathrooms'] = detail
                        elif 'Bed' in detail or 'Studio' in detail:
                            plan['bedrooms'] = detail
                        elif 'Sq Ft' in detail:
                            plan['square_footage'] = detail

                # Get availability count
                avail_elem = container.find('div', class_='availability')
                if avail_elem:
                    plan['units_available'] = avail_elem.get_text(strip=True)

                # Get floor plan image
                floor_plan_img = container.find('div', class_='floorPlanButtonImage')
                if floor_plan_img:
                    img_url = floor_plan_img.get('data-background-image')
                    if img_url:
                        plan['floor_plan_image'] = img_url

                if plan:
                    floor_plans.append(plan)

            return floor_plans if floor_plans else None
        except:
            return None

    def _extract_available_units(self, soup):
        """Extract individual available units with specific pricing"""
        try:
            units = []

            # Find availability section
            availability_section = soup.find('section', {'id': 'availabilitySection'})
            if not availability_section:
                return None

            # Find all unit containers
            unit_containers = availability_section.find_all('li', class_='unitContainer')

            for container in unit_containers:
                unit = {}

                # Get unit number
                unit_col = container.find('div', class_='unitColumn')
                if unit_col:
                    unit_span = unit_col.find('span', title=True)
                    if unit_span:
                        unit['unit_number'] = unit_span.get('title') or unit_span.get_text(strip=True)

                # Get price
                pricing_col = container.find('div', class_='pricingColumn')
                if pricing_col:
                    price_spans = pricing_col.find_all('span')
                    for span in price_spans:
                        text = span.get_text(strip=True)
                        if '$' in text:
                            unit['price'] = text
                            break

                # Get square footage
                sqft_col = container.find('div', class_='sqftColumn')
                if sqft_col:
                    sqft_spans = sqft_col.find_all('span')
                    for span in sqft_spans:
                        text = span.get_text(strip=True)
                        if text.isdigit():
                            unit['square_feet'] = text
                            break

                # Get availability date
                avail_col = container.find('div', class_='availableColumn')
                if avail_col:
                    date_span = avail_col.find('span', class_='dateAvailable')
                    if date_span:
                        # Get the actual date text, not the screenReaderOnly span
                        date_text = date_span.get_text(strip=True)
                        unit['available_date'] = date_text.replace('availibility', '').strip()

                # Get floor plan/model from data attributes
                model = container.get('data-model')
                if model:
                    unit['floor_plan'] = model

                beds = container.get('data-beds')
                baths = container.get('data-baths')
                if beds:
                    unit['bedrooms'] = 'Studio' if beds == '0' else f"{beds} Bed{'s' if int(beds) > 1 else ''}"
                if baths:
                    unit['bathrooms'] = f"{baths} Bath{'s' if int(baths) > 1 else ''}"

                if unit and 'unit_number' in unit:
                    units.append(unit)

            return units if units else None
        except Exception as e:
            print(f"Error extracting units: {e}")
            return None

    def _count_images(self, soup):
        """Count total number of images"""
        try:
            count = 0

            # Look for the photo count button text (e.g., "70 Photos")
            photo_btn = soup.find('button', class_='js-carouselPhotoBtn')
            if photo_btn:
                photo_text = photo_btn.get_text(strip=True)
                import re
                count_match = re.search(r'(\d+)', photo_text)
                if count_match:
                    return int(count_match.group(1))

            # Alternative: Count carousel images
            carousel_imgs = soup.find_all('img', class_='carouselPhoto')
            if carousel_imgs:
                count = len(carousel_imgs)

            # Alternative: Count gallery images
            if count == 0:
                gallery_imgs = soup.find_all('img', {'data-tag': 'property-photo'})
                count = len(gallery_imgs)

            # Alternative: Check media section
            if count == 0:
                media_section = soup.find('section', {'id': 'mediaSectionContainer'})
                if media_section:
                    all_media_imgs = media_section.find_all('img')
                    count = len(all_media_imgs)

            return count
        except:
            return 0

    def _count_videos(self, soup):
        """Count total number of videos"""
        try:
            count = 0

            # Look for the video count button text (e.g., "1 Video")
            video_btn = soup.find('button', class_='js-carouselVideoBtn')
            if video_btn:
                video_text = video_btn.get_text(strip=True)
                import re
                count_match = re.search(r'(\d+)', video_text)
                if count_match:
                    return int(count_match.group(1))

            # Alternative: Look for video elements
            videos = soup.find_all('video')
            if videos:
                count = len(videos)

            # Alternative: Check for YouTube or Vimeo embeds
            if count == 0:
                iframes = soup.find_all('iframe')
                for iframe in iframes:
                    src = iframe.get('src', '')
                    if 'youtube' in src or 'vimeo' in src:
                        count += 1

            return count
        except:
            return 0

    def _count_virtual_tours(self, soup):
        """Count virtual tours"""
        try:
            # Look for virtual tour button with count
            tour_btn = soup.find('button', class_='js-carouselTourBtn')
            if tour_btn:
                tour_text = tour_btn.get_text(strip=True)
                import re
                count_match = re.search(r'(\d+)', tour_text)
                if count_match:
                    return int(count_match.group(1))

            # Alternative: count tour iframes
            tour_iframes = soup.find_all('iframe', {'id': lambda x: x and 'tour' in x.lower()})
            if tour_iframes:
                return len(tour_iframes)

            return 0
        except:
            return 0

    def _extract_offers(self, soup):
        """Extract special offers and promotions"""
        try:
            offers = []

            # Look for specials section
            specials_section = soup.find('section', {'id': 'specialsSection'})
            if specials_section:
                offer_items = specials_section.find_all('div', class_='special')
                for item in offer_items:
                    offer_text = item.get_text(strip=True)
                    if offer_text:
                        offers.append(offer_text)

            # Alternative: look for promo banners
            if not offers:
                promo_divs = soup.find_all('div', class_=lambda x: x and ('promo' in x.lower() or 'special' in x.lower()))
                for promo in promo_divs:
                    promo_text = promo.get_text(strip=True)
                    if promo_text and len(promo_text) < 500:
                        offers.append(promo_text)

            return offers if offers else None
        except:
            return None

    def _count_about_words(self, soup):
        """Count words in the About/Description section"""
        try:
            description = self._extract_description(soup)
            if description:
                words = description.split()
                return len(words)
            return 0
        except:
            return 0

    def _count_room_types(self, soup):
        """Count number of different room types/floor plans"""
        try:
            floor_plans = self._extract_floor_plans(soup)
            if floor_plans:
                return len(floor_plans)
            return 0
        except:
            return 0

    def _count_tenancy(self, soup):
        """Count total available units (tenancy)"""
        try:
            units = self._extract_available_units(soup)
            if units:
                return len(units)
            return 0
        except:
            return 0

    def _count_amenities(self, soup):
        """Count total number of amenities"""
        try:
            amenities_data = self._extract_amenities(soup)
            if amenities_data:
                total = 0
                if amenities_data.get('community'):
                    total += len(amenities_data['community'])
                if amenities_data.get('apartment'):
                    total += len(amenities_data['apartment'])
                if amenities_data.get('highlights'):
                    total += len(amenities_data['highlights'])
                return total
            return 0
        except:
            return 0

    def _extract_fees_and_policy(self, soup):
        """Extract comprehensive fees and policy information"""
        try:
            fees_policy = {
                'fees': [],
                'deposits': [],
                'pet_policy': None,
                'parking': None,
                'lease_terms': []
            }

            # Get fees
            fees_section = soup.find('section', {'id': 'feesSection'})
            if fees_section:
                fee_items = fees_section.find_all('div', class_='fee')
                fees_policy['fees'] = [fee.get_text(strip=True) for fee in fee_items]

            # Get deposits
            deposit_section = soup.find('div', class_='deposits')
            if deposit_section:
                deposit_items = deposit_section.find_all('li')
                fees_policy['deposits'] = [item.get_text(strip=True) for item in deposit_items]

            # Get pet policy
            pet_policy = self._extract_pet_policy(soup)
            if pet_policy:
                fees_policy['pet_policy'] = pet_policy

            # Get parking info
            parking_section = soup.find('div', class_=lambda x: x and 'parking' in x.lower())
            if parking_section:
                fees_policy['parking'] = parking_section.get_text(strip=True)

            # Get lease terms
            lease_section = soup.find('div', class_='leaseTerms')
            if lease_section:
                lease_items = lease_section.find_all('li')
                fees_policy['lease_terms'] = [item.get_text(strip=True) for item in lease_items]

            # Return None if empty
            if not any([fees_policy['fees'], fees_policy['deposits'], fees_policy['pet_policy'],
                       fees_policy['parking'], fees_policy['lease_terms']]):
                return None

            return fees_policy
        except:
            return None

    def _extract_faqs(self, soup):
        """Extract Frequently Asked Questions"""
        try:
            faqs = []

            # Look for all spans with class 'question' (FAQ questions)
            question_spans = soup.find_all('span', class_='question')

            for question_span in question_spans:
                faq = {}

                # Extract question text
                faq['question'] = question_span.get_text(strip=True)

                # Find the parent div and look for answer div
                parent_div = question_span.find_parent('div')
                if parent_div:
                    answer_div = parent_div.find('div', class_='answer')
                    if answer_div:
                        # Get all paragraphs in the answer
                        paragraphs = answer_div.find_all('p')
                        if paragraphs:
                            faq['answer'] = ' '.join([p.get_text(strip=True) for p in paragraphs])
                        else:
                            faq['answer'] = answer_div.get_text(strip=True)

                if faq.get('question') and faq.get('answer'):
                    faqs.append(faq)

            # Alternative: Look for FAQ section
            if not faqs:
                faq_section = soup.find('section', {'id': 'faqSection'})
                if not faq_section:
                    faq_section = soup.find('div', {'id': 'faqSection'})
                if not faq_section:
                    faq_section = soup.find('section', class_=lambda x: x and 'faq' in x.lower())
                if not faq_section:
                    faq_section = soup.find('div', class_=lambda x: x and 'faq' in x.lower())

                if faq_section:
                    # Look for collapsible FAQ items
                    collapsible_items = faq_section.find_all('div', class_='collapsible')

                    if collapsible_items:
                        for item in collapsible_items:
                            faq = {}

                            # Extract question from button or span
                            question_btn = item.find('button', class_='collapsibleToggle')
                            if question_btn:
                                question_span = question_btn.find('span', class_='question')
                                if question_span:
                                    faq['question'] = question_span.get_text(strip=True)

                            # Extract answer from collapsibleContent
                            answer_div = item.find('div', class_='collapsibleContent')
                            if answer_div:
                                answer_span = answer_div.find('span', class_='answer')
                                if answer_span:
                                    faq['answer'] = answer_span.get_text(strip=True)

                            if faq.get('question') and faq.get('answer'):
                                faqs.append(faq)

            return faqs if faqs else None
        except:
            return None

    def _count_faqs(self, soup):
        """Count number of FAQs"""
        try:
            faqs = self._extract_faqs(soup)
            if faqs:
                return len(faqs)
            return 0
        except:
            return 0

    def _extract_renter_reviews(self, soup):
        """Extract total number of renter reviews"""
        try:
            reviews_data = {
                'total_reviews': 0,
                'average_rating': None,
                'rating_breakdown': {}
            }

            import re

            # Look for "93 Renter Reviews" text in the page
            text_search = soup.find_all(string=re.compile(r'\d+\s*Renter\s*Review', re.IGNORECASE))
            if text_search:
                for text in text_search:
                    count_match = re.search(r'(\d+)\s*Renter\s*Review', text, re.IGNORECASE)
                    if count_match:
                        reviews_data['total_reviews'] = int(count_match.group(1))
                        break

            # Alternative: Look for renterReviewsLabel
            if reviews_data['total_reviews'] == 0:
                review_label = soup.find('p', class_='renterReviewsLabel')
                if review_label:
                    label_text = review_label.get_text(strip=True)
                    count_match = re.search(r'(\d+)', label_text)
                    if count_match:
                        reviews_data['total_reviews'] = int(count_match.group(1))

            # Look for reviews section
            reviews_section = soup.find('section', {'id': 'reviewsSection'})
            if not reviews_section:
                reviews_section = soup.find('div', {'id': 'reviewsSection'})
            if not reviews_section:
                reviews_section = soup.find('section', class_=lambda x: x and 'review' in x.lower())
            if not reviews_section:
                reviews_section = soup.find('div', class_=lambda x: x and 'review' in x.lower())

            if reviews_section:
                # Look for review count in header text (e.g., "93 Renter Reviews")
                header = reviews_section.find(['h2', 'h3', 'h4'], class_=lambda x: x and 'title' in x.lower() if x else False)
                if not header:
                    header = reviews_section.find(['h2', 'h3', 'h4'])

                if header and reviews_data['total_reviews'] == 0:
                    header_text = header.get_text(strip=True)
                    count_match = re.search(r'(\d+)\s*(?:Renter\s*)?Review', header_text, re.IGNORECASE)
                    if count_match:
                        reviews_data['total_reviews'] = int(count_match.group(1))

                # Look for average rating in structured data
                rating_schema = soup.find('span', {'itemprop': 'ratingValue'})
                if rating_schema:
                    try:
                        reviews_data['average_rating'] = float(rating_schema.get_text(strip=True))
                    except:
                        pass

                review_count_schema = soup.find('span', {'itemprop': 'reviewCount'})
                if review_count_schema and reviews_data['total_reviews'] == 0:
                    try:
                        reviews_data['total_reviews'] = int(review_count_schema.get_text(strip=True))
                    except:
                        pass

                # Look for average rating in rating element
                if not reviews_data['average_rating']:
                    rating_elem = reviews_section.find('span', class_=lambda x: x and 'rating' in x.lower())
                    if rating_elem:
                        rating_text = rating_elem.get_text(strip=True)
                        rating_match = re.search(r'(\d+\.?\d*)', rating_text)
                        if rating_match:
                            reviews_data['average_rating'] = float(rating_match.group(1))

            return reviews_data if reviews_data['total_reviews'] > 0 else None
        except:
            return None

    def save_html(self, filename='page.html'):
        """Save current page HTML to file"""
        if self.driver:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.driver.page_source)
                print(f"HTML saved to: {filename}")
                return True
            except Exception as e:
                print(f"Error saving HTML: {e}")
                return False
        return False

    def save_to_json(self, data, filename='apartment_data.json'):
        """Save scraped data to JSON file"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"Data saved to {filename}")
            return True
        except Exception as e:
            print(f"Error saving to file: {e}")
            return False

    def close(self):
        """Close the browser"""
        if self.driver:
            self.driver.quit()
            self.driver = None


def main():
    url = "https://www.apartments.com/presidential-towers-chicago-il/dsd9v8j/"

    print("="*60)
    print("OPTIMIZED SELENIUM SCRAPER")
    print("="*60)

    # Create scraper (set headless=True to run without GUI)
    scraper = OptimizedSeleniumScraper(headless=False)

    print(f"\nScraping: {url}")
    print("-"*60)

    try:
        # Scrape the apartment
        data = scraper.scrape_apartment(url)

        if data:
            print("\n[SUCCESS] Data retrieved:")
            print("="*60)
            # Print summary instead of full JSON to avoid encoding errors
            print(f"Property: {data.get('property_name')}")
            print(f"Images: {data.get('image_count')}")
            print(f"Videos: {data.get('video_count')}")
            print(f"Virtual Tours: {data.get('virtual_tour_count')}")
            print(f"Amenities: {data.get('amenities_count')}")
            print(f"Floor Plans: {data.get('room_type_count')}")
            print(f"Available Units: {data.get('tenancy_count')}")
            print(f"FAQs: {data.get('faq_count')}")
            reviews = data.get('total_renter_reviews')
            print(f"Reviews: {reviews['total_reviews'] if reviews else 0}")
            print("="*60)

            # Save to JSON
            output_file = 'presidential_towers_selenium.json'
            scraper.save_to_json(data, output_file)
            print(f"\n[SUCCESS] Data saved to: {output_file}")

            # Optionally save the HTML
            scraper.save_html('presidential_towers_selenium.html')

        else:
            print("\n[FAILED] Could not scrape data")

    finally:
        # Always close the browser
        print("\nClosing browser...")
        scraper.close()


if __name__ == "__main__":
    main()