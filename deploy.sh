#!/bin/bash

# 🚀 BrowserMax Deployment Script
# Complete deployment automation for BrowserMax SaaS platform

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="BrowserMax"
COMPOSE_FILE="docker-compose.yml"
ENV_FILE=".env.production"
BACKUP_DIR="./backups"
LOG_FILE="./logs/deployment.log"

# Functions
log() {
    echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a $LOG_FILE
}

success() {
    echo -e "${GREEN}✅ $1${NC}" | tee -a $LOG_FILE
}

warning() {
    echo -e "${YELLOW}⚠️  $1${NC}" | tee -a $LOG_FILE
}

error() {
    echo -e "${RED}❌ $1${NC}" | tee -a $LOG_FILE
}

check_dependencies() {
    log "Checking deployment dependencies..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check environment file
    if [ ! -f $ENV_FILE ]; then
        warning "Environment file $ENV_FILE not found. Creating from template..."
        create_env_file
    fi
    
    success "All dependencies satisfied"
}

create_env_file() {
    log "Creating environment configuration..."
    
    cat > $ENV_FILE << EOF
# BrowserMax Production Environment Configuration
# ==============================================

# Database Configuration
DB_PASSWORD=$(openssl rand -base64 32)
POSTGRES_DB=browsermax
POSTGRES_USER=browsermax_user
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# Redis Configuration
REDIS_PASSWORD=$(openssl rand -base64 32)

# Application Security
SECRET_KEY=$(openssl rand -base64 64)
JWT_SECRET=$(openssl rand -base64 32)
ENCRYPTION_KEY=$(openssl rand -base64 32)

# Stripe Configuration (Replace with your keys)
STRIPE_SECRET_KEY=sk_test_your_stripe_secret_key_here
STRIPE_PUBLISHABLE_KEY=pk_test_your_stripe_publishable_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here

# External Services
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# Monitoring
GRAFANA_PASSWORD=$(openssl rand -base64 16)

# Environment
ENVIRONMENT=production
DEBUG=false

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
WORKERS=4

# Frontend Configuration
NEXT_PUBLIC_API_URL=https://api.browsermax.com
NEXT_PUBLIC_WS_URL=wss://api.browsermax.com

# Backup Configuration
BACKUP_RETENTION_DAYS=30
AWS_S3_BUCKET=browsermax-backups
AWS_ACCESS_KEY_ID=your-aws-access-key
AWS_SECRET_ACCESS_KEY=your-aws-secret-key

# Domain Configuration
DOMAIN=browsermax.com
SSL_EMAIL=admin@browsermax.com
EOF
    
    success "Environment file created at $ENV_FILE"
    warning "Please update the Stripe and SMTP configuration before deployment!"
}

setup_directories() {
    log "Setting up directories..."
    
    mkdir -p backups logs screenshots nginx/ssl monitoring/{prometheus,grafana}
    
    # Set permissions
    chmod 755 backups logs
    chmod 600 $ENV_FILE
    
    success "Directories created"
}

backup_database() {
    if docker-compose ps | grep -q postgres; then
        log "Creating database backup..."
        BACKUP_FILE="$BACKUP_DIR/browsermax_backup_$(date +%Y%m%d_%H%M%S).sql"
        
        docker-compose exec -T postgres pg_dump -U browsermax_user browsermax > $BACKUP_FILE
        
        if [ $? -eq 0 ]; then
            success "Database backup created: $BACKUP_FILE"
        else
            error "Database backup failed"
            exit 1
        fi
    else
        warning "Database not running, skipping backup"
    fi
}

deploy() {
    log "Starting deployment of $APP_NAME..."
    
    # Pull latest images
    docker-compose pull
    
    # Build application images
    docker-compose build --no-cache
    
    # Start services
    docker-compose up -d
    
    success "Services started successfully"
}

wait_for_services() {
    log "Waiting for services to be ready..."
    
    # Wait for API
    log "Waiting for API to be ready..."
    for i in {1..30}; do
        if curl -f http://localhost:8000/api/health &> /dev/null; then
            success "API is ready"
            break
        fi
        if [ $i -eq 30 ]; then
            error "API failed to start within 30 attempts"
            exit 1
        fi
        sleep 2
    done
    
    # Wait for Frontend
    log "Waiting for Frontend to be ready..."
    for i in {1..30}; do
        if curl -f http://localhost:3000/api/health &> /dev/null; then
            success "Frontend is ready"
            break
        fi
        if [ $i -eq 30 ]; then
            error "Frontend failed to start within 30 attempts"
            exit 1
        fi
        sleep 2
    done
    
    success "All services are ready"
}

run_migrations() {
    log "Running database migrations..."
    
    # Create tables
    docker-compose exec api python -c "
import asyncio
from browsermax_api import Base, engine
Base.metadata.create_all(bind=engine)
print('Database tables created successfully')
"
    
    success "Database migrations completed"
}

setup_ssl() {
    log "Setting up SSL certificates..."
    
    # Install certbot if not present
    if ! command -v certbot &> /dev/null; then
        log "Installing certbot..."
        sudo apt-get update
        sudo apt-get install -y certbot
    fi
    
    # Generate SSL certificates
    DOMAIN_NAME=$(grep "DOMAIN=" $ENV_FILE | cut -d'=' -f2)
    SSL_EMAIL=$(grep "SSL_EMAIL=" $ENV_FILE | cut -d'=' -f2)
    
    if [ ! -f "./nginx/ssl/$DOMAIN_NAME/fullchain.pem" ]; then
        log "Generating SSL certificate for $DOMAIN_NAME..."
        sudo certbot certonly --standalone -d $DOMAIN_NAME --email $SSL_EMAIL --agree-tos --non-interactive
        sudo cp /etc/letsencrypt/live/$DOMAIN_NAME/fullchain.pem ./nginx/ssl/$DOMAIN_NAME/
        sudo cp /etc/letsencrypt/live/$DOMAIN_NAME/privkey.pem ./nginx/ssl/$DOMAIN_NAME/
        sudo chown $(whoami):$(whoami) ./nginx/ssl/$DOMAIN_NAME/*
        success "SSL certificates generated"
    else
        success "SSL certificates already exist"
    fi
}

setup_monitoring() {
    log "Setting up monitoring dashboards..."
    
    # Configure Prometheus
    docker-compose exec -T prometheus sh -c 'cat > /etc/prometheus/prometheus.yml' << EOF
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'browsermax-api'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/api/metrics'
  
  - job_name: 'browsermax-frontend'
    static_configs:
      - targets: ['frontend:3000']
    metrics_path: '/api/metrics'
  
  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres:5432']
  
  - job_name: 'redis'
    static_configs:
      - targets: ['redis:6379']
EOF

    # Restart prometheus
    docker-compose restart prometheus
    
    success "Monitoring configured"
}

show_status() {
    log "Deployment Status:"
    echo
    echo "🔗 Service URLs:"
    echo "   Dashboard: http://localhost:3000"
    echo "   API: http://localhost:8000"
    echo "   API Docs: http://localhost:8000/api/docs"
    echo "   Monitoring: http://localhost:3001 (Grafana)"
    echo "   Metrics: http://localhost:9090 (Prometheus)"
    echo
    echo "📊 Database:"
    echo "   Host: localhost:5432"
    echo "   Database: browsermax"
    echo
    echo "📧 Email Testing:"
    echo "   MailHog: http://localhost:8025"
    echo
    
    # Show running services
    log "Running Services:"
    docker-compose ps
}

cleanup() {
    log "Cleaning up old resources..."
    
    # Remove unused images
    docker image prune -f
    
    # Remove unused volumes (be careful!)
    # docker volume prune -f
    
    success "Cleanup completed"
}

# Main deployment flow
main() {
    echo "🚀 Starting $APP_NAME Production Deployment"
    echo "============================================"
    
    # Create log directory
    mkdir -p $(dirname $LOG_FILE)
    
    # Run deployment steps
    check_dependencies
    setup_directories
    backup_database
    deploy
    wait_for_services
    run_migrations
    setup_ssl
    setup_monitoring
    show_status
    cleanup
    
    success "🎉 $APP_NAME deployment completed successfully!"
    echo
    echo "Next steps:"
    echo "1. Configure your domain DNS to point to this server"
    echo "2. Update your Stripe webhook endpoint to: https://$DOMAIN/api/webhooks/stripe"
    echo "3. Configure your SMTP settings in $ENV_FILE"
    echo "4. Test the application and create your first admin user"
    echo
    echo "📚 Documentation: See README.md for detailed instructions"
    echo "🆘 Support: Check logs in ./logs/ directory"
}

# Command line options
case "${1:-deploy}" in
    "deploy")
        main
        ;;
    "backup")
        backup_database
        ;;
    "logs")
        docker-compose logs -f
        ;;
    "status")
        show_status
        ;;
    "stop")
        log "Stopping all services..."
        docker-compose down
        success "Services stopped"
        ;;
    "restart")
        log "Restarting all services..."
        docker-compose restart
        success "Services restarted"
        ;;
    "cleanup")
        cleanup
        ;;
    *)
        echo "Usage: $0 {deploy|backup|logs|status|stop|restart|cleanup}"
        echo
        echo "Commands:"
        echo "  deploy   - Full production deployment"
        echo "  backup   - Create database backup"
        echo "  logs     - View service logs"
        echo "  status   - Show deployment status"
        echo "  stop     - Stop all services"
        echo "  restart  - Restart all services"
        echo "  cleanup  - Clean up old resources"
        exit 1
        ;;
esac