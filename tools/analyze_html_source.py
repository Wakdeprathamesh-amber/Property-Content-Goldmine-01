#!/usr/bin/env python3
"""
HTML Source Analyzer for University Living
Analyzes HTML source for embedded data structures like __NEXT_DATA__, __NUXT__, etc.
"""

import re
import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional


class HTMLSourceAnalyzer:
    """Analyzes HTML source for embedded data structures."""
    
    def __init__(self):
        self.findings = {
            'next_data': None,
            'nuxt_data': None,
            'initial_state': None,
            'embedded_json': [],
            'api_endpoints': [],
            'json_ld': [],
            'script_tags': []
        }
    
    def analyze_html(self, html_content: str) -> Dict[str, Any]:
        """Analyze HTML content for embedded data."""
        print("=" * 80)
        print("ANALYZING HTML SOURCE")
        print("=" * 80)
        print()
        
        # Check for __NEXT_DATA__
        print("🔍 Checking for __NEXT_DATA__...")
        next_data = self._extract_next_data(html_content)
        if next_data:
            print(f"✅ Found __NEXT_DATA__!")
            print(f"   Keys: {list(next_data.keys())}")
            if 'props' in next_data:
                print(f"   Props keys: {list(next_data['props'].keys())}")
                if 'pageProps' in next_data['props']:
                    print(f"   PageProps keys: {list(next_data['props']['pageProps'].keys())}")
            self.findings['next_data'] = next_data
        else:
            print("❌ __NEXT_DATA__ not found")
        print()
        
        # Check for __NUXT__
        print("🔍 Checking for __NUXT__...")
        nuxt_data = self._extract_nuxt_data(html_content)
        if nuxt_data:
            print(f"✅ Found __NUXT__!")
            print(f"   Keys: {list(nuxt_data.keys())}")
            self.findings['nuxt_data'] = nuxt_data
        else:
            print("❌ __NUXT__ not found")
        print()
        
        # Check for __INITIAL_STATE__
        print("🔍 Checking for __INITIAL_STATE__...")
        initial_state = self._extract_initial_state(html_content)
        if initial_state:
            print(f"✅ Found __INITIAL_STATE__!")
            print(f"   Type: {type(initial_state)}")
            if isinstance(initial_state, dict):
                print(f"   Keys: {list(initial_state.keys())}")
            self.findings['initial_state'] = initial_state
        else:
            print("❌ __INITIAL_STATE__ not found")
        print()
        
        # Check for JSON-LD
        print("🔍 Checking for JSON-LD...")
        json_ld = self._extract_json_ld(html_content)
        if json_ld:
            print(f"✅ Found {len(json_ld)} JSON-LD blocks")
            self.findings['json_ld'] = json_ld
        else:
            print("❌ JSON-LD not found")
        print()
        
        # Check for embedded JSON in script tags
        print("🔍 Checking for embedded JSON in script tags...")
        embedded_json = self._extract_embedded_json(html_content)
        if embedded_json:
            print(f"✅ Found {len(embedded_json)} embedded JSON blocks")
            for i, json_data in enumerate(embedded_json[:5], 1):  # Show first 5
                if isinstance(json_data, dict):
                    print(f"   Block {i} keys: {list(json_data.keys())[:10]}")
            self.findings['embedded_json'] = embedded_json
        else:
            print("❌ No embedded JSON found")
        print()
        
        # Check for API endpoints in script tags
        print("🔍 Checking for API endpoints in script tags...")
        api_endpoints = self._extract_api_endpoints(html_content)
        if api_endpoints:
            print(f"✅ Found {len(api_endpoints)} potential API endpoints")
            for endpoint in api_endpoints[:10]:  # Show first 10
                print(f"   - {endpoint}")
            self.findings['api_endpoints'] = api_endpoints
        else:
            print("❌ No API endpoints found in HTML")
        print()
        
        # Summary
        print("=" * 80)
        print("SUMMARY")
        print("=" * 80)
        print(f"✅ __NEXT_DATA__: {'Found' if self.findings['next_data'] else 'Not found'}")
        print(f"✅ __NUXT__: {'Found' if self.findings['nuxt_data'] else 'Not found'}")
        print(f"✅ __INITIAL_STATE__: {'Found' if self.findings['initial_state'] else 'Not found'}")
        print(f"✅ JSON-LD: {len(self.findings['json_ld'])} blocks")
        print(f"✅ Embedded JSON: {len(self.findings['embedded_json'])} blocks")
        print(f"✅ API Endpoints: {len(self.findings['api_endpoints'])} found")
        print()
        
        return self.findings
    
    def _extract_next_data(self, html_content: str) -> Optional[Dict]:
        """Extract __NEXT_DATA__ from HTML."""
        # Pattern 1: <script id="__NEXT_DATA__" type="application/json">...</script>
        pattern1 = r'<script[^>]*id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>'
        match1 = re.search(pattern1, html_content, re.DOTALL)
        if match1:
            try:
                return json.loads(match1.group(1))
            except json.JSONDecodeError:
                pass
        
        # Pattern 2: window.__NEXT_DATA__ = {...};
        pattern2 = r'window\.__NEXT_DATA__\s*=\s*({.+?});'
        match2 = re.search(pattern2, html_content, re.DOTALL)
        if match2:
            try:
                return json.loads(match2.group(1))
            except json.JSONDecodeError:
                pass
        
        # Pattern 3: __NEXT_DATA__ = {...};
        pattern3 = r'__NEXT_DATA__\s*=\s*({.+?});'
        match3 = re.search(pattern3, html_content, re.DOTALL)
        if match3:
            try:
                return json.loads(match3.group(1))
            except json.JSONDecodeError:
                pass
        
        return None
    
    def _extract_nuxt_data(self, html_content: str) -> Optional[Dict]:
        """Extract __NUXT__ from HTML."""
        # Pattern 1: <script>window.__NUXT__={...}</script>
        pattern1 = r'window\.__NUXT__\s*=\s*({.+?});'
        match1 = re.search(pattern1, html_content, re.DOTALL)
        if match1:
            try:
                return json.loads(match1.group(1))
            except json.JSONDecodeError:
                pass
        
        return None
    
    def _extract_initial_state(self, html_content: str) -> Optional[Any]:
        """Extract __INITIAL_STATE__ from HTML."""
        pattern = r'window\.__INITIAL_STATE__\s*=\s*({.+?});'
        match = re.search(pattern, html_content, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        
        return None
    
    def _extract_json_ld(self, html_content: str) -> List[Dict]:
        """Extract JSON-LD structured data."""
        # Pattern: <script type="application/ld+json">...</script>
        pattern = r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>'
        matches = re.finditer(pattern, html_content, re.DOTALL)
        
        results = []
        for match in matches:
            try:
                data = json.loads(match.group(1))
                results.append(data)
            except json.JSONDecodeError:
                pass
        
        return results
    
    def _extract_embedded_json(self, html_content: str) -> List[Dict]:
        """Extract any embedded JSON from script tags."""
        # Extract all script tag contents
        script_pattern = r'<script[^>]*>(.*?)</script>'
        script_matches = re.finditer(script_pattern, html_content, re.DOTALL)
        
        results = []
        for script_match in script_matches:
            script_content = script_match.group(1)
            if not script_content.strip():
                continue
            
            # Try to find JSON objects in script content
            # Look for patterns like: var data = {...}; or const data = {...};
            json_patterns = [
                r'=\s*({.+?});',  # var x = {...};
                r'=\s*(\[.+?\]);',  # var x = [...];
            ]
            
            for pattern in json_patterns:
                matches = re.finditer(pattern, script_content, re.DOTALL)
                for match in matches:
                    try:
                        json_data = json.loads(match.group(1))
                        if isinstance(json_data, (dict, list)) and len(str(json_data)) > 50:
                            results.append(json_data)
                    except json.JSONDecodeError:
                        pass
        
        return results
    
    def _extract_api_endpoints(self, html_content: str) -> List[str]:
        """Extract potential API endpoints from HTML."""
        # Look for API URLs in script tags
        api_patterns = [
            r'["\'](https?://[^"\']*api[^"\']*)["\']',
            r'["\'](/api/[^"\']*)["\']',
            r'["\'](https?://[^"\']*property[^"\']*)["\']',
            r'["\'](https?://[^"\']*listing[^"\']*)["\']',
        ]
        
        endpoints = set()
        for pattern in api_patterns:
            matches = re.finditer(pattern, html_content, re.IGNORECASE)
            for match in matches:
                endpoint = match.group(1)
                if endpoint and len(endpoint) < 200:  # Filter out very long strings
                    endpoints.add(endpoint)
        
        return sorted(list(endpoints))
    
    def save_findings(self, output_file: str):
        """Save findings to a JSON file."""
        # Convert findings to JSON-serializable format
        serializable_findings = {}
        for key, value in self.findings.items():
            if value is None:
                serializable_findings[key] = None
            elif isinstance(value, list):
                serializable_findings[key] = value
            elif isinstance(value, dict):
                # For large dicts, just save keys
                if key == 'next_data' and value:
                    serializable_findings[key] = {
                        'keys': list(value.keys()),
                        'props_keys': list(value.get('props', {}).keys()) if 'props' in value else [],
                        'pageProps_keys': list(value.get('props', {}).get('pageProps', {}).keys()) if 'props' in value and 'pageProps' in value.get('props', {}) else [],
                        'full_data': value  # Save full data for next_data
                    }
                else:
                    serializable_findings[key] = {'keys': list(value.keys()) if isinstance(value, dict) else str(value)}
            else:
                serializable_findings[key] = str(value)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(serializable_findings, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Findings saved to: {output_file}")


def main():
    """Main function."""
    if len(sys.argv) < 2:
        print("Usage: python analyze_html_source.py <html_file>")
        print("   OR: python analyze_html_source.py --stdin  (to read from stdin)")
        sys.exit(1)
    
    analyzer = HTMLSourceAnalyzer()
    
    if sys.argv[1] == '--stdin':
        # Read from stdin
        print("Reading HTML from stdin...")
        html_content = sys.stdin.read()
    else:
        # Read from file
        html_file = Path(sys.argv[1])
        if not html_file.exists():
            print(f"❌ File not found: {html_file}")
            sys.exit(1)
        
        print(f"Reading HTML from: {html_file}")
        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
    
    # Analyze
    findings = analyzer.analyze_html(html_content)
    
    # Save findings
    output_file = 'universityliving_html_analysis.json'
    analyzer.save_findings(output_file)
    
    # If __NEXT_DATA__ found, save it separately
    if findings['next_data']:
        next_data_file = 'universityliving_next_data.json'
        with open(next_data_file, 'w', encoding='utf-8') as f:
            json.dump(findings['next_data'], f, indent=2, ensure_ascii=False)
        print(f"💾 Full __NEXT_DATA__ saved to: {next_data_file}")
        print()
        print("=" * 80)
        print("🎉 SUCCESS! __NEXT_DATA__ found!")
        print("=" * 80)
        print("This means we can extract data directly from HTML without browser automation!")
        print(f"Check {next_data_file} for the full data structure.")


if __name__ == '__main__':
    main()

