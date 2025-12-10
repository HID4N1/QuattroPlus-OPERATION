#!/bin/bash

# =============================================================================
# QUATTRO PLUS ADMIN DASHBOARD - SECURE DEPLOYMENT SCRIPT
# =============================================================================
# This script validates environment configuration and prepares for production
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if environment file exists
check_env_file() {
    if [ ! -f ".env" ]; then
        print_error ".env file not found!"
        print_status "Please copy .env.production to .env and configure your settings"
        exit 1
    fi
    print_success "Environment file found"
}

# Function to validate environment variables
validate_env_vars() {
    print_status "Validating environment variables..."
    
    # Check for required production variables
    required_vars=(
        "REACT_APP_API_BASE_URL"
        "REACT_APP_JWT_SECRET_KEY"
        "REACT_APP_ENCRYPTION_KEY"
        "REACT_APP_CORS_ORIGIN"
    )
    
    for var in "${required_vars[@]}"; do
        if ! grep -q "^${var}=" .env; then
            print_error "Required environment variable missing: ${var}"
            exit 1
        fi
        
        # Check if value is not placeholder
        value=$(grep "^${var}=" .env | cut -d'=' -f2-)
        if [[ "$value" == *"your-"* ]] || [[ "$value" == *"placeholder"* ]]; then
            print_error "Environment variable ${var} contains placeholder value"
            exit 1
        fi
    done
    
    print_success "All required environment variables are set"
}

# Function to check security settings
check_security_settings() {
    print_status "Checking security configurations..."
    
    # Check NODE_ENV
    if grep -q "NODE_ENV=production" .env; then
        print_success "NODE_ENV is set to production"
    else
        print_warning "NODE_ENV is not set to production"
    fi
    
    # Check HTTPS settings
    if grep -q "REACT_APP_ENABLE_HTTPS_ONLY=true" .env; then
        print_success "HTTPS-only mode enabled"
    else
        print_warning "HTTPS-only mode not enabled"
    fi
    
    # Check debug settings
    if grep -q "REACT_APP_ENABLE_DEBUG=false" .env; then
        print_success "Debug mode disabled"
    else
        print_warning "Debug mode may be enabled"
    fi
    
    # Check CSP settings
    if grep -q "REACT_APP_ENABLE_CSP=true" .env; then
        print_success "Content Security Policy enabled"
    else
        print_warning "Content Security Policy not enabled"
    fi
}

# Function to validate file permissions
check_file_permissions() {
    print_status "Checking file permissions..."
    
    # Check if .env file has restrictive permissions
    if [ -f ".env" ]; then
        perms=$(stat -f "%A" .env 2>/dev/null || stat -c "%a" .env 2>/dev/null)
        if [ "$perms" -le 600 ]; then
            print_success ".env file has secure permissions"
        else
            print_warning ".env file permissions may be too open: $perms"
        fi
    fi
    
    # Check if .gitignore includes .env
    if grep -q "^\.env$" .gitignore; then
        print_success ".env file is protected in .gitignore"
    else
        print_warning ".env file may not be protected in .gitignore"
    fi
}

# Function to install dependencies securely
install_dependencies() {
    print_status "Installing dependencies..."
    
    # Clear npm cache
    npm cache clean --force
    
    # Install dependencies
    npm ci --only=production
    
    print_success "Dependencies installed securely"
}

# Function to run security audit
run_security_audit() {
    print_status "Running security audit..."
    
    # Check for known vulnerabilities
    npm audit --audit-level moderate
    
    print_success "Security audit completed"
}

# Function to build for production
build_production() {
    print_status "Building for production..."
    
    # Set production environment
    export NODE_ENV=production
    
    # Build the application
    npm run build
    
    print_success "Production build completed"
}

# Function to run tests
run_tests() {
    print_status "Running tests..."
    
    npm test -- --watchAll=false
    
    print_success "Tests completed"
}

# Function to generate security report
generate_security_report() {
    print_status "Generating security report..."
    
    cat > security-report.txt << EOF
Quattro Plus Admin Dashboard - Security Report
Generated: $(date)

=== ENVIRONMENT CONFIGURATION ===
Environment: $(grep "NODE_ENV=" .env || echo "Not set")
API Base URL: $(grep "REACT_APP_API_BASE_URL=" .env || echo "Not set")
HTTPS Only: $(grep "REACT_APP_ENABLE_HTTPS_ONLY=" .env || echo "Not set")
CSP Enabled: $(grep "REACT_APP_ENABLE_CSP=" .env || echo "Not set")
Debug Mode: $(grep "REACT_APP_ENABLE_DEBUG=" .env || echo "Not set")

=== SECURITY FEATURES ===
- Environment-based configuration: $([ -f ".env" ] && echo "✓" || echo "✗")
- Secure session management: $(grep -q "SESSION_TIMEOUT" .env && echo "✓" || echo "✗")
- Rate limiting configured: $(grep -q "API_RATE_LIMIT" .env && echo "✓" || echo "✗")
- File upload security: $(grep -q "MAX_FILE_SIZE" .env && echo "✓" || echo "✗")
- Audit logging: $(grep -q "ENABLE_AUDIT_LOGS" .env && echo "✓" || echo "✗")

=== DEPLOYMENT CHECKLIST ===
✓ Environment variables validated
✓ Security settings checked
✓ Dependencies installed
✓ Production build completed
✓ Security audit passed

For detailed security information, see SECURITY.md
EOF

    print_success "Security report generated: security-report.txt"
}

# Main deployment function
main() {
    echo "=================================="
    echo "Quattro Plus Admin Dashboard"
    echo "Secure Deployment Script"
    echo "=================================="
    echo
    
    # Pre-deployment checks
    check_env_file
    validate_env_vars
    check_security_settings
    check_file_permissions
    
    # Install and build
    install_dependencies
    run_security_audit
    run_tests
    build_production
    
    # Post-deployment
    generate_security_report
    
    echo
    print_success "Deployment preparation completed successfully!"
    echo
    echo "Next steps:"
    echo "1. Review security-report.txt"
    echo "2. Upload the 'build' folder to your web server"
    echo "3. Configure SSL certificates"
    echo "4. Set up monitoring and logging"
    echo "5. Review SECURITY.md for additional security measures"
}

# Run main function
main "$@"
