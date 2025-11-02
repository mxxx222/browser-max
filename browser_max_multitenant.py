"""
🚀 BrowserMax Multi-Tenant Architecture

Comprehensive multi-tenant system design for BrowserMax SaaS platform.
This demonstrates the complete architecture for tenant isolation, usage tracking, and billing.

Key Features:
✅ Tenant isolation and security
✅ Usage tracking and limits
✅ Billing integration ready
✅ Rate limiting per plan
✅ Analytics and reporting
✅ API key management
"""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum

# ================================
# TENANT MANAGEMENT SYSTEM
# ================================

class PlanType(Enum):
    STARTER = "starter"
    PROFESSIONAL = "professional" 
    ENTERPRISE = "enterprise"

class TenantStatus(Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"

class Tenant:
    """Tenant entity with complete business logic"""
    
    def __init__(self, name: str, email: str, plan: PlanType):
        self.id = f"tenant_{secrets.token_hex(8)}"
        self.name = name
        self.email = email
        self.plan = plan
        self.status = TenantStatus.ACTIVE
        self.created_at = datetime.utcnow()
        self.api_key = self._generate_api_key()
        self.api_key_hash = self._hash_api_key(self.api_key)
        self.monthly_usage = {"tests_run": 0, "tests_limit": self._get_test_limit()}
        
    def _generate_api_key(self) -> str:
        """Generate secure API key for tenant"""
        suffix = secrets.token_urlsafe(16)
        return f"bm_{self.id}_{suffix}"
    
    def _hash_api_key(self, api_key: str) -> str:
        """Hash API key for storage"""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    def _get_test_limit(self) -> int:
        """Get test limit based on plan"""
        limits = {
            PlanType.STARTER: 100,
            PlanType.PROFESSIONAL: 1000,
            PlanType.ENTERPRISE: 10000
        }
        return limits.get(self.plan, 100)
    
    def is_within_limits(self) -> tuple[bool, str]:
        """Check if tenant is within usage limits"""
        if self.monthly_usage["tests_run"] >= self.monthly_usage["tests_limit"]:
            return False, f"Monthly limit of {self.monthly_usage['tests_limit']} tests exceeded"
        return True, "Within usage limits"
    
    def increment_usage(self) -> None:
        """Increment monthly test usage"""
        self.monthly_usage["tests_run"] += 1
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API responses"""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "plan": self.plan.value,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "usage": self.monthly_usage,
            "api_key": self.api_key  # Only shown once
        }

# ================================
# USAGE TRACKING SYSTEM
# ================================

class UsageTracker:
    """Track and manage tenant usage across all services"""
    
    # Rate limits by plan and endpoint
    RATE_LIMITS = {
        PlanType.STARTER: {
            "/api/v1/tests/run": 10,  # per hour
            "/api/v1/tests": 100,
            "/api/v1/monitoring": 20
        },
        PlanType.PROFESSIONAL: {
            "/api/v1/tests/run": 50,
            "/api/v1/tests": 500,
            "/api/v1/monitoring": 100
        },
        PlanType.ENTERPRISE: {
            "/api/v1/tests/run": 200,
            "/api/v1/tests": 2000,
            "/api/v1/monitoring": 500
        }
    }
    
    def __init__(self):
        self.request_history: Dict[str, List[datetime]] = {}
    
    def check_rate_limit(self, tenant_id: str, endpoint: str, tenant_plan: PlanType) -> tuple[bool, str, int]:
        """
        Check if tenant is within rate limits
        
        Returns: (allowed, reason, remaining_requests)
        """
        # Get limits for plan
        limits = self.RATE_LIMITS.get(tenant_plan, self.RATE_LIMITS[PlanType.STARTER])
        endpoint_limit = limits.get(endpoint, 10)
        
        # Check requests in last hour
        current_time = datetime.utcnow()
        one_hour_ago = current_time - timedelta(hours=1)
        
        # Get request history for this tenant/endpoint
        key = f"{tenant_id}_{endpoint}"
        if key not in self.request_history:
            self.request_history[key] = []
        
        # Clean old requests
        self.request_history[key] = [
            req_time for req_time in self.request_history[key]
            if req_time > one_hour_ago
        ]
        
        # Count recent requests
        recent_requests = len(self.request_history[key])
        remaining = max(0, endpoint_limit - recent_requests)
        
        if recent_requests >= endpoint_limit:
            return False, f"Rate limit exceeded. {endpoint_limit} requests per hour.", remaining
        
        # Record this request
        self.request_history[key].append(current_time)
        return True, "Within rate limits", remaining
    
    def verify_usage_limit(self, tenant: Tenant) -> tuple[bool, str]:
        """Verify tenant hasn't exceeded monthly usage"""
        return tenant.is_within_limits()
    
    def increment_usage(self, tenant: Tenant) -> None:
        """Increment tenant usage"""
        tenant.increment_usage()

# ================================
# BILLING INTEGRATION
# ================================

class BillingSystem:
    """Stripe billing integration for BrowserMax"""
    
    PRICING_TIERS = {
        PlanType.STARTER: {"base_monthly": 99, "per_test": 1.99},
        PlanType.PROFESSIONAL: {"base_monthly": 299, "per_test": 1.49},
        PlanType.ENTERPRISE: {"base_monthly": 999, "per_test": 0.99}
    }
    
    def calculate_monthly_cost(self, tenant: Tenant, tests_run: int) -> Dict[str, Any]:
        """Calculate monthly cost based on plan and usage"""
        pricing = self.PRICING_TIERS.get(tenant.plan, self.PRICING_TIERS[PlanType.STARTER])
        base_cost = pricing["base_monthly"]
        variable_cost = tests_run * pricing["per_test"]
        total_cost = base_cost + variable_cost
        
        return {
            "tenant_id": tenant.id,
            "plan": tenant.plan.value,
            "usage": {
                "tests_run": tests_run,
                "tests_limit": tenant.monthly_usage["tests_limit"]
            },
            "cost_breakdown": {
                "base_monthly": base_cost,
                "variable_cost": round(variable_cost, 2),
                "total": round(total_cost, 2),
                "currency": "EUR"
            },
            "billing_period": {
                "start": datetime.utcnow().replace(day=1).isoformat(),
                "end": datetime.utcnow().isoformat()
            }
        }
    
    def create_customer_portal_url(self, tenant: Tenant, return_url: str) -> str:
        """Create customer portal URL for subscription management"""
        # In production, integrate with Stripe Customer Portal
        portal_session_id = secrets.token_urlsafe(16)
        return f"https://billing.stripe.com/p/session/{tenant.id}_{portal_session_id}?return_url={return_url}"
    
    def generate_invoice(self, tenant: Tenant, billing_period: tuple[datetime, datetime]) -> Dict[str, Any]:
        """Generate invoice for billing period"""
        start_date, end_date = billing_period
        
        # In production, fetch actual test data from database
        # For demo, use current usage
        tests_run = tenant.monthly_usage["tests_run"]
        cost_calc = self.calculate_monthly_cost(tenant, tests_run)
        
        return {
            "invoice_id": f"inv_{tenant.id}_{datetime.utcnow().strftime('%Y%m')}",
            "tenant": {
                "id": tenant.id,
                "name": tenant.name,
                "email": tenant.email
            },
            "billing_period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "line_items": [
                {
                    "description": f"{tenant.plan.value.title()} Plan",
                    "quantity": 1,
                    "unit_price": cost_calc["cost_breakdown"]["base_monthly"],
                    "total": cost_calc["cost_breakdown"]["base_monthly"]
                },
                {
                    "description": f"Additional tests ({tests_run} tests)",
                    "quantity": tests_run,
                    "unit_price": cost_calc["cost_breakdown"]["variable_cost"] / max(tests_run, 1),
                    "total": cost_calc["cost_breakdown"]["variable_cost"]
                }
            ],
            "total": cost_calc["cost_breakdown"]["total"],
            "currency": "EUR",
            "due_date": (datetime.utcnow() + timedelta(days=30)).isoformat(),
            "status": "draft"
        }

# ================================
# ANALYTICS SYSTEM
# ================================

class AnalyticsEngine:
    """Analytics and reporting engine for multi-tenant data"""
    
    def get_tenant_analytics(self, tenant: Tenant, days: int = 30) -> Dict[str, Any]:
        """Get comprehensive analytics for a tenant"""
        
        # In production, this would query actual test data
        # For demo, generate realistic sample data
        period_start = datetime.utcnow() - timedelta(days=days)
        
        # Simulate test data
        total_tests = tenant.monthly_usage["tests_run"]
        successful_tests = int(total_tests * 0.85)  # 85% success rate
        failed_tests = total_tests - successful_tests
        
        # Test type breakdown (realistic distribution)
        test_types = {
            "qa": int(total_tests * 0.4),
            "monitoring": int(total_tests * 0.3),
            "rpa": int(total_tests * 0.2),
            "cross_browser": int(total_tests * 0.1)
        }
        
        # Browser distribution
        browsers = {
            "firefox": int(total_tests * 0.6),
            "webkit": int(total_tests * 0.25),
            "chromium": int(total_tests * 0.15)
        }
        
        # Performance metrics
        avg_load_time = 1200 + secrets.randbelow(800)  # 1200-2000ms range
        
        return {
            "period": {
                "days": days,
                "start_date": period_start.isoformat(),
                "end_date": datetime.utcnow().isoformat()
            },
            "usage_summary": {
                "total_tests": total_tests,
                "successful_tests": successful_tests,
                "failed_tests": failed_tests,
                "success_rate": round((successful_tests / max(total_tests, 1)) * 100, 2)
            },
            "test_types": test_types,
            "browsers": browsers,
            "performance": {
                "avg_load_time_ms": avg_load_time,
                "load_time_95th": int(avg_load_time * 1.4),
                "load_time_99th": int(avg_load_time * 1.8)
            },
            "cost_savings": {
                "manual_testing_cost": round(total_tests * 25, 2),  # €25 per manual test
                "automated_testing_cost": round(total_tests * 2, 2),  # €2 per automated test
                "savings": round(total_tests * 23, 2),
                "time_saved_hours": round(total_tests * 0.5, 1)  # 30min per test
            },
            "recommendations": self._generate_recommendations(total_tests, avg_load_time)
        }
    
    def _generate_recommendations(self, total_tests: int, avg_load_time: int) -> List[str]:
        """Generate usage recommendations"""
        recommendations = []
        
        if total_tests > 800:
            recommendations.append("Consider upgrading to Professional plan for better rate limits")
        
        if avg_load_time > 2000:
            recommendations.append("High load times detected - consider performance optimization")
        
        if total_tests < 50:
            recommendations.append("Low usage detected - consider consolidating test runs")
        
        recommendations.append("Enable automatic scaling during peak hours")
        return recommendations
    
    def get_usage_report(self, tenants: List[Tenant]) -> Dict[str, Any]:
        """Generate usage report for all tenants (admin function)"""
        
        total_revenue = 0
        total_tests = 0
        
        for tenant in tenants:
            billing = BillingSystem()
            cost = billing.calculate_monthly_cost(tenant, tenant.monthly_usage["tests_run"])
            total_revenue += cost["cost_breakdown"]["total"]
            total_tests += tenant.monthly_usage["tests_run"]
        
        # Plan distribution
        plan_distribution = {}
        for tenant in tenants:
            plan = tenant.plan.value
            plan_distribution[plan] = plan_distribution.get(plan, 0) + 1
        
        # Status distribution
        status_distribution = {}
        for tenant in tenants:
            status = tenant.status.value
            status_distribution[status] = status_distribution.get(status, 0) + 1
        
        return {
            "report_date": datetime.utcnow().isoformat(),
            "tenant_summary": {
                "total_tenants": len(tenants),
                "active_tenants": len([t for t in tenants if t.status == TenantStatus.ACTIVE]),
                "plan_distribution": plan_distribution,
                "status_distribution": status_distribution
            },
            "usage_summary": {
                "total_tests_run": total_tests,
                "avg_tests_per_tenant": round(total_tests / max(len(tenants), 1), 2)
            },
            "revenue_summary": {
                "total_monthly_revenue": round(total_revenue, 2),
                "currency": "EUR",
                "revenue_per_tenant": round(total_revenue / max(len(tenants), 1), 2)
            },
            "top_tenants": sorted(
                [(t.name, t.monthly_usage["tests_run"]) for t in tenants],
                key=lambda x: x[1], reverse=True
            )[:10]
        }

# ================================
# API AUTHENTICATION
# ================================

class APIManager:
    """API key management and authentication"""
    
    def __init__(self):
        self.valid_api_keys: Dict[str, str] = {}  # key_hash -> tenant_id
    
    def create_tenant_api_key(self, tenant: Tenant) -> str:
        """Create and store API key for tenant"""
        self.valid_api_keys[tenant.api_key_hash] = tenant.id
        return tenant.api_key
    
    def verify_api_key(self, api_key: str) -> Optional[str]:
        """Verify API key and return tenant ID"""
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        return self.valid_api_keys.get(key_hash)
    
    def revoke_api_key(self, tenant_id: str) -> bool:
        """Revoke all API keys for tenant"""
        # In production, would need more sophisticated key management
        keys_to_remove = [k for k, v in self.valid_api_keys.items() if v == tenant_id]
        for key in keys_to_remove:
            del self.valid_api_keys[key]
        return len(keys_to_remove) > 0

# ================================
# DEMO SYSTEM
# ================================

def demo_multi_tenant_system():
    """Demonstrate the complete multi-tenant system"""
    print("🚀 BrowserMax Multi-Tenant System Demo")
    print("=" * 50)
    
    # Initialize systems
    usage_tracker = UsageTracker()
    billing = BillingSystem()
    analytics = AnalyticsEngine()
    api_manager = APIManager()
    
    # Create demo tenants
    tenants = [
        Tenant("StartupCorp", "startup@example.com", PlanType.STARTER),
        Tenant("Enterprise Ltd", "enterprise@example.com", PlanType.PROFESSIONAL),
        Tenant("Tech Giant", "tech@example.com", PlanType.ENTERPRISE)
    ]
    
    # Set up API keys
    for tenant in tenants:
        api_key = api_manager.create_tenant_api_key(tenant)
        print(f"✅ Created tenant: {tenant.name} (Plan: {tenant.plan.value})")
        print(f"   API Key: {api_key[:25]}...")
        print()
    
    # Test usage tracking
    print("📊 Usage Tracking Tests")
    print("-" * 30)
    
    for tenant in tenants:
        # Simulate test runs
        for i in range(5):
            # Check rate limits
            allowed, message, remaining = usage_tracker.check_rate_limit(
                tenant.id, "/api/v1/tests/run", tenant.plan
            )
            
            # Check usage limits
            within_limits, limit_message = usage_tracker.verify_usage_limit(tenant)
            
            if allowed and within_limits:
                usage_tracker.increment_usage(tenant)
                print(f"✅ {tenant.name}: Test {i+1} successful")
            else:
                print(f"❌ {tenant.name}: Test {i+1} failed - {limit_message}")
    
    print("\n💰 Billing Calculations")
    print("-" * 30)
    
    for tenant in tenants:
        cost_calc = billing.calculate_monthly_cost(tenant, tenant.monthly_usage["tests_run"])
        print(f"💳 {tenant.name}: €{cost_calc['cost_breakdown']['total']}/month")
        print(f"   ({tenant.monthly_usage['tests_run']} tests)")
    
    print("\n📈 Analytics Summary")
    print("-" * 30)
    
    for tenant in tenants:
        analytics_data = analytics.get_tenant_analytics(tenant)
        print(f"📊 {tenant.name}:")
        print(f"   Tests: {analytics_data['usage_summary']['total_tests']}")
        print(f"   Success Rate: {analytics_data['usage_summary']['success_rate']}%")
        print(f"   Avg Load Time: {analytics_data['performance']['avg_load_time_ms']}ms")
        print(f"   Cost Savings: €{analytics_data['cost_savings']['savings']}")
        print()
    
    # Admin report
    print("🏢 Admin Usage Report")
    print("-" * 30)
    
    admin_report = analytics.get_usage_report(tenants)
    print(f"Total Tenants: {admin_report['tenant_summary']['total_tenants']}")
    print(f"Total Revenue: €{admin_report['revenue_summary']['total_monthly_revenue']}")
    print(f"Total Tests: {admin_report['usage_summary']['total_tests_run']}")
    print(f"Plan Distribution: {admin_report['tenant_summary']['plan_distribution']}")

if __name__ == "__main__":
    demo_multi_tenant_system()