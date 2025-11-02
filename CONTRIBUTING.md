# Contributing to BrowserMax

Thank you for your interest in contributing to BrowserMax! This guide will help you get started.

## 🚀 Development Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- Git

### Quick Start
```bash
# Clone the repository
git clone https://github.com/yourusername/browser-max.git
cd browser-max

# Install backend dependencies
pip install -r requirements.txt
pip install playwright

# Install browsers
playwright install firefox webkit chromium

# Install frontend dependencies (if needed)
cd frontend && npm install

# Run tests
python browser_max_multitenant.py
python billing_integration.py
python client_onboarding_demo.py
```

## 🏗️ Project Structure

```
browser-max/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── .env.example                # Environment template
├── .gitignore                  # Git ignore rules
├── LICENSE                     # MIT License
│
├── playwright_browser_tool.py  # Core automation engine
├── browsermax_api.py          # FastAPI backend
├── browser_max_multitenant.py  # Multi-tenant system
├── billing_integration.py     # Stripe billing
├── client_onboarding_demo.py  # Customer onboarding
│
├── docker-compose.yml         # Full stack deployment
├── Dockerfile.api             # API container
├── Dockerfile.worker          # Worker container
├── deploy.sh                  # Deployment script
│
├── BROWSER_AUTOMATION_GUIDE.md # Usage guide
├── SaaS_ARCHITECTURE.md       # Architecture docs
└── PROJECT_SUMMARY.md         # Project overview
```

## 🧪 Testing

### Run Core Tests
```bash
# Test browser automation
python playwright_browser_tool.py

# Test multi-tenant system
python browser_max_multitenant.py

# Test billing integration
python billing_integration.py

# Test client onboarding
python client_onboarding_demo.py
```

### Test Different Browsers
```bash
# Firefox (preferred)
python -c "
import asyncio
from playwright_browser_tool import BrowserAutomationTool

async def test():
    async with BrowserAutomationTool('firefox') as browser:
        await browser.navigate('https://example.com')
        await browser.take_screenshot()

asyncio.run(test())
"

# WebKit (Safari-like)
python -c "
import asyncio
from playwright_browser_tool import BrowserAutomationTool

async def test():
    async with BrowserAutomationTool('webkit') as browser:
        await browser.navigate('https://example.com')
        await browser.take_screenshot()

asyncio.run(test())
"
```

## 🔧 Development Workflow

### 1. Create Feature Branch
```bash
git checkout -b feature/your-feature-name
```

### 2. Make Changes
- Follow existing code style
- Add tests for new features
- Update documentation

### 3. Test Your Changes
```bash
# Run all tests
python browser_max_multitenant.py
python billing_integration.py

# Test deployment
./deploy.sh status
```

### 4. Commit Changes
```bash
git add .
git commit -m "feat: add new feature description"
```

### 5. Submit Pull Request
- Provide clear description
- Link related issues
- Ensure all tests pass

## 🏢 Business Logic Contribution

### Adding New Features
1. **Browser Automation**: Extend `playwright_browser_tool.py`
2. **API Endpoints**: Add to `browsermax_api.py`
3. **Multi-tenant Logic**: Modify `browser_max_multitenant.py`
4. **Billing Features**: Enhance `billing_integration.py`
5. **Onboarding**: Update `client_onboarding_demo.py`

### SaaS Architecture Considerations
- Ensure multi-tenant isolation
- Consider rate limiting
- Plan for horizontal scaling
- Maintain security standards

## 🐛 Reporting Issues

### Bug Reports
Use the issue template and include:
- Browser version
- Operating system
- Python version
- Error logs
- Steps to reproduce

### Feature Requests
- Provide use case description
- Explain business value
- Consider implementation complexity

## 📚 Code Style

### Python Code
- Follow PEP 8
- Use type hints
- Add docstrings for functions
- Maximum line length: 88 characters

### Example Code Style
```python
from typing import Dict, List, Optional
import asyncio

async def run_test(
    url: str, 
    browser_type: str = "firefox"
) -> Dict[str, Any]:
    """
    Run browser automation test
    
    Args:
        url: Target URL to test
        browser_type: Browser to use (firefox, webkit, chromium)
        
    Returns:
        Dict containing test results
        
    Raises:
        ValueError: If browser_type is not supported
    """
    if browser_type not in ["firefox", "webkit", "chromium"]:
        raise ValueError(f"Unsupported browser: {browser_type}")
    
    async with BrowserAutomationTool(browser_type) as browser:
        await browser.navigate(url)
        await browser.take_screenshot()
        
    return {"status": "success", "browser": browser_type}
```

## 🚀 Deployment Testing

### Local Development
```bash
# Start services
./deploy.sh

# Check status
./deploy.sh status

# View logs
./deploy.sh logs
```

### Production Readiness
- Environment variables configured
- SSL certificates installed
- Database migrations run
- Monitoring dashboards working
- Email notifications working

## 💡 Ideas for Contributions

### High Impact
- [ ] AI-powered test generation
- [ ] Visual regression testing
- [ ] Advanced RPA workflows
- [ ] Mobile browser automation
- [ ] Performance optimization

### Browser Automation
- [ ] Headless browser management
- [ ] Screenshot comparison
- [ ] Video recording capabilities
- [ ] Browser extension integration

### SaaS Features
- [ ] Advanced analytics
- [ ] Custom integrations
- [ ] White-label solutions
- [ ] Enterprise SSO

### Infrastructure
- [ ] Kubernetes manifests
- [ ] Cloud deployment guides
- [ ] Monitoring improvements
- [ ] Security enhancements

## 📞 Support

- **Discussions**: [GitHub Discussions](https://github.com/yourusername/browser-max/discussions)
- **Issues**: [GitHub Issues](https://github.com/yourusername/browser-max/issues)
- **Email**: developers@browser-max.com

Thank you for contributing to BrowserMax! 🎉