# 🚀 Browser Automation Tool Usage Guide

## Overview
You now have a powerful **Playwright-based browser automation tool** that works with your preferred browsers:
- **Firefox** (your preferred browser)
- **WebKit** (Safari-like engine)
- **Chromium** (Chrome-like)

## Quick Start

### Basic Usage
```python
import asyncio
from playwright_browser_tool import BrowserAutomationTool

async def simple_test():
    async with BrowserAutomationTool("firefox") as browser:
        await browser.navigate("https://example.com")
        await browser.take_screenshot("example.png")
        browser.save_report("test_report.json")

asyncio.run(simple_test())
```

### Run from Command Line
```bash
python playwright_browser_tool.py
```

## Key Features

### 1. Browser Selection
```python
# Your preferred Firefox
async with BrowserAutomationTool("firefox") as browser:
    
# Safari-like engine
async with BrowserAutomationTool("webkit") as browser:
    
# Chrome-like engine  
async with BrowserAutomationTool("chromium") as browser:
```

### 2. Page Navigation
```python
await browser.navigate("https://converto.fi")
await browser.navigate("https://google.com", wait_for="domcontentloaded")
```

### 3. Screenshot Capture
```python
# Page screenshot
await browser.take_screenshot("my_page.png")

# Full page screenshot
await browser.take_screenshot("full_page.png", full_page=True)
```

### 4. Form Interaction
```python
# Fill multiple fields
await browser.fill_form({
    "email": "test@example.com",
    "name": "John Doe",
    "password": "secret123"
})
```

### 5. Element Interaction
```python
# Click buttons/links
await browser.click_element("button[type='submit']")
await browser.click_element("#submit-btn")

# Extract text content
await browser.extract_text("h1.title")

# Wait for elements
await browser.wait_for_element(".loading-indicator", timeout=5000)
```

### 6. Performance Monitoring
```python
# Get page performance metrics
await browser.get_performance_metrics()
```

## Example: Website Testing
```python
async def test_website(url):
    async with BrowserAutomationTool("firefox") as browser:
        # Navigate and screenshot
        await browser.navigate(url)
        await browser.take_screenshot()
        
        # Test form if present
        try:
            await browser.wait_for_element("form", timeout=3000)
            await browser.fill_form({"email": "test@test.com"})
            await browser.click_element("input[type='submit']")
        except:
            print("No form found")
            
        # Get performance data
        await browser.get_performance_metrics()
        
        # Save report
        browser.save_report(f"{url.replace('https://', '')}_test.json")
```

## Advantages Over Other Tools

### ✅ Playwright Benefits (vs Selenium):
- **Native Firefox Support** - Better than Selenium's Firefox
- **WebKit Integration** - Direct Safari engine support
- **Auto Browser Management** - No manual driver updates
- **Modern API** - More reliable and easier to use
- **Cross-Browser Consistency** - Same API across all browsers

### ✅ Your Preferred Browsers:
- **Firefox** - Works excellently with automatic management
- **Safari/WebKit** - Uses Apple's own engine directly
- **Headless Mode** - Perfect for automation (saves memory)

## Files Generated
- **Screenshots**: `screenshots/` folder (high-quality PNG)
- **Reports**: JSON files with detailed automation logs
- **Performance Data**: Load times, DOM analysis, network metrics

## Troubleshooting

### SSL Certificate Issues
If you encounter SSL errors (like with converto.fi):
```python
# The tool handles this gracefully - screenshots still work
# Check reports for detailed error information
```

### Element Not Found
```python
# Use multiple selectors for robustness
selectors = [
    'input[name="email"]',
    'input[id="email"]', 
    '#email-field',
    '[placeholder*="email"]'
]
```

## Use Cases

1. **Website Testing** - Automated UI testing
2. **Form Automation** - Fill and submit forms automatically  
3. **Screenshot Monitoring** - Visual regression testing
4. **Performance Analysis** - Load time and DOM metrics
5. **Web Scraping** - Extract data from websites
6. **Cross-Browser Testing** - Test same functionality across browsers

Your browser automation tool is now ready for advanced web automation tasks with your preferred Firefox browser! 🎉