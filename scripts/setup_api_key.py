"""Script to help apply for and get PseudoGram API key."""
import httpx
import sys


def apply_for_key(name: str, email: str, phone: str, linkedin: str, whatsapp: str = None):
    """Apply for API key."""
    print("Applying for API key...")
    
    payload = {
        "name": name,
        "email": email,
        "phone": phone,
        "linkedin_url": linkedin
    }
    
    if whatsapp:
        payload["whatsapp"] = whatsapp
    
    response = httpx.post(
        "https://pseudogram-api.onrender.com/v1/apply",
        json=payload,
        timeout=30.0
    )
    
    if response.status_code == 200:
        print("✓ Application submitted successfully")
        return True
    else:
        print(f"✗ Error applying: {response.status_code}")
        print(response.text)
        return False


def get_api_key(email: str):
    """Get API key after applying."""
    print("\nGetting API key...")
    
    response = httpx.post(
        "https://pseudogram-api.onrender.com/v1/keygen",
        json={"email": email},
        timeout=30.0
    )
    
    if response.status_code == 200:
        data = response.json()
        api_key = data.get("api_key")
        print("\n" + "="*60)
        print("SUCCESS!")
        print("="*60)
        print(f"\nYour API Key: {api_key}")
        print(f"\nAdd this to your .env file:")
        print(f"PSEUDOGRAM_API_KEY={api_key}")
        print("="*60)
        return api_key
    elif response.status_code == 403:
        print("✗ Application not found. Please apply first.")
        return None
    else:
        print(f"✗ Error getting key: {response.status_code}")
        print(response.text)
        return None


def main():
    """Interactive setup."""
    print("PseudoGram API Key Setup")
    print("="*60)
    print("\nThis will help you apply for and retrieve your API key.")
    print("\nDo you want to:")
    print("1. Apply for a new key")
    print("2. Retrieve existing key")
    
    choice = input("\nChoice (1 or 2): ").strip()
    
    if choice == "1":
        print("\nPlease provide your details:")
        name = input("Name: ").strip()
        email = input("Email: ").strip()
        phone = input("Phone (+91...): ").strip()
        linkedin = input("LinkedIn URL: ").strip()
        whatsapp = input("WhatsApp (press Enter if same as phone): ").strip()
        
        if not whatsapp:
            whatsapp = None
        
        if apply_for_key(name, email, phone, linkedin, whatsapp):
            print("\nNow attempting to get your key...")
            get_api_key(email)
    
    elif choice == "2":
        email = input("\nEmail: ").strip()
        get_api_key(email)
    
    else:
        print("Invalid choice")
        sys.exit(1)


if __name__ == "__main__":
    main()
