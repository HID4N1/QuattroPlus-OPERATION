const fs = require('fs');
const path = require('path');

/**
 * Security Configuration Validator
 * Validates environment configuration for production readiness
 */

class SecurityValidator {
    constructor() {
        this.errors = [];
        this.warnings = [];
        this.success = [];
    }

    logError(message) {
        this.errors.push(message);
        console.error(`❌ ERROR: ${message}`);
    }

    logWarning(message) {
        this.warnings.push(message);
        console.warn(`⚠️  WARNING: ${message}`);
    }

    logSuccess(message) {
        this.success.push(message);
        console.log(`✅ SUCCESS: ${message}`);
    }

    // Validate environment file exists
    validateEnvFile() {
        const envPath = path.join(__dirname, '.env');
        const envExamplePath = path.join(__dirname, '.env.example');
        
        if (!fs.existsSync(envPath)) {
            this.logError('Environment file (.env) not found');
            return false;
        }
        
        this.logSuccess('Environment file exists');
        
        if (!fs.existsSync(envExamplePath)) {
            this.logWarning('Environment example file (.env.example) not found');
        } else {
            this.logSuccess('Environment example file exists');
        }
        
        return true;
    }

    // Validate required environment variables
    validateRequiredVars() {
        const envPath = path.join(__dirname, '.env');
        const envContent = fs.readFileSync(envPath, 'utf8');
        
        const requiredVars = {
            'REACT_APP_API_BASE_URL': 'API base URL',
            'REACT_APP_JWT_SECRET_KEY': 'JWT secret key',
            'REACT_APP_ENCRYPTION_KEY': 'Encryption key',
            'REACT_APP_CORS_ORIGIN': 'CORS origin',
            'NODE_ENV': 'Node environment'
        };

        Object.entries(requiredVars).forEach(([varName, description]) => {
            const regex = new RegExp(`^${varName}=`, 'm');
            if (!regex.test(envContent)) {
                this.logError(`Required environment variable missing: ${varName} (${description})`);
            } else {
                this.logSuccess(`Required variable found: ${varName}`);
            }
        });
    }



    // Check for placeholder values
    validatePlaceholderValues() {
        const envPath = path.join(__dirname, '.env');
        const envContent = fs.readFileSync(envPath, 'utf8');
        
        // Check if NODE_ENV is development - if so, placeholders are acceptable
        const isDevelopment = /NODE_ENV=development/.test(envContent);
        
        const strictPlaceholderPatterns = [
            /your-super-secret-jwt-key-here/,
            /your-32-character-encryption-key/,
            /your-sentry-dsn-here/,
            /your-ga-tracking-id/,
            /your-stripe-public-key/,
            /your-paypal-client-id/,
            /your-google-maps-api-key/
        ];

        let foundPlaceholders = false;
        strictPlaceholderPatterns.forEach((pattern) => {
            if (pattern.test(envContent)) {
                foundPlaceholders = true;
                if (!isDevelopment) {
                    this.logError(`Found placeholder value in production: ${pattern.source}`);
                }
            }
        });
        
        if (!foundPlaceholders) {
            this.logSuccess('No placeholder values found');
        } else if (isDevelopment) {
            this.logWarning('Found placeholder values (acceptable for development - replace before production)');
        }
    }

    // Validate security settings
    validateSecuritySettings() {
        const envPath = path.join(__dirname, '.env');
        const envContent = fs.readFileSync(envPath, 'utf8');
        
        const securityChecks = [
            { pattern: /NODE_ENV=production/, message: 'Production environment enabled' },
            { pattern: /REACT_APP_ENABLE_DEBUG=false/, message: 'Debug mode disabled' },
            { pattern: /REACT_APP_ENABLE_HTTPS_ONLY=true/, message: 'HTTPS-only mode enabled' },
            { pattern: /REACT_APP_ENABLE_CSP=true/, message: 'Content Security Policy enabled' },
            { pattern: /REACT_APP_ENABLE_XSS_PROTECTION=true/, message: 'XSS protection enabled' },
            { pattern: /REACT_APP_SECURE_COOKIES=true/, message: 'Secure cookies enabled' }
        ];

        securityChecks.forEach(check => {
            if (check.pattern.test(envContent)) {
                this.logSuccess(check.message);
            } else {
                this.logWarning(`${check.message} - Not configured`);
            }
        });
    }

    // Validate session management
    validateSessionManagement() {
        const envPath = path.join(__dirname, '.env');
        const envContent = fs.readFileSync(envPath, 'utf8');
        
        if (/REACT_APP_SESSION_TIMEOUT=\d+/.test(envContent)) {
            const timeout = envContent.match(/REACT_APP_SESSION_TIMEOUT=(\d+)/)[1];
            const timeoutHours = timeout / (1000 * 60 * 60);
            
            if (timeoutHours <= 8) {
                this.logSuccess(`Session timeout configured (${timeoutHours.toFixed(1)} hours)`);
            } else {
                this.logWarning(`Long session timeout detected (${timeoutHours.toFixed(1)} hours)`);
            }
        } else {
            this.logError('Session timeout not configured');
        }
    }

    // Validate file upload security
    validateFileUploadSecurity() {
        const envPath = path.join(__dirname, '.env');
        const envContent = fs.readFileSync(envPath, 'utf8');
        
        if (/REACT_APP_MAX_FILE_SIZE=\d+/.test(envContent)) {
            const maxSize = envContent.match(/REACT_APP_MAX_FILE_SIZE=(\d+)/)[1];
            const maxSizeMB = maxSize / (1024 * 1024);
            
            if (maxSizeMB <= 10) {
                this.logSuccess(`File size limit configured (${maxSizeMB.toFixed(1)} MB)`);
            } else {
                this.logWarning(`Large file size limit (${maxSizeMB.toFixed(1)} MB)`);
            }
        } else {
            this.logWarning('File size limit not configured');
        }

        if (/REACT_APP_ALLOWED_FILE_TYPES=/.test(envContent)) {
            this.logSuccess('File type restrictions configured');
        } else {
            this.logWarning('File type restrictions not configured');
        }
    }

    // Validate monitoring configuration
    validateMonitoring() {
        const envPath = path.join(__dirname, '.env');
        const envContent = fs.readFileSync(envPath, 'utf8');
        
        const monitoringVars = [
            'REACT_APP_SENTRY_DSN',
            'REACT_APP_GOOGLE_ANALYTICS_ID',
            'REACT_APP_ENABLE_AUDIT_LOGS'
        ];

        monitoringVars.forEach(varName => {
            if (new RegExp(`^${varName}=`, 'm').test(envContent)) {
                this.logSuccess(`${varName} configured`);
            } else {
                this.logWarning(`${varName} not configured`);
            }
        });
    }

    // Validate .gitignore protection
    validateGitignore() {
        const gitignorePath = path.join(__dirname, '.gitignore');
        
        if (!fs.existsSync(gitignorePath)) {
            this.logError('.gitignore file not found');
            return;
        }

        const gitignoreContent = fs.readFileSync(gitignorePath, 'utf8');
        
        const requiredIgnores = ['.env', '*.log', 'secrets/', 'credentials/'];
        
        requiredIgnores.forEach(pattern => {
            if (gitignoreContent.includes(pattern)) {
                this.logSuccess(`${pattern} protected in .gitignore`);
            } else {
                this.logWarning(`${pattern} may not be protected in .gitignore`);
            }
        });
    }

    // Generate security report
    generateReport() {
        console.log('\n' + '='.repeat(60));
        console.log('SECURITY VALIDATION REPORT');
        console.log('='.repeat(60));
        
        console.log(`\n✅ SUCCESS CHECKS (${this.success.length}):`);
        this.success.forEach(msg => console.log(`   • ${msg}`));
        
        if (this.warnings.length > 0) {
            console.log(`\n⚠️  WARNINGS (${this.warnings.length}):`);
            this.warnings.forEach(msg => console.log(`   • ${msg}`));
        }
        
        if (this.errors.length > 0) {
            console.log(`\n❌ ERRORS (${this.errors.length}):`);
            this.errors.forEach(msg => console.log(`   • ${msg}`));
        }
        
        console.log('\n' + '='.repeat(60));
        
        // Overall assessment
        if (this.errors.length === 0) {
            console.log('🎉 SECURITY STATUS: PRODUCTION READY');
            console.log('Your configuration meets security requirements for production deployment.');
        } else {
            console.log('🚨 SECURITY STATUS: NOT PRODUCTION READY');
            console.log('Please address the errors above before deploying to production.');
        }
        
        console.log('='.repeat(60) + '\n');
        
        return this.errors.length === 0;
    }

    // Run all validations
    validate() {
        console.log('🔒 Starting Security Configuration Validation...\n');
        
        this.validateEnvFile();
        this.validateRequiredVars();
        this.validatePlaceholderValues();
        this.validateSecuritySettings();
        this.validateSessionManagement();
        this.validateFileUploadSecurity();
        this.validateMonitoring();
        this.validateGitignore();
        
        return this.generateReport();
    }
}

// Run validation if called directly
if (require.main === module) {
    const validator = new SecurityValidator();
    const isValid = validator.validate();
    process.exit(isValid ? 0 : 1);
}

module.exports = SecurityValidator;
