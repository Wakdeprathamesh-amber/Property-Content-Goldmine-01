"""
Platform Discovery Tool
Analyzes competitor platforms to assess scraping feasibility
Checks for structured data sources, API endpoints, and scraping difficulty
"""

import json
import re
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse
import requests
from src.utils.logger import setup_logger

logger = setup_logger("PlatformDiscovery")


class PlatformDiscovery:
    """Discover and analyze competitor platforms for scraping feasibility"""
    
    PLATFORMS = {
        'casita': {
            'base_url': 'https://www.casita.com',
            'name': 'Casita',
            'sample_property_pattern': 'https://www.casita.com/property/'
        },
        'universityliving': {
            'base_url': 'https://www.universityliving.com',
            'name': 'University Living',
            'sample_property_pattern': 'https://www.universityliving.com/property/'
        },
        'uniacco': {
            'base_url': 'https://uniacco.com',
            'name': 'UniAcco',
            'sample_property_pattern': 'https://uniacco.com/property/'
        },
        'uhomes': {
            'base_url': 'https://en.uhomes.com',
            'name': 'UHomes',
            'sample_property_pattern': 'https://en.uhomes.com/uk/'
        },
        'apartments': {
            'base_url': 'https://www.apartments.com',
            'name': 'Apartments.com',
            'sample_property_pattern': 'https://www.apartments.com/'
        },
        'student': {
            'base_url': 'https://www.student.com',
            'name': 'Student.com',
            'sample_property_pattern': 'https://www.student.com/'
        },
        'studentcrowd': {
            'base_url': 'http://studentcrowd.com',
            'name': 'StudentCrowd',
            'sample_property_pattern': 'http://studentcrowd.com/'
        },
        'accommodationforstudents': {
            'base_url': 'https://www.accommodationforstudents.com',
            'name': 'Accommodation for Students',
            'sample_property_pattern': 'https://www.accommodationforstudents.com/'
        }
    }
    
    # Common JavaScript state variables to check
    JS_STATE_VARIABLES = [
        '__NUXT__',           # Nuxt.js (UHomes)
        '__NEXT_DATA__',       # Next.js (UniAcco likely)
        '__INITIAL_STATE__',   # React apps
        '__APOLLO_STATE__',    # Apollo GraphQL
        '__REDUX_STATE__',     # Redux apps
        '__REACT_QUERY_STATE__',  # React Query
        '__RELAY_STATE__',     # Relay
        'window.__APP__',      # Generic app state
        'window.__DATA__',     # Generic data
        'window.__PROPS__',    # Server-side props
    ]
    
    def __init__(self):
        self.logger = logger
    
    def detect_platform(self, url: str) -> Optional[str]:
        """Detect platform from URL"""
        url_lower = url.lower()
        
        for platform_id, platform_info in self.PLATFORMS.items():
            base_url = platform_info['base_url'].lower()
            if base_url in url_lower:
                return platform_id
        
        return None
    
    def analyze_html_structure(self, html: str) -> Dict[str, Any]:
        """Analyze HTML structure for scraping hints"""
        analysis = {
            'has_react': False,
            'has_vue': False,
            'has_angular': False,
            'has_nextjs': False,
            'has_nuxt': False,
            'has_graphql': False,
            'has_api_calls': False,
            'data_attributes': [],
            'structured_data': []
        }
        
        html_lower = html.lower()
        
        # Check for framework indicators
        if 'react' in html_lower or 'react-dom' in html_lower:
            analysis['has_react'] = True
        
        if 'vue' in html_lower or 'nuxt' in html_lower:
            analysis['has_vue'] = True
            analysis['has_nuxt'] = 'nuxt' in html_lower
        
        if 'angular' in html_lower:
            analysis['has_angular'] = True
        
        if 'next.js' in html_lower or '__next' in html_lower:
            analysis['has_nextjs'] = True
        
        if 'graphql' in html_lower or 'apollo' in html_lower:
            analysis['has_graphql'] = True
        
        # Check for data attributes (common in React/Vue apps)
        data_attr_pattern = r'data-[a-z-]+="[^"]*"'
        data_attrs = re.findall(data_attr_pattern, html)
        analysis['data_attributes'] = list(set(data_attrs[:10]))  # First 10 unique
        
        # Check for JSON-LD structured data
        json_ld_pattern = r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>'
        json_ld_matches = re.findall(json_ld_pattern, html, re.DOTALL)
        analysis['structured_data'] = json_ld_matches[:5]  # First 5
        
        return analysis
    
    def check_js_state_variables(self, html: str) -> Dict[str, bool]:
        """Check for common JavaScript state variables in HTML"""
        found_variables = {}
        
        for var_name in self.JS_STATE_VARIABLES:
            # Check for window.__VAR__ pattern
            pattern = rf'window\.{re.escape(var_name)}'
            found_variables[var_name] = bool(re.search(pattern, html, re.IGNORECASE))
        
        return found_variables
    
    def analyze_property_page(self, url: str, use_browser: bool = False) -> Dict[str, Any]:
        """
        Analyze a property page to assess scraping feasibility
        
        Args:
            url: Property page URL
            use_browser: Use browser automation (Selenium/Playwright) for JS-heavy pages
            
        Returns:
            Analysis dictionary with feasibility metrics
        """
        platform_id = self.detect_platform(url)
        if not platform_id:
            return {'error': f'Unknown platform for URL: {url}'}
        
        platform_info = self.PLATFORMS[platform_id]
        
        analysis = {
            'platform': platform_id,
            'platform_name': platform_info['name'],
            'url': url,
            'scraping_feasibility': {
                'score': 0,  # 0-100
                'difficulty': 'unknown',  # easy, medium, hard, very_hard
                'accuracy_potential': 0,  # 0-100
                'data_source': 'unknown',  # api, js_state, dom, hybrid
                'recommended_method': 'unknown'
            },
            'data_sources': {
                'has_api': False,
                'has_js_state': False,
                'js_state_variables': {},
                'has_structured_html': False,
                'requires_browser': False
            },
            'technical_details': {
                'framework': 'unknown',
                'html_structure': {},
                'anti_scraping': {
                    'has_cloudflare': False,
                    'has_captcha': False,
                    'has_rate_limiting': False
                }
            },
            'recommendations': []
        }
        
        try:
            # Try simple HTTP request first
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=30, allow_redirects=True)
            html = response.text
            
            # Check for Cloudflare protection
            if 'cloudflare' in response.headers.get('server', '').lower():
                analysis['technical_details']['anti_scraping']['has_cloudflare'] = True
                analysis['data_sources']['requires_browser'] = True
            
            # Check for CAPTCHA
            if 'captcha' in html.lower() or 'recaptcha' in html.lower():
                analysis['technical_details']['anti_scraping']['has_captcha'] = True
            
            # Analyze HTML structure
            html_analysis = self.analyze_html_structure(html)
            analysis['technical_details']['html_structure'] = html_analysis
            
            # Detect framework
            if html_analysis['has_nuxt']:
                analysis['technical_details']['framework'] = 'Nuxt.js'
            elif html_analysis['has_nextjs']:
                analysis['technical_details']['framework'] = 'Next.js'
            elif html_analysis['has_react']:
                analysis['technical_details']['framework'] = 'React'
            elif html_analysis['has_vue']:
                analysis['technical_details']['framework'] = 'Vue.js'
            
            # Check for JavaScript state variables
            js_state_vars = self.check_js_state_variables(html)
            analysis['data_sources']['js_state_variables'] = js_state_vars
            
            # Check if any JS state variables found
            if any(js_state_vars.values()):
                analysis['data_sources']['has_js_state'] = True
                found_vars = [var for var, found in js_state_vars.items() if found]
                analysis['scraping_feasibility']['data_source'] = 'js_state'
                analysis['scraping_feasibility']['recommended_method'] = f'Extract from {found_vars[0]}'
            
            # Check for API endpoints in HTML (common patterns)
            api_patterns = [
                r'["\'](/api/[^"\']+)["\']',
                r'["\'](/graphql[^"\']*)["\']',
                r'["\'](https?://[^"\']*api[^"\']*)["\']',
            ]
            
            api_endpoints = []
            for pattern in api_patterns:
                matches = re.findall(pattern, html)
                api_endpoints.extend(matches[:5])  # First 5 matches
            
            if api_endpoints:
                analysis['data_sources']['has_api'] = True
                analysis['data_sources']['api_endpoints'] = list(set(api_endpoints))[:10]
            
            # Calculate feasibility score
            score = self._calculate_feasibility_score(analysis)
            analysis['scraping_feasibility']['score'] = score
            analysis['scraping_feasibility']['difficulty'] = self._get_difficulty_level(score)
            analysis['scraping_feasibility']['accuracy_potential'] = self._estimate_accuracy(analysis)
            
            # Generate recommendations
            analysis['recommendations'] = self._generate_recommendations(analysis)
            
            # If requires browser, note it
            if html_analysis['has_react'] or html_analysis['has_vue'] or html_analysis['has_nextjs']:
                if not analysis['data_sources']['has_js_state']:
                    analysis['data_sources']['requires_browser'] = True
            
        except requests.exceptions.RequestException as e:
            analysis['error'] = f'Failed to fetch page: {str(e)}'
            analysis['data_sources']['requires_browser'] = True
            analysis['scraping_feasibility']['difficulty'] = 'hard'
        
        return analysis
    
    def _calculate_feasibility_score(self, analysis: Dict[str, Any]) -> int:
        """Calculate scraping feasibility score (0-100)"""
        score = 0
        
        # JS state variables found (+40 points)
        if analysis['data_sources']['has_js_state']:
            score += 40
        
        # API endpoints found (+30 points)
        if analysis['data_sources'].get('has_api', False):
            score += 30
        
        # Structured HTML/data attributes (+20 points)
        html_struct = analysis['technical_details']['html_structure']
        if html_struct.get('data_attributes') or html_struct.get('structured_data'):
            score += 20
        
        # Framework detection (+10 points if known)
        if analysis['technical_details']['framework'] != 'unknown':
            score += 10
        
        # Anti-scraping penalties
        anti_scraping = analysis['technical_details']['anti_scraping']
        if anti_scraping['has_cloudflare']:
            score -= 20
        if anti_scraping['has_captcha']:
            score -= 30
        if anti_scraping['has_rate_limiting']:
            score -= 10
        
        # Browser requirement penalty
        if analysis['data_sources']['requires_browser']:
            score -= 10
        
        return max(0, min(100, score))
    
    def _get_difficulty_level(self, score: int) -> str:
        """Convert score to difficulty level"""
        if score >= 80:
            return 'easy'
        elif score >= 60:
            return 'medium'
        elif score >= 40:
            return 'hard'
        else:
            return 'very_hard'
    
    def _estimate_accuracy(self, analysis: Dict[str, Any]) -> int:
        """Estimate potential accuracy (0-100)"""
        accuracy = 50  # Base accuracy
        
        # JS state variables = high accuracy
        if analysis['data_sources']['has_js_state']:
            accuracy = 85
        
        # API endpoints = very high accuracy
        if analysis['data_sources'].get('has_api'):
            accuracy = 90
        
        # Structured HTML = medium accuracy
        html_struct = analysis['technical_details']['html_structure']
        if html_struct.get('data_attributes') or html_struct.get('structured_data'):
            accuracy = max(accuracy, 70)
        
        # Anti-scraping reduces accuracy
        anti_scraping = analysis['technical_details']['anti_scraping']
        if anti_scraping['has_cloudflare']:
            accuracy -= 10
        if anti_scraping['has_captcha']:
            accuracy -= 15
        
        return max(0, min(100, accuracy))
    
    def _generate_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        platform_name = analysis['platform_name']
        feasibility = analysis['scraping_feasibility']
        
        if feasibility['data_source'] == 'js_state':
            js_vars = [var for var, found in analysis['data_sources']['js_state_variables'].items() if found]
            recommendations.append(
                f"✅ {platform_name} has structured JS data ({js_vars[0]}). "
                f"Use browser automation to extract (similar to UHomes). "
                f"Estimated accuracy: {feasibility['accuracy_potential']}%"
            )
        
        if analysis['data_sources'].get('has_api'):
            recommendations.append(
                f"✅ {platform_name} has API endpoints. "
                f"Consider reverse engineering API calls for higher accuracy."
            )
        
        if analysis['technical_details']['anti_scraping']['has_cloudflare']:
            recommendations.append(
                f"⚠️ {platform_name} uses Cloudflare protection. "
                f"Requires browser automation with stealth techniques."
            )
        
        if analysis['technical_details']['anti_scraping']['has_captcha']:
            recommendations.append(
                f"⚠️ {platform_name} has CAPTCHA protection. "
                f"May require CAPTCHA solving service or manual intervention."
            )
        
        if feasibility['difficulty'] == 'very_hard':
            recommendations.append(
                f"❌ {platform_name} is very difficult to scrape. "
                f"Consider using a scraping API service (ScrapingBee, ZenRows)."
            )
        
        if not recommendations:
            recommendations.append(
                f"ℹ️ {platform_name} requires further investigation. "
                f"Check Network tab in browser DevTools for API calls."
            )
        
        return recommendations
    
    def analyze_all_platforms(self, sample_urls: Dict[str, str]) -> Dict[str, Dict[str, Any]]:
        """
        Analyze all platforms from sample URLs
        
        Args:
            sample_urls: Dictionary mapping platform_id to sample property URL
            
        Returns:
            Dictionary of analysis results for each platform
        """
        results = {}
        
        for platform_id, url in sample_urls.items():
            self.logger.info(f"\n{'='*60}")
            self.logger.info(f"Analyzing {self.PLATFORMS[platform_id]['name']}")
            self.logger.info(f"URL: {url}")
            self.logger.info(f"{'='*60}")
            
            try:
                analysis = self.analyze_property_page(url)
                results[platform_id] = analysis
                
                # Log summary
                feasibility = analysis['scraping_feasibility']
                self.logger.info(f"\n📊 Summary:")
                self.logger.info(f"  Difficulty: {feasibility['difficulty']}")
                self.logger.info(f"  Score: {feasibility['score']}/100")
                self.logger.info(f"  Accuracy Potential: {feasibility['accuracy_potential']}%")
                self.logger.info(f"  Data Source: {feasibility['data_source']}")
                self.logger.info(f"  Recommended Method: {feasibility['recommended_method']}")
                
                if analysis.get('recommendations'):
                    self.logger.info(f"\n💡 Recommendations:")
                    for rec in analysis['recommendations']:
                        self.logger.info(f"  {rec}")
                
            except Exception as e:
                self.logger.error(f"Error analyzing {platform_id}: {e}")
                results[platform_id] = {'error': str(e)}
        
        return results
    
    def generate_priority_report(self, analyses: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Generate priority order and implementation plan"""
        
        # Sort by feasibility score (highest first)
        sorted_platforms = sorted(
            analyses.items(),
            key=lambda x: x[1].get('scraping_feasibility', {}).get('score', 0),
            reverse=True
        )
        
        report = {
            'priority_order': [],
            'implementation_plan': {},
            'summary': {
                'total_platforms': len(analyses),
                'easy': 0,
                'medium': 0,
                'hard': 0,
                'very_hard': 0
            }
        }
        
        for platform_id, analysis in sorted_platforms:
            if 'error' in analysis:
                continue
            
            platform_name = analysis['platform_name']
            feasibility = analysis['scraping_feasibility']
            difficulty = feasibility['difficulty']
            
            # Update summary counts
            report['summary'][difficulty] = report['summary'].get(difficulty, 0) + 1
            
            priority_item = {
                'platform': platform_id,
                'platform_name': platform_name,
                'rank': len(report['priority_order']) + 1,
                'score': feasibility['score'],
                'difficulty': difficulty,
                'accuracy_potential': feasibility['accuracy_potential'],
                'data_source': feasibility['data_source'],
                'recommended_method': feasibility['recommended_method'],
                'estimated_effort': self._estimate_effort(difficulty),
                'recommendations': analysis.get('recommendations', [])
            }
            
            report['priority_order'].append(priority_item)
            
            # Generate implementation plan
            report['implementation_plan'][platform_id] = {
                'phase': self._get_phase(priority_item['rank']),
                'estimated_weeks': priority_item['estimated_effort'],
                'steps': self._generate_implementation_steps(analysis)
            }
        
        return report
    
    def _estimate_effort(self, difficulty: str) -> int:
        """Estimate effort in weeks"""
        effort_map = {
            'easy': 1,
            'medium': 2,
            'hard': 3,
            'very_hard': 4
        }
        return effort_map.get(difficulty, 3)
    
    def _get_phase(self, rank: int) -> str:
        """Get implementation phase based on rank"""
        if rank <= 2:
            return 'Phase 1 (High Priority)'
        elif rank <= 4:
            return 'Phase 2 (Medium Priority)'
        else:
            return 'Phase 3 (Low Priority)'
    
    def _generate_implementation_steps(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate implementation steps for a platform"""
        steps = []
        platform_name = analysis['platform_name']
        feasibility = analysis['scraping_feasibility']
        
        steps.append(f"1. Discovery: Analyze {platform_name} property pages")
        
        if feasibility['data_source'] == 'js_state':
            js_vars = [var for var, found in analysis['data_sources']['js_state_variables'].items() if found]
            steps.append(f"2. Create scraper to extract {js_vars[0]} data (similar to UHomes)")
        elif feasibility['data_source'] == 'api':
            steps.append("2. Reverse engineer API endpoints from Network tab")
            steps.append("3. Create API scraper (similar to Amber)")
        else:
            steps.append("2. Create browser automation scraper (Selenium/Playwright)")
            steps.append("3. Implement DOM parsing logic")
        
        steps.append("4. Create platform-specific extractor")
        steps.append("5. Test with 5-10 sample properties")
        steps.append("6. Validate accuracy and completeness")
        steps.append("7. Integrate into pipeline")
        
        return steps


if __name__ == "__main__":
    discovery = PlatformDiscovery()
    
    # Sample property URLs (user should provide actual URLs)
    sample_urls = {
        'uhomes': 'https://en.uhomes.com/uk/aberdeen/detail-apartments-530876',
        # Add more sample URLs here
    }
    
    print("\n" + "="*60)
    print("PLATFORM DISCOVERY TOOL")
    print("="*60)
    print("\nThis tool analyzes competitor platforms to assess scraping feasibility.")
    print("Provide sample property URLs for each platform to analyze.\n")
    
    # Analyze platforms
    if sample_urls:
        analyses = discovery.analyze_all_platforms(sample_urls)
        
        # Generate priority report
        report = discovery.generate_priority_report(analyses)
        
        # Print report
        print("\n" + "="*60)
        print("PRIORITY REPORT")
        print("="*60)
        
        print(f"\n📊 Summary:")
        print(f"  Total Platforms: {report['summary']['total_platforms']}")
        print(f"  Easy: {report['summary']['easy']}")
        print(f"  Medium: {report['summary']['medium']}")
        print(f"  Hard: {report['summary']['hard']}")
        print(f"  Very Hard: {report['summary']['very_hard']}")
        
        print(f"\n🎯 Priority Order:")
        for item in report['priority_order']:
            print(f"\n  {item['rank']}. {item['platform_name']} ({item['platform']})")
            print(f"     Score: {item['score']}/100")
            print(f"     Difficulty: {item['difficulty']}")
            print(f"     Accuracy Potential: {item['accuracy_potential']}%")
            print(f"     Estimated Effort: {item['estimated_effort']} weeks")
            print(f"     Phase: {report['implementation_plan'][item['platform']]['phase']}")
    else:
        print("No sample URLs provided. Please add sample property URLs to analyze.")

