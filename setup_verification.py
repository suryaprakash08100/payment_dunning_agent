"""
Setup verification script for Dunning Agent

Run this to verify your setup is correct before using the agent.
"""
import sys


def check_imports():
    """Check if all required packages are installed"""
    print("Checking required packages...")
    
    required_packages = {
        "agno": "Agno AI framework",
        "dotenv": "python-dotenv",
        "stripe": "Stripe SDK",
        "requests": "HTTP requests",
        "pydantic": "Data validation",
        "fastapi": "FastAPI web framework",
        "sqlalchemy": "Database ORM",
        "twilio": "Twilio SDK (for WhatsApp)",
        "sendgrid": "SendGrid SDK (for Email)"
    }
    
    missing = []
    for package, description in required_packages.items():
        try:
            __import__(package)
            print(f"✓ {package} ({description})")
        except ImportError:
            print(f"✗ {package} ({description}) - MISSING")
            missing.append(package)
    
    if missing:
        print(f"\n⚠ Missing packages: {', '.join(missing)}")
        print("Install them with: pip install -r requirements.txt")
        return False
    else:
        print("\n✓ All required packages are installed!")
        return True


def check_config():
    """Check if configuration is set up"""
    print("\nChecking configuration...")
    
    try:
        from config import settings
        
        config_items = {
            "Agno API Key": settings.agno_api_key,
            "Stripe API Key": settings.stripe_api_key,
            "Square Access Token": settings.square_access_token,
            "Razorpay Key ID": settings.razorpay_key_id,
            "Twilio Account SID": settings.twilio_account_sid,
            "SendGrid API Key": settings.sendgrid_api_key,
        }
        
        configured = []
        missing = []
        
        for item, value in config_items.items():
            if value:
                print(f"✓ {item}")
                configured.append(item)
            else:
                print(f"✗ {item} - Not configured")
                missing.append(item)
        
        if missing:
            print(f"\n⚠ Missing configuration for: {', '.join(missing)}")
            print("Update your .env file with the required credentials")
            return False
        else:
            print("\n✓ All configuration is set!")
            return True
            
    except Exception as e:
        print(f"✗ Error checking configuration: {e}")
        return False


def check_database():
    """Check if database can be initialized"""
    print("\nChecking database...")
    
    try:
        from tools.kpi_tools import kpi_tools
        print("✓ Database tools initialized")
        return True
    except Exception as e:
        print(f"✗ Error initializing database: {e}")
        return False


def main():
    """Run all verification checks"""
    print("=" * 50)
    print("Dunning Agent Setup Verification")
    print("=" * 50)
    
    checks = [
        ("Package Imports", check_imports),
        ("Configuration", check_config),
        ("Database", check_database)
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"✗ Error in {name}: {e}")
            results.append((name, False))
    
    print("\n" + "=" * 50)
    print("Verification Summary")
    print("=" * 50)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status} - {name}")
    
    all_passed = all(result for _, result in results)
    
    if all_passed:
        print("\n✓ All checks passed! You're ready to use the Dunning Agent.")
        return 0
    else:
        print("\n⚠ Some checks failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

