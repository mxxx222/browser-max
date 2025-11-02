"""
🚀 BrowserMax SaaS API Framework
FastAPI-based API for QA Testing, Performance Monitoring, RPA, and Cross-Browser Testing
"""

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, EmailStr, HttpUrl
from typing import List, Dict, Optional, Any
import asyncio
import uuid
from datetime import datetime, timedelta
import json
import redis
from sqlalchemy import create_engine, Column, String, DateTime, Integer, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import os

# Local imports
from playwright_browser_tool import BrowserAutomationTool

# Database Setup
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./browsermax.db")
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Redis for caching and task queue
redis_client = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))

# FastAPI app initialization
app = FastAPI(
    title="BrowserMax SaaS API",
    description="All-in-one browser automation platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=["*"]  # Configure for production
)

# Security
security = HTTPBearer()

# ================================
# DATABASE MODELS
# ================================

class Tenant(Base):
    __tablename__ = "tenants"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, unique=True)
    email = Column(String, unique=True)
    plan = Column(String, default="starter")  # starter, professional, enterprise
    created_at = Column(DateTime, default=datetime.utcnow)
    last_payment = Column(DateTime, nullable=True)
    
class ApiKey(Base):
    __tablename__ = "api_keys"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    key_hash = Column(String, unique=True)
    tenant_id = Column(String)
    name = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)

class TestRun(Base):
    __tablename__ = "test_runs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String)
    url = Column(String)
    test_type = Column(String)  # qa, monitoring, rpa, cross_browser
    status = Column(String, default="pending")  # pending, running, completed, failed
    browser_type = Column(String, default="firefox")
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    results = Column(JSON, nullable=True)
    error_message = Column(String, nullable=True)

class MonitoredSite(Base):
    __tablename__ = "monitored_sites"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String)
    url = Column(String)
    name = Column(String)
    check_interval = Column(Integer, default=300)  # seconds
    is_active = Column(Boolean, default=True)
    last_check = Column(DateTime, nullable=True)
    alert_email = Column(String, nullable=True)

# ================================
# PYDANTIC MODELS
# ================================

class TenantCreate(BaseModel):
    name: str
    email: EmailStr
    plan: str = "starter"

class ApiKeyResponse(BaseModel):
    id: str
    name: str
    key: str  # Only shown once
    created_at: datetime

class TestRunCreate(BaseModel):
    url: HttpUrl
    test_type: str  # qa, monitoring, rpa, cross_browser
    browser_type: str = "firefox"  # firefox, webkit, chromium
    parameters: Optional[Dict[str, Any]] = {}

class TestRunResponse(BaseModel):
    id: str
    url: str
    test_type: str
    status: str
    browser_type: str
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    results: Optional[Dict[str, Any]]
    error_message: Optional[str]

class MonitoredSiteCreate(BaseModel):
    url: HttpUrl
    name: str
    check_interval: int = 300  # 5 minutes
    alert_email: Optional[EmailStr] = None

# ================================
# AUTHENTICATION & TENANT MANAGEMENT
# ================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def verify_api_key(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify API key and return tenant info"""
    # In production, hash the key and verify against database
    # For MVP, accept any key starting with "bm_"
    if not credentials.credentials.startswith("bm_"):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    # Extract tenant ID from key (format: bm_tenantid_random)
    parts = credentials.credentials.split("_")
    if len(parts) < 3:
        raise HTTPException(status_code=401, detail="Invalid API key format")
    
    tenant_id = parts[1]
    return {"tenant_id": tenant_id, "api_key": credentials.credentials}

# ================================
# CORE AUTOMATION ENGINE
# ================================

class AutomationEngine:
    """Core automation engine using Playwright"""
    
    @staticmethod
    async def run_qa_test(url: str, browser_type: str = "firefox") -> Dict[str, Any]:
        """Run comprehensive QA test"""
        async with BrowserAutomationTool(browser_type) as browser:
            # Navigate and capture
            await browser.navigate(str(url))
            await browser.take_screenshot("qa_test.png")
            
            # Performance metrics
            await browser.get_performance_metrics()
            
            # Check for forms
            forms_count = await browser.page.query_selector_all('form')
            links_count = await browser.page.query_selector_all('a')
            
            # Basic accessibility checks
            has_aria_labels = await browser.page.evaluate("""
                () => document.querySelectorAll('[aria-label]').length > 0
            """)
            
            # JavaScript errors
            js_errors = []
            
            def handle_console(msg):
                if msg.type == 'error':
                    js_errors.append(msg.text)
            
            browser.page.on('console', handle_console)
            
            results = {
                "url": str(url),
                "browser": browser_type,
                "timestamp": datetime.now().isoformat(),
                "forms_found": len(forms_count),
                "links_found": len(links_count),
                "has_aria_labels": has_aria_labels,
                "javascript_errors": js_errors,
                "page_title": await browser.page.title(),
                "viewport_size": await browser.page.viewport_size(),
                "screenshots": ["qa_test.png"]
            }
            
            return results
    
    @staticmethod
    async def run_performance_monitoring(url: str, browser_type: str = "firefox") -> Dict[str, Any]:
        """Run performance monitoring test"""
        async with BrowserAutomationTool(browser_type) as browser:
            await browser.navigate(str(url))
            
            # Get performance metrics
            performance = await browser.page.evaluate("""
                () => {
                    const navigation = performance.getEntriesByType('navigation')[0];
                    const paint = performance.getEntriesByType('paint');
                    
                    return {
                        timing: {
                            dns_lookup: navigation.domainLookupEnd - navigation.domainLookupStart,
                            tcp_connect: navigation.connectEnd - navigation.connectStart,
                            ssl_handshake: navigation.connectEnd - navigation.secureConnectionStart,
                            request: navigation.responseStart - navigation.requestStart,
                            response: navigation.responseEnd - navigation.responseStart,
                            dom_processing: navigation.domComplete - navigation.responseEnd,
                            load_complete: navigation.loadEventEnd - navigation.navigationStart,
                            total_load_time: navigation.loadEventEnd - navigation.fetchStart
                        },
                        paint: {
                            first_contentful_paint: paint.find(entry => entry.name === 'first-contentful-paint')?.startTime || 0,
                            first_paint: paint.find(entry => entry.name === 'first-paint')?.startTime || 0
                        },
                        resource_count: performance.getEntriesByType('resource').length,
                        dom_elements: document.querySelectorAll('*').length
                    };
                }
            """)
            
            return {
                "url": str(url),
                "browser": browser_type,
                "timestamp": datetime.now().isoformat(),
                "performance": performance,
                "status": "healthy" if performance['timing']['total_load_time'] < 3000 else "slow",
                "recommendations": []
            }
    
    @staticmethod
    async def run_rpa_automation(url: str, form_data: Dict[str, str], browser_type: str = "firefox") -> Dict[str, Any]:
        """Run RPA form automation"""
        async with BrowserAutomationTool(browser_type) as browser:
            await browser.navigate(str(url))
            
            # Wait for form to load
            await browser.wait_for_element("form", timeout=10000)
            
            # Fill form
            await browser.fill_form(form_data)
            
            # Take screenshot of filled form
            await browser.take_screenshot("rpa_form_filled.png")
            
            # Try to submit if possible
            submit_result = None
            try:
                await browser.click_element("input[type='submit'], button[type='submit'], .submit")
                submit_result = "success"
            except:
                submit_result = "form_filled_only"
            
            return {
                "url": str(url),
                "browser": browser_type,
                "timestamp": datetime.now().isoformat(),
                "form_data_filled": form_data,
                "submit_result": submit_result,
                "screenshots": ["rpa_form_filled.png"]
            }

# ================================
# API ENDPOINTS
# ================================

@app.post("/api/v1/tenants", response_model=ApiKeyResponse)
async def create_tenant(tenant: TenantCreate, db: Session = Depends(get_db)):
    """Create new tenant and generate API key"""
    # Create tenant
    db_tenant = Tenant(
        name=tenant.name,
        email=tenant.email,
        plan=tenant.plan
    )
    db.add(db_tenant)
    db.commit()
    db.refresh(db_tenant)
    
    # Generate API key
    api_key = f"bm_{db_tenant.id}_{str(uuid.uuid4())[:8]}"
    
    # Store hashed key (in production, hash the key)
    db_api_key = ApiKey(
        key_hash=api_key,  # Hash in production
        tenant_id=db_tenant.id,
        name="Primary API Key"
    )
    db.add(db_api_key)
    db.commit()
    
    return ApiKeyResponse(
        id=db_tenant.id,
        name="Primary API Key",
        key=api_key,
        created_at=datetime.utcnow()
    )

@app.post("/api/v1/tests/run", response_model=TestRunResponse)
async def run_test(
    test: TestRunCreate,
    auth: dict = Depends(verify_api_key),
    background_tasks: BackgroundTasks = None
):
    """Start a new test run"""
    
    # Create test run record
    test_run = TestRun(
        tenant_id=auth["tenant_id"],
        url=str(test.url),
        test_type=test.test_type,
        browser_type=test.browser_type,
        status="pending"
    )
    
    db = SessionLocal()
    db.add(test_run)
    db.commit()
    db.refresh(test_run)
    db.close()
    
    # Queue task for background execution
    task_data = {
        "test_run_id": test_run.id,
        "url": str(test.url),
        "test_type": test.test_type,
        "browser_type": test.browser_type,
        "parameters": test.parameters,
        "tenant_id": auth["tenant_id"]
    }
    
    redis_client.lpush("automation_queue", json.dumps(task_data))
    
    # Update status
    db = SessionLocal()
    test_run.status = "running"
    test_run.started_at = datetime.utcnow()
    db.commit()
    db.close()
    
    return TestRunResponse(
        id=test_run.id,
        url=test_run.url,
        test_type=test_run.test_type,
        status=test_run.status,
        browser_type=test_run.browser_type,
        created_at=test_run.created_at,
        started_at=test_run.started_at,
        completed_at=test_run.completed_at,
        results=test_run.results,
        error_message=test_run.error_message
    )

@app.get("/api/v1/tests/{test_id}", response_model=TestRunResponse)
async def get_test_status(
    test_id: str,
    auth: dict = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Get test run status and results"""
    test_run = db.query(TestRun).filter(
        TestRun.id == test_id,
        TestRun.tenant_id == auth["tenant_id"]
    ).first()
    
    if not test_run:
        raise HTTPException(status_code=404, detail="Test not found")
    
    return TestRunResponse(
        id=test_run.id,
        url=test_run.url,
        test_type=test_run.test_type,
        status=test_run.status,
        browser_type=test_run.browser_type,
        created_at=test_run.created_at,
        started_at=test_run.started_at,
        completed_at=test_run.completed_at,
        results=test_run.results,
        error_message=test_run.error_message
    )

@app.get("/api/v1/tests", response_model=List[TestRunResponse])
async def list_tests(
    auth: dict = Depends(verify_api_key),
    limit: int = 50,
    status: Optional[str] = None,
    test_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List test runs for tenant"""
    query = db.query(TestRun).filter(TestRun.tenant_id == auth["tenant_id"])
    
    if status:
        query = query.filter(TestRun.status == status)
    if test_type:
        query = query.filter(TestRun.test_type == test_type)
    
    test_runs = query.order_by(TestRun.created_at.desc()).limit(limit).all()
    
    return [
        TestRunResponse(
            id=run.id,
            url=run.url,
            test_type=run.test_type,
            status=run.status,
            browser_type=run.browser_type,
            created_at=run.created_at,
            started_at=run.started_at,
            completed_at=run.completed_at,
            results=run.results,
            error_message=run.error_message
        ) for run in test_runs
    ]

# Monitoring endpoints
@app.post("/api/v1/monitoring/sites")
async def add_monitored_site(
    site: MonitoredSiteCreate,
    auth: dict = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Add site to monitoring"""
    monitored = MonitoredSite(
        tenant_id=auth["tenant_id"],
        url=str(site.url),
        name=site.name,
        check_interval=site.check_interval,
        alert_email=site.alert_email
    )
    db.add(monitored)
    db.commit()
    db.refresh(monitored)
    return {"id": monitored.id, "status": "active"}

@app.get("/api/v1/monitoring/sites")
async def list_monitored_sites(
    auth: dict = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """List monitored sites"""
    sites = db.query(MonitoredSite).filter(
        MonitoredSite.tenant_id == auth["tenant_id"],
        MonitoredSite.is_active == True
    ).all()
    
    return [
        {
            "id": site.id,
            "url": site.url,
            "name": site.name,
            "check_interval": site.check_interval,
            "last_check": site.last_check,
            "status": "active" if site.is_active else "inactive"
        } for site in sites
    ]

# Health check
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "services": {
            "database": "connected",
            "redis": "connected",
            "automation_engine": "ready"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)