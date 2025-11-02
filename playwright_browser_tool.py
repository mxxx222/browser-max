#!/usr/bin/env python3
"""
🚀 PLAYWRIGHT BROWSER AUTOMATION TOOL
Advanced browser automation using Firefox (preferred) and WebKit

Features:
- Firefox automation (your preferred browser)
- WebKit (Safari-like) automation 
- Screenshot capture
- Form interaction
- Web scraping
- Performance monitoring
"""

import asyncio
import time
import json
from pathlib import Path
from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from datetime import datetime

class BrowserAutomationTool:
    def __init__(self, browser_type="firefox"):
        """
        Initialize browser automation tool
        
        Args:
            browser_type: "firefox" (preferred), "webkit" (Safari-like), or "chromium"
        """
        self.browser_type = browser_type
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.results = []
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self.start()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.stop()
        
    async def start(self):
        """Start browser session"""
        print(f"🌐 Starting browser automation with {self.browser_type.upper()}")
        
        self.playwright = await async_playwright().start()
        
        # Browser launch options based on type
        if self.browser_type == "firefox":
            self.browser = await self.playwright.firefox.launch(
                headless=True,  # Headless mode for automation
                firefox_user_prefs={
                    "media.navigator.permission.disabled": True
                }
            )
        elif self.browser_type == "webkit":
            self.browser = await self.playwright.webkit.launch(
                headless=True
            )
        else:  # chromium
            self.browser = await self.playwright.chromium.launch(
                headless=True
            )
            
        # Create context with realistic settings
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        )
        
        # Create page
        self.page = await self.context.new_page()
        
        # Set up performance monitoring
        await self.page.route("**/*", self._handle_route)
        
    async def _handle_route(self, route):
        """Handle network routes for monitoring"""
        # Log requests for debugging
        if route.request.resource_type in ['script', 'stylesheet', 'image']:
            print(f"📦 Loading: {route.request.url}")
        await route.continue_()
        
    async def stop(self):
        """Stop browser session"""
        print("🛑 Stopping browser automation")
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
            
    async def navigate(self, url, wait_for="networkidle"):
        """Navigate to URL"""
        print(f"📍 Navigating to: {url}")
        start_time = time.time()
        
        try:
            await self.page.goto(url, wait_until=wait_for, timeout=30000)
            load_time = time.time() - start_time
            
            result = {
                "action": "navigate",
                "url": url,
                "status": "success",
                "load_time": f"{load_time:.2f}s",
                "timestamp": datetime.now().isoformat()
            }
            
            print(f"✅ Page loaded in {load_time:.2f}s")
            
        except Exception as e:
            result = {
                "action": "navigate", 
                "url": url,
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            print(f"❌ Navigation failed: {e}")
            
        self.results.append(result)
        return result
        
    async def take_screenshot(self, filename=None, full_page=True):
        """Take screenshot of current page"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            browser_name = self.browser_type
            filename = f"screenshot_{browser_name}_{timestamp}.png"
            
        screenshot_path = Path("screenshots") / filename
        screenshot_path.parent.mkdir(exist_ok=True)
        
        try:
            await self.page.screenshot(path=str(screenshot_path), full_page=full_page)
            
            result = {
                "action": "screenshot",
                "filename": filename,
                "path": str(screenshot_path),
                "status": "success",
                "timestamp": datetime.now().isoformat()
            }
            
            print(f"📸 Screenshot saved: {screenshot_path}")
            
        except Exception as e:
            result = {
                "action": "screenshot",
                "filename": filename,
                "status": "error", 
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            print(f"❌ Screenshot failed: {e}")
            
        self.results.append(result)
        return result
        
    async def fill_form(self, form_data):
        """Fill form with data"""
        print(f"📝 Filling form with data: {form_data}")
        
        for field_name, value in form_data.items():
            try:
                # Try multiple selectors for robustness
                selectors = [
                    f'input[name="{field_name}"]',
                    f'input[id="{field_name}"]',
                    f'#{field_name}',
                    f'[placeholder*="{field_name}"]'
                ]
                
                filled = False
                for selector in selectors:
                    try:
                        await self.page.fill(selector, value)
                        print(f"✅ Filled {field_name}: {value}")
                        filled = True
                        break
                    except:
                        continue
                        
                if not filled:
                    print(f"⚠️ Could not find field: {field_name}")
                    
            except Exception as e:
                print(f"❌ Error filling {field_name}: {e}")
                
        self.results.append({
            "action": "fill_form",
            "data": form_data,
            "timestamp": datetime.now().isoformat()
        })
        
    async def click_element(self, selector):
        """Click element by selector"""
        try:
            await self.page.click(selector)
            
            result = {
                "action": "click",
                "selector": selector,
                "status": "success",
                "timestamp": datetime.now().isoformat()
            }
            
            print(f"🖱️ Clicked: {selector}")
            
        except Exception as e:
            result = {
                "action": "click",
                "selector": selector,
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            print(f"❌ Click failed: {e}")
            
        self.results.append(result)
        return result
        
    async def extract_text(self, selector):
        """Extract text from element"""
        try:
            text = await self.page.text_content(selector)
            
            result = {
                "action": "extract_text",
                "selector": selector,
                "text": text,
                "status": "success",
                "timestamp": datetime.now().isoformat()
            }
            
            print(f"📄 Extracted text: {text[:50]}...")
            
        except Exception as e:
            result = {
                "action": "extract_text",
                "selector": selector,
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            print(f"❌ Text extraction failed: {e}")
            
        self.results.append(result)
        return result
        
    async def wait_for_element(self, selector, timeout=5000):
        """Wait for element to appear"""
        try:
            await self.page.wait_for_selector(selector, timeout=timeout)
            
            result = {
                "action": "wait_for_element",
                "selector": selector,
                "status": "success",
                "timestamp": datetime.now().isoformat()
            }
            
            print(f"⏳ Element found: {selector}")
            
        except Exception as e:
            result = {
                "action": "wait_for_element",
                "selector": selector,
                "status": "timeout",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            print(f"⏰ Element not found: {selector}")
            
        self.results.append(result)
        return result
        
    async def test_website(self, url):
        """Comprehensive website testing"""
        print(f"🧪 Testing website: {url}")
        
        # Navigate to website
        nav_result = await self.navigate(url)
        if nav_result["status"] == "error":
            return nav_result
            
        # Take initial screenshot
        await self.take_screenshot(f"initial_{self.browser_type}.png")
        
        # Check page title
        try:
            title = await self.page.title()
            print(f"📋 Page title: {title}")
        except:
            print("⚠️ Could not get page title")
            
        # Check for forms
        try:
            forms = await self.page.query_selector_all('form')
            print(f"📋 Found {len(forms)} forms")
        except:
            print("⚠️ Could not count forms")
            
        # Check for links
        try:
            links = await self.page.query_selector_all('a')
            print(f"🔗 Found {len(links)} links")
        except:
            print("⚠️ Could not count links")
            
        # Take final screenshot
        await self.take_screenshot(f"final_{self.browser_type}.png")
        
        self.results.append({
            "action": "comprehensive_test",
            "url": url,
            "timestamp": datetime.now().isoformat()
        })
        
    async def get_performance_metrics(self):
        """Get page performance metrics"""
        try:
            metrics = await self.page.evaluate("""
                () => {
                    const navigation = performance.getEntriesByType('navigation')[0];
                    return {
                        dom_content_loaded: navigation.domContentLoadedEventEnd - navigation.domContentLoadedEventStart,
                        load_complete: navigation.loadEventEnd - navigation.loadEventStart,
                        total_load_time: navigation.loadEventEnd - navigation.fetchStart,
                        dom_elements: document.querySelectorAll('*').length
                    };
                }
            """)
            
            result = {
                "action": "performance_metrics",
                "metrics": metrics,
                "status": "success",
                "timestamp": datetime.now().isoformat()
            }
            
            print(f"📊 Performance metrics: {metrics}")
            
        except Exception as e:
            result = {
                "action": "performance_metrics",
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            print(f"❌ Performance metrics failed: {e}")
            
        self.results.append(result)
        return result
        
    def save_report(self, filename=None):
        """Save automation report"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"browser_automation_report_{timestamp}.json"
            
        report = {
            "browser_type": self.browser_type,
            "total_actions": len(self.results),
            "timestamp": datetime.now().isoformat(),
            "results": self.results
        }
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
            
        print(f"📄 Report saved: {filename}")

async def demo():
    """Demonstrate browser automation capabilities"""
    print("🚀 PLAYWRIGHT BROWSER AUTOMATION DEMO")
    print("=" * 50)
    
    # Test with Firefox (preferred browser)
    async with BrowserAutomationTool("firefox") as browser_tool:
        print(f"\n🔍 Testing with {browser_tool.browser_type.upper()}")
        
        # Test basic navigation
        await browser_tool.navigate("https://converto.fi")
        
        # Take screenshot
        await browser_tool.take_screenshot("converto_homepage.png")
        
        # Test form interaction if available
        try:
            await browser_tool.wait_for_element("form", timeout=3000)
            await browser_tool.fill_form({
                "email": "test@example.com",
                "name": "Test User"
            })
        except:
            print("⚠️ No form found for testing")
            
        # Get performance metrics
        await browser_tool.get_performance_metrics()
        
        # Test dashboard if accessible
        try:
            await browser_tool.navigate("https://converto.fi/dashboard")
            await browser_tool.take_screenshot("dashboard_test.png")
        except:
            print("⚠️ Dashboard test failed (expected for unauthenticated)")
            
        # Save report
        browser_tool.save_report("firefox_test_report.json")

async def test_multiple_browsers():
    """Test same functionality across multiple browsers"""
    browsers = ["firefox", "webkit"]  # Firefox and Safari-like
    
    for browser_type in browsers:
        print(f"\n🧪 Testing with {browser_type.upper()}")
        
        async with BrowserAutomationTool(browser_type) as browser_tool:
            await browser_tool.test_website("https://converto.fi")
            browser_tool.save_report(f"{browser_type}_report.json")

if __name__ == "__main__":
    # Run demo
    asyncio.run(demo())
    
    # Uncomment to test multiple browsers
    # asyncio.run(test_multiple_browsers())