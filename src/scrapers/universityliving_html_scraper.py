"""
University Living HTML Scraper
Extracts property data from University Living pages using __NEXT_DATA__ (Next.js SSR)
No browser automation needed - simple HTTP request + JSON parsing
"""

import json
import re
import requests
from typing import Dict, Any, Optional, List
from html import unescape
from src.utils.logger import setup_logger


class UniversityLivingHTMLScraper:
    """
    Scrapes University Living properties using HTTP requests
    Extracts __NEXT_DATA__ from HTML source (Next.js server-side rendered data)
    """
    
    def __init__(self):
        """Initialize University Living scraper"""
        self.logger = setup_logger(self.__class__.__name__)
        self.session = requests.Session()
        
        # Set headers to mimic browser
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        })
        
        self.logger.info("University Living HTML scraper initialized")
    
    def _extract_next_data(self, html: str) -> Dict[str, Any]:
        """
        Extract __NEXT_DATA__ from HTML source
        
        Args:
            html: HTML content of the page
            
        Returns:
            Parsed JSON from __NEXT_DATA__ script tag
            
        Raises:
            ValueError: If __NEXT_DATA__ not found
        """
        # Pattern to match <script id="__NEXT_DATA__" type="application/json">...</script>
        pattern = r'<script[^>]*id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>'
        match = re.search(pattern, html, re.DOTALL)
        
        if not match:
            # Try alternative pattern
            pattern = r'<script[^>]*type=["\']application/json["\'][^>]*id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>'
            match = re.search(pattern, html, re.DOTALL)
        
        if not match:
            raise ValueError("__NEXT_DATA__ not found in HTML source")
        
        json_str = match.group(1).strip()
        
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse __NEXT_DATA__ JSON: {e}")
            raise ValueError(f"Invalid JSON in __NEXT_DATA__: {e}")
    
    def _get_property_details(self, next_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract property details from __NEXT_DATA__ structure
        
        Args:
            next_data: Parsed __NEXT_DATA__ JSON
            
        Returns:
            Property details dict
        """
        # Navigate to property data: props -> pageProps -> propertyDetails
        props = next_data.get('props', {})
        page_props = props.get('pageProps', {})
        property_details = page_props.get('propertyDetails', {})
        
        if not property_details:
            # Try alternate paths
            property_details = page_props.get('property', {})
            if not property_details:
                self.logger.warning("propertyDetails not found in expected location")
                # Return what we have
                return page_props
        
        return property_details
    
    def _clean_html(self, html_text: str) -> str:
        """Remove HTML tags and unescape entities"""
        if not html_text:
            return ''
        # Remove HTML tags
        clean = re.sub(r'<[^>]+>', ' ', str(html_text))
        # Unescape HTML entities
        clean = unescape(clean)
        # Normalize whitespace
        clean = re.sub(r'\s+', ' ', clean).strip()
        return clean
    
    def _extract_images(self, data: Dict[str, Any]) -> List[str]:
        """Extract all image URLs from property data"""
        images = []
        
        # Main media array
        media = data.get('media', [])
        if isinstance(media, list):
            for item in media:
                if isinstance(item, dict):
                    url = item.get('url') or item.get('src') or item.get('image')
                    if url and isinstance(url, str):
                        images.append(url)
                elif isinstance(item, str):
                    images.append(item)
        
        # Room images
        rooms = data.get('rooms', [])
        if isinstance(rooms, list):
            for room in rooms:
                if isinstance(room, dict):
                    room_images = room.get('images', [])
                    if isinstance(room_images, list):
                        for img in room_images:
                            if isinstance(img, dict):
                                url = img.get('url') or img.get('src')
                                if url and isinstance(url, str):
                                    images.append(url)
                            elif isinstance(img, str):
                                images.append(img)
        
        # Featured image
        featured = data.get('featuredImage')
        if featured:
            if isinstance(featured, dict):
                url = featured.get('url') or featured.get('src')
                if url and isinstance(url, str):
                    images.append(url)
            elif isinstance(featured, str):
                images.append(featured)
        
        # Deduplicate while preserving order (only strings)
        seen = set()
        unique_images = []
        for img in images:
            if img and isinstance(img, str) and img not in seen:
                seen.add(img)
                unique_images.append(img)
        
        return unique_images
    
    def _extract_videos(self, data: Dict[str, Any]) -> List[str]:
        """Extract all video URLs from property data"""
        videos = []
        
        # Main video URL
        video_url = data.get('videoUrl')
        if video_url and isinstance(video_url, str):
            videos.append(video_url)
        
        # Room videos
        rooms = data.get('rooms', [])
        if isinstance(rooms, list):
            for room in rooms:
                if isinstance(room, dict):
                    room_videos = room.get('videos', [])
                    if isinstance(room_videos, list):
                        for video in room_videos:
                            if isinstance(video, dict):
                                url = video.get('url') or video.get('src')
                                if url and isinstance(url, str):
                                    videos.append(url)
                            elif isinstance(video, str):
                                videos.append(video)
        
        # Media array (type: video)
        media = data.get('media', [])
        if isinstance(media, list):
            for item in media:
                if isinstance(item, dict) and item.get('type') == 'video':
                    url = item.get('url') or item.get('src')
                    if url and isinstance(url, str):
                        videos.append(url)
        
        # Deduplicate (only strings)
        return list(set(v for v in videos if isinstance(v, str)))
    
    def _extract_virtual_tours(self, data: Dict[str, Any]) -> List[str]:
        """Extract virtual tour URLs"""
        tours = []
        
        # Virtual tour URL
        tour_url = data.get('virtualTourUrl') or data.get('virtualTour')
        if tour_url and isinstance(tour_url, str):
            tours.append(tour_url)
        
        # 360 tour
        tour_360 = data.get('tour360Url') or data.get('tour360')
        if tour_360 and isinstance(tour_360, str):
            tours.append(tour_360)
        
        # Media array (type: virtual_tour or 360)
        media = data.get('media', [])
        if isinstance(media, list):
            for item in media:
                if isinstance(item, dict):
                    item_type = str(item.get('type', '')).lower()
                    if 'tour' in item_type or '360' in item_type:
                        url = item.get('url') or item.get('src')
                        if url and isinstance(url, str):
                            tours.append(url)
        
        # Deduplicate (only strings)
        return list(set(t for t in tours if isinstance(t, str)))
    
    def _extract_room_types(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract room types with details"""
        room_types = []
        
        rooms = data.get('rooms', [])
        for room in rooms:
            room_info = {
                'name': room.get('title') or room.get('name', ''),
                'category': room.get('category', ''),
                'area': f"{room.get('area', '')} {room.get('areaUnit', '')}".strip(),
                'description': self._clean_html(room.get('description', '')),
                'amenities': [],
                'pricing': [],
                'images': [],
                'videos': []
            }
            
            # Room amenities
            room_amenities = room.get('amenities', [])
            for amenity in room_amenities:
                if isinstance(amenity, dict):
                    name = amenity.get('title') or amenity.get('name', '')
                    if name:
                        room_info['amenities'].append(name)
                elif isinstance(amenity, str):
                    room_info['amenities'].append(amenity)
            
            # Room pricing/rates
            rates = room.get('rates', [])
            for rate in rates:
                if isinstance(rate, dict):
                    room_info['pricing'].append({
                        'tenancy': rate.get('tenancy', ''),
                        'price': rate.get('displayPrice') or rate.get('price', ''),
                        'check_in': rate.get('checkInDate', ''),
                        'check_out': rate.get('checkoutDate', '')
                    })
            
            # Room images
            room_images = room.get('images', [])
            for img in room_images:
                if isinstance(img, dict):
                    url = img.get('url') or img.get('src')
                    if url:
                        room_info['images'].append(url)
                elif isinstance(img, str):
                    room_info['images'].append(img)
            
            # Room videos
            room_videos = room.get('videos', [])
            for video in room_videos:
                if isinstance(video, str):
                    room_info['videos'].append(video)
                elif isinstance(video, dict):
                    url = video.get('url') or video.get('src')
                    if url:
                        room_info['videos'].append(url)
            
            room_types.append(room_info)
        
        return room_types
    
    def _extract_amenities(self, data: Dict[str, Any]) -> Dict[str, List[str]]:
        """Extract amenities categorized by type"""
        result = {
            'property_amenities': [],
            'rent_includes': [],
            'safety_security': []
        }
        
        # Property amenities
        amenities = data.get('amenities', [])
        for amenity in amenities:
            if isinstance(amenity, dict):
                name = amenity.get('title') or amenity.get('name', '')
                if name:
                    result['property_amenities'].append(name)
            elif isinstance(amenity, str):
                result['property_amenities'].append(amenity)
        
        # Rent includes
        rent_includes = data.get('rentIncludes', [])
        for item in rent_includes:
            if isinstance(item, dict):
                name = item.get('title') or item.get('name', '')
                if name:
                    result['rent_includes'].append(name)
            elif isinstance(item, str):
                result['rent_includes'].append(item)
        
        # Safety & Security
        safety = data.get('safetyAndSecurity', [])
        for item in safety:
            if isinstance(item, dict):
                name = item.get('title') or item.get('name', '')
                if name:
                    result['safety_security'].append(name)
            elif isinstance(item, str):
                result['safety_security'].append(item)
        
        return result
    
    def _extract_offers(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract special offers"""
        offers = []
        
        offers_data = data.get('offers', [])
        for offer in offers_data:
            if isinstance(offer, dict):
                offers.append({
                    'title': offer.get('title', ''),
                    'description': self._clean_html(offer.get('description', '')),
                    'code': offer.get('code', ''),
                    'valid_until': offer.get('validUntil', '')
                })
            elif isinstance(offer, str):
                offers.append({'title': offer, 'description': '', 'code': '', 'valid_until': ''})
        
        return offers
    
    def _extract_payment_details(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract payment and booking details"""
        return {
            'booking_procedure': self._clean_html(data.get('bookingProcedure', '')),
            'cancellation_policy': self._clean_html(data.get('cancellationPolicySmall', '') or data.get('cancellationPolicy', '')),
            'cancellation_policy_full': self._clean_html(data.get('cancellationPolicy', '')),
            'deposit': data.get('deposit', ''),
            'minimum_stay': data.get('minimumStay', ''),
            'display_price': data.get('displayPrice', ''),
            'display_derivative_price': data.get('displayDerivativePrice', ''),
            'min_price': data.get('minPrice'),
            'max_price': data.get('maxPrice'),
            'price_unit': data.get('priceUnit', ''),
            'currency': data.get('baseCurrencyCode', ''),
            'payment_type': data.get('paymentType', ''),
            'cooling_off_days': data.get('coolingOfDays'),
            'local_guarantor_required': data.get('localGuarantor', False),
        }
    
    def _extract_property_features(self, data: Dict[str, Any]) -> List[str]:
        """Extract property features (different from amenities)"""
        features = []
        property_features = data.get('propertyFeatures', [])
        
        if isinstance(property_features, list):
            for feature in property_features:
                if isinstance(feature, dict):
                    name = feature.get('title') or feature.get('name', '')
                    if name:
                        features.append(name)
                elif isinstance(feature, str):
                    features.append(feature)
        
        return features
    
    def _extract_tags(self, data: Dict[str, Any]) -> List[str]:
        """Extract property tags (marketing highlights)"""
        tags = data.get('tags', [])
        if isinstance(tags, list):
            return [str(t) for t in tags if t]
        return []
    
    def _extract_floor_plans(self, data: Dict[str, Any]) -> List[str]:
        """Extract floor plan URLs"""
        floor_plans = []
        fp_data = data.get('floorPlan', [])
        
        if isinstance(fp_data, list):
            for fp in fp_data:
                if isinstance(fp, str):
                    floor_plans.append(fp)
                elif isinstance(fp, dict):
                    url = fp.get('url') or fp.get('src') or fp.get('image')
                    if url and isinstance(url, str):
                        floor_plans.append(url)
        
        return floor_plans
    
    def _extract_location_details(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract comprehensive location details"""
        coordinates = data.get('coordinates', {})
        
        return {
            'address': data.get('address', ''),
            'city': data.get('city', ''),
            'country': data.get('country', ''),
            'postcode': data.get('postcode', ''),
            'city_slug': data.get('citySlug', ''),
            'country_slug': data.get('countrySlug', ''),
            'latitude': coordinates.get('latitude') if isinstance(coordinates, dict) else None,
            'longitude': coordinates.get('longitude') if isinstance(coordinates, dict) else None,
            'distance_from_city_center': data.get('distanceFromCityCenter'),
        }
    
    def _extract_universities(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract nearby universities"""
        universities = []
        uni_data = data.get('universities', [])
        
        if isinstance(uni_data, list):
            for uni in uni_data:
                if isinstance(uni, dict):
                    universities.append({
                        'name': uni.get('name', ''),
                        'distance': uni.get('distance', ''),
                        'url': uni.get('url', ''),
                    })
                elif isinstance(uni, str):
                    universities.append({'name': uni, 'distance': '', 'url': ''})
        
        return universities
    
    def _extract_intakes(self, data: Dict[str, Any]) -> List[str]:
        """Extract available intake/tenancy periods"""
        intakes = data.get('intakes', [])
        if isinstance(intakes, list):
            return [str(i) for i in intakes if i]
        return []
    
    def _extract_rating(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract rating and review information"""
        return {
            'rating': data.get('rating'),
            'total_rated': data.get('totalRated'),
            'total_rating': data.get('totalRating'),
        }
    
    def _extract_what_we_love(self, data: Dict[str, Any]) -> str:
        """Extract 'What We Love' section"""
        return self._clean_html(data.get('whatWeLove', ''))
    
    def _extract_property_status(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract property status flags"""
        return {
            'is_enabled': data.get('enabled', True),
            'is_sold_out': data.get('isSoldOut', False),
            'is_hot_pick': data.get('isHotPick', False),
            'is_price_drop': data.get('isPriceDrop', False),
            'is_short_term': data.get('isShortTerm', False),
            'is_nominated': data.get('isNominated', False),
            'is_ul_property': data.get('isULProperty', False),
            'current_intake': data.get('currentIntake', False),
            'next_intake': data.get('nextIntake', False),
        }
    
    def _extract_stats(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract visitor and popularity stats"""
        return {
            'visitor_count': data.get('visitorCount'),
            'visitor_count_monthly': data.get('visitorCountMonthly'),
            'wishlist_count': data.get('wishlistCount'),
            'total_beds': data.get('totalBeds'),
        }
    
    def _extract_meta(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract meta/SEO information"""
        meta = data.get('meta', {})
        if isinstance(meta, dict):
            return {
                'meta_title': meta.get('title', ''),
                'meta_description': meta.get('description', ''),
            }
        return {'meta_title': '', 'meta_description': ''}
    
    def _extract_hero_features(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract hero/featured elements"""
        images = self._extract_images(data)
        videos = self._extract_videos(data)
        virtual_tours = self._extract_virtual_tours(data)
        floor_plans = self._extract_floor_plans(data)
        
        return {
            'image_count': len(images),
            'video_count': len(videos),
            'virtual_tour_count': len(virtual_tours),
            'floor_plan_count': len(floor_plans),
            'has_map': bool(data.get('coordinates') or data.get('location')),
            'has_floor_plan': len(floor_plans) > 0,
            'has_video': len(videos) > 0,
            'has_virtual_tour': len(virtual_tours) > 0,
        }
    
    def json_to_markdown(self, data: Dict[str, Any]) -> str:
        """
        Convert property data to markdown format
        Compatible with existing analysis pipeline
        
        Args:
            data: Property details dict
            
        Returns:
            Markdown formatted string
        """
        lines = []
        
        # Header
        property_name = data.get('name', 'Unknown Property')
        lines.append(f"# {property_name}")
        lines.append("")
        
        # Tags (marketing highlights)
        tags = self._extract_tags(data)
        if tags:
            lines.append(f"**Tags:** {' | '.join(tags)}")
            lines.append("")
        
        # Basic info
        lines.append("## Property Information")
        if data.get('description'):
            lines.append(f"**Description:** {self._clean_html(data['description'])[:1000]}...")
        
        # What We Love
        what_we_love = self._extract_what_we_love(data)
        if what_we_love:
            lines.append(f"**What We Love:** {what_we_love[:500]}...")
        lines.append("")
        
        # Location
        location = self._extract_location_details(data)
        lines.append("## Location")
        lines.append(f"**Address:** {location.get('address', 'N/A')}")
        lines.append(f"**City:** {location.get('city', 'N/A')}, {location.get('country', 'N/A')}")
        lines.append(f"**Postcode:** {location.get('postcode', 'N/A')}")
        if location.get('distance_from_city_center'):
            lines.append(f"**Distance from City Center:** {location['distance_from_city_center']} km")
        if location.get('latitude') and location.get('longitude'):
            lines.append(f"**Coordinates:** {location['latitude']}, {location['longitude']}")
        lines.append("")
        
        # Pricing
        payment = self._extract_payment_details(data)
        lines.append("## Pricing")
        lines.append(f"**Starting Price:** {payment.get('display_price', 'N/A')}")
        if payment.get('display_derivative_price'):
            lines.append(f"**Monthly Equivalent:** {payment['display_derivative_price']}")
        if payment.get('min_price') and payment.get('max_price'):
            lines.append(f"**Price Range:** {payment['currency']}{payment['min_price']} - {payment['currency']}{payment['max_price']} {payment.get('price_unit', '')}")
        lines.append("")
        
        # Room Types
        room_types = self._extract_room_types(data)
        if room_types:
            lines.append("## Room Types")
            for room in room_types:
                lines.append(f"### {room['name']}")
                if room.get('category'):
                    lines.append(f"**Category:** {room['category']}")
                if room.get('area'):
                    lines.append(f"**Size:** {room['area']}")
                if room.get('description'):
                    lines.append(f"**Description:** {room['description'][:300]}...")
                if room.get('pricing'):
                    lines.append("**Pricing:**")
                    for price in room['pricing']:
                        lines.append(f"- {price.get('tenancy', 'N/A')}: {price.get('price', 'N/A')} (Check-in: {price.get('check_in', 'N/A')})")
                if room.get('amenities'):
                    lines.append(f"**Room Amenities:** {', '.join(room['amenities'])}")
                lines.append(f"**Media:** {len(room.get('images', []))} images, {len(room.get('videos', []))} videos")
                lines.append("")
        
        # Amenities
        amenities = self._extract_amenities(data)
        if any(amenities.values()):
            lines.append("## Amenities & Features")
            if amenities.get('property_amenities'):
                lines.append(f"**Property Amenities ({len(amenities['property_amenities'])}):** {', '.join(amenities['property_amenities'])}")
            if amenities.get('rent_includes'):
                lines.append(f"**Rent Includes ({len(amenities['rent_includes'])}):** {', '.join(amenities['rent_includes'])}")
            if amenities.get('safety_security'):
                lines.append(f"**Safety & Security ({len(amenities['safety_security'])}):** {', '.join(amenities['safety_security'])}")
            lines.append("")
        
        # Property Features
        features = self._extract_property_features(data)
        if features:
            lines.append(f"**All Property Features ({len(features)}):** {', '.join(features)}")
            lines.append("")
        
        # Payment & Booking
        lines.append("## Payment & Booking")
        if payment.get('booking_procedure'):
            lines.append(f"**Booking Procedure:** {payment['booking_procedure']}")
        if payment.get('payment_type'):
            lines.append(f"**Payment Type:** {payment['payment_type']}")
        if payment.get('cooling_off_days'):
            lines.append(f"**Cooling Off Period:** {payment['cooling_off_days']} days")
        if payment.get('local_guarantor_required') is not None:
            lines.append(f"**Local Guarantor Required:** {'Yes' if payment['local_guarantor_required'] else 'No'}")
        lines.append("")
        
        # Cancellation Policy
        if payment.get('cancellation_policy'):
            lines.append("## Cancellation Policy")
            lines.append(payment['cancellation_policy'])
            lines.append("")
        
        # Intakes
        intakes = self._extract_intakes(data)
        if intakes:
            lines.append(f"## Available Intakes")
            lines.append(f"**Tenancy Periods:** {', '.join(intakes)}")
            lines.append("")
        
        # Offers
        offers = self._extract_offers(data)
        if offers:
            lines.append("## Special Offers")
            for offer in offers:
                title = offer.get('title', 'Offer')
                desc = offer.get('description', '')
                lines.append(f"- **{title}**: {desc}")
            lines.append("")
        
        # Rating
        rating = self._extract_rating(data)
        if rating.get('rating'):
            lines.append("## Rating")
            lines.append(f"**Rating:** {rating['rating']}/5")
            if rating.get('total_rated'):
                lines.append(f"**Total Reviews:** {rating['total_rated']}")
            lines.append("")
        
        # Media summary
        hero = self._extract_hero_features(data)
        lines.append("## Media Summary")
        lines.append(f"- **Images:** {hero['image_count']}")
        lines.append(f"- **Videos:** {hero['video_count']}")
        lines.append(f"- **Virtual Tours:** {hero['virtual_tour_count']}")
        lines.append(f"- **Floor Plans:** {hero['floor_plan_count']}")
        lines.append(f"- **Has Map:** {'Yes' if hero.get('has_map') else 'No'}")
        lines.append("")
        
        # Stats
        stats = self._extract_stats(data)
        if any(v for v in stats.values() if v):
            lines.append("## Property Stats")
            if stats.get('visitor_count'):
                lines.append(f"**Total Visitors:** {stats['visitor_count']}")
            if stats.get('visitor_count_monthly'):
                lines.append(f"**Monthly Visitors:** {stats['visitor_count_monthly']}")
            if stats.get('wishlist_count'):
                lines.append(f"**Wishlisted:** {stats['wishlist_count']} times")
            if stats.get('total_beds'):
                lines.append(f"**Total Beds:** {stats['total_beds']}")
            lines.append("")
        
        return "\n".join(lines)
    
    def scrape_url(self, url: str) -> Dict[str, Any]:
        """
        Scrape University Living property page
        
        Args:
            url: University Living property URL
            
        Returns:
            Dict with scraped data in standard format
        """
        self.logger.info(f"Scraping URL: {url}")
        
        try:
            # Fetch HTML
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            html = response.text
            
            self.logger.info(f"Fetched {len(html)} bytes of HTML")
            
            # Extract __NEXT_DATA__
            next_data = self._extract_next_data(html)
            self.logger.info("Successfully extracted __NEXT_DATA__")
            
            # Get property details
            property_data = self._get_property_details(next_data)
            
            # Extract ALL structured data
            property_name = property_data.get('name', 'Unknown Property')
            description = self._clean_html(property_data.get('description', ''))
            
            # Media
            images = self._extract_images(property_data)
            videos = self._extract_videos(property_data)
            virtual_tours = self._extract_virtual_tours(property_data)
            floor_plans = self._extract_floor_plans(property_data)
            
            # Property details
            room_types = self._extract_room_types(property_data)
            amenities = self._extract_amenities(property_data)
            property_features = self._extract_property_features(property_data)
            tags = self._extract_tags(property_data)
            what_we_love = self._extract_what_we_love(property_data)
            
            # Business info
            offers = self._extract_offers(property_data)
            payment_details = self._extract_payment_details(property_data)
            intakes = self._extract_intakes(property_data)
            
            # Location
            location_details = self._extract_location_details(property_data)
            universities = self._extract_universities(property_data)
            
            # Metadata
            hero_features = self._extract_hero_features(property_data)
            rating = self._extract_rating(property_data)
            property_status = self._extract_property_status(property_data)
            stats = self._extract_stats(property_data)
            meta = self._extract_meta(property_data)
            
            # Generate markdown
            markdown = self.json_to_markdown(property_data)
            
            # Extract links from page
            links = re.findall(r'href=["\']([^"\']+)["\']', html)
            unique_links = list(set(links))[:100]  # Limit to 100 links
            
            self.logger.info(f"✅ Successfully scraped: {property_name}")
            self.logger.info(f"   Images: {len(images)}, Videos: {len(videos)}, Floor Plans: {len(floor_plans)}")
            self.logger.info(f"   Room Types: {len(room_types)}, Amenities: {len(amenities.get('property_amenities', []))}")
            self.logger.info(f"   Features: {len(property_features)}, Tags: {len(tags)}")
            
            return {
                'success': True,
                'url': url,
                'markdown': markdown,
                'html': '',  # Not storing raw HTML
                'metadata': {
                    # Basic info
                    'title': property_name,
                    'description': description,
                    'what_we_love': what_we_love,
                    
                    # Media
                    'images': images,
                    'videos': videos,
                    'virtual_tours': virtual_tours,
                    'floor_plans': floor_plans,
                    
                    # Property details
                    'room_types': room_types,
                    'amenities': amenities,
                    'property_features': property_features,
                    'tags': tags,
                    
                    # Business info
                    'offers': offers,
                    'payment_details': payment_details,
                    'intakes': intakes,
                    
                    # Location
                    'location_details': location_details,
                    'universities': universities,
                    
                    # Hero & features
                    'hero_features': hero_features,
                    
                    # Reviews & rating
                    'rating': rating,
                    
                    # Status & stats
                    'property_status': property_status,
                    'stats': stats,
                    
                    # SEO
                    'meta': meta,
                    
                    # Links
                    'links': unique_links,
                    'source_url': url,
                    
                    # Legacy fields (for compatibility)
                    'nearby_properties': [],
                },
                'scraper': 'universityliving_html',
                'raw_json': property_data  # Store raw JSON for detailed comparison
            }
            
        except requests.RequestException as e:
            self.logger.error(f"❌ HTTP request failed: {e}")
            return {
                'success': False,
                'url': url,
                'error': str(e),
                'error_type': 'RequestError',
                'scraper': 'universityliving_html'
            }
        except ValueError as e:
            self.logger.error(f"❌ Data extraction failed: {e}")
            return {
                'success': False,
                'url': url,
                'error': str(e),
                'error_type': 'ExtractionError',
                'scraper': 'universityliving_html'
            }
        except Exception as e:
            self.logger.error(f"❌ Scraping failed: {e}")
            return {
                'success': False,
                'url': url,
                'error': str(e),
                'error_type': type(e).__name__,
                'scraper': 'universityliving_html'
            }


if __name__ == "__main__":
    # Test scraper
    scraper = UniversityLivingHTMLScraper()
    
    test_urls = [
        "https://www.universityliving.com/united-kingdom/manchester/property/house-of-social",
        "https://www.universityliving.com/united-kingdom/manchester/property/uninist-flexi-stays-01-manchester"
    ]
    
    for url in test_urls:
        print(f"\n{'='*60}")
        print(f"Testing: {url}")
        print('='*60)
        
        result = scraper.scrape_url(url)
        
        if result['success']:
            print(f"✅ Success! Property: {result['metadata']['title']}")
            print(f"   Markdown length: {len(result['markdown'])} chars")
            print(f"   Images: {len(result['metadata']['images'])}")
            print(f"   Videos: {len(result['metadata']['videos'])}")
            print(f"   Room Types: {len(result['metadata']['room_types'])}")
            print(f"   Amenities: {len(result['metadata']['amenities'].get('property_amenities', []))}")
        else:
            print(f"❌ Failed: {result.get('error')}")
            print(f"   Error type: {result.get('error_type')}")

