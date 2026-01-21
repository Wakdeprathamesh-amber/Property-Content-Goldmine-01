#!/usr/bin/env python3
"""
Competitor Platform Analysis Tool
Analyzes property pages to assess scraping feasibility

Usage:
    python3 analyze_competitors.py <property_url>
    python3 analyze_competitors.py --all  # Analyze all platforms from config
"""

import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.scrapers.platform_discovery import PlatformDiscovery
from src.utils.logger import setup_logger

logger = setup_logger("CompetitorAnalysis")


def analyze_single_url(url: str) -> Dict[str, Any]:
    """Analyze a single property URL"""
    discovery = PlatformDiscovery()
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Analyzing: {url}")
    logger.info(f"{'='*60}\n")
    
    analysis = discovery.analyze_property_page(url)
    
    if 'error' in analysis:
        logger.error(f"❌ Error: {analysis['error']}")
        return analysis
    
    # Print results
    platform_name = analysis['platform_name']
    feasibility = analysis['scraping_feasibility']
    
    print(f"\n📊 Analysis Results for {platform_name}")
    print(f"{'='*60}")
    print(f"\n✅ Feasibility Score: {feasibility['score']}/100")
    print(f"📈 Difficulty: {feasibility['difficulty'].upper()}")
    print(f"🎯 Accuracy Potential: {feasibility['accuracy_potential']}%")
    print(f"📦 Data Source: {feasibility['data_source']}")
    print(f"🔧 Recommended Method: {feasibility['recommended_method']}")
    
    # Data sources
    print(f"\n📡 Data Sources Found:")
    data_sources = analysis['data_sources']
    if data_sources.get('has_js_state'):
        js_vars = [var for var, found in data_sources['js_state_variables'].items() if found]
        print(f"  ✅ JavaScript State: {', '.join(js_vars)}")
    if data_sources.get('has_api'):
        print(f"  ✅ API Endpoints: Found")
        if 'api_endpoints' in data_sources:
            print(f"     Sample endpoints: {data_sources['api_endpoints'][:3]}")
    if data_sources.get('requires_browser'):
        print(f"  ⚠️  Requires Browser Automation")
    
    # Technical details
    print(f"\n🔍 Technical Details:")
    tech = analysis['technical_details']
    print(f"  Framework: {tech.get('framework', 'Unknown')}")
    
    anti_scraping = tech.get('anti_scraping', {})
    if any(anti_scraping.values()):
        print(f"  ⚠️  Anti-Scraping Measures:")
        if anti_scraping.get('has_cloudflare'):
            print(f"     - Cloudflare Protection")
        if anti_scraping.get('has_captcha'):
            print(f"     - CAPTCHA Protection")
        if anti_scraping.get('has_rate_limiting'):
            print(f"     - Rate Limiting")
    
    # Recommendations
    if analysis.get('recommendations'):
        print(f"\n💡 Recommendations:")
        for i, rec in enumerate(analysis['recommendations'], 1):
            print(f"  {i}. {rec}")
    
    # Save to file
    output_file = f"analysis_{analysis['platform']}.json"
    with open(output_file, 'w') as f:
        json.dump(analysis, f, indent=2)
    print(f"\n💾 Full analysis saved to: {output_file}")
    
    return analysis


def analyze_multiple_urls(urls: Dict[str, str]) -> Dict[str, Dict[str, Any]]:
    """Analyze multiple property URLs"""
    discovery = PlatformDiscovery()
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Analyzing {len(urls)} Platforms")
    logger.info(f"{'='*60}\n")
    
    analyses = discovery.analyze_all_platforms(urls)
    
    # Generate priority report
    report = discovery.generate_priority_report(analyses)
    
    # Print priority report
    print(f"\n{'='*60}")
    print("PRIORITY REPORT")
    print(f"{'='*60}\n")
    
    print(f"📊 Summary:")
    summary = report['summary']
    print(f"  Total Platforms: {summary['total_platforms']}")
    print(f"  ✅ Easy: {summary.get('easy', 0)}")
    print(f"  ⚠️  Medium: {summary.get('medium', 0)}")
    print(f"  ❌ Hard: {summary.get('hard', 0)}")
    print(f"  🚫 Very Hard: {summary.get('very_hard', 0)}")
    
    print(f"\n🎯 Priority Order:")
    print(f"{'='*60}")
    
    for item in report['priority_order']:
        print(f"\n{item['rank']}. {item['platform_name']} ({item['platform']})")
        print(f"   Score: {item['score']}/100 | Difficulty: {item['difficulty']}")
        print(f"   Accuracy Potential: {item['accuracy_potential']}%")
        print(f"   Estimated Effort: {item['estimated_effort']} weeks")
        print(f"   Phase: {report['implementation_plan'][item['platform']]['phase']}")
        print(f"   Data Source: {item['data_source']}")
        
        if item.get('recommendations'):
            print(f"   💡 {item['recommendations'][0]}")
    
    # Save report
    report_file = "competitor_priority_report.json"
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"\n💾 Priority report saved to: {report_file}")
    
    return analyses, report


def main():
    parser = argparse.ArgumentParser(
        description='Analyze competitor platforms for scraping feasibility'
    )
    parser.add_argument(
        'url',
        nargs='?',
        help='Property URL to analyze'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Analyze all platforms from sample URLs'
    )
    parser.add_argument(
        '--config',
        type=str,
        help='JSON file with platform URLs to analyze'
    )
    
    args = parser.parse_args()
    
    if args.all:
        # Default sample URLs (user should update these)
        sample_urls = {
            'uhomes': 'https://en.uhomes.com/uk/aberdeen/detail-apartments-530876',
            # Add more sample URLs here
        }
        
        print("⚠️  Using default sample URLs. Update script with actual property URLs.")
        print("Sample URLs needed for:")
        print("  - UniAcco")
        print("  - University Living")
        print("  - Casita")
        print("  - Student.com")
        print("  - Apartments.com")
        print("  - StudentCrowd")
        print("  - Accommodation for Students")
        
        if len(sample_urls) < 2:
            print("\n❌ Not enough sample URLs. Please provide at least 2 URLs.")
            print("\nUsage:")
            print("  python3 analyze_competitors.py <property_url>")
            print("  python3 analyze_competitors.py --config urls.json")
            return
        
        analyze_multiple_urls(sample_urls)
    
    elif args.config:
        # Load URLs from config file
        with open(args.config, 'r') as f:
            config = json.load(f)
        
        if 'urls' in config:
            analyze_multiple_urls(config['urls'])
        else:
            print("❌ Config file must contain 'urls' key with platform URLs")
    
    elif args.url:
        # Analyze single URL
        analyze_single_url(args.url)
    
    else:
        parser.print_help()
        print("\n💡 Examples:")
        print("  python3 analyze_competitors.py https://uniacco.com/property/123")
        print("  python3 analyze_competitors.py --all")
        print("  python3 analyze_competitors.py --config urls.json")


if __name__ == "__main__":
    main()

