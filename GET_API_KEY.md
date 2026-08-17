# How to Get Your PseudoGram API Key

## Option 1: Using Web Browser (Easiest)

### Step 1: Apply for API Key

Open your browser and go to a REST client or use curl/PowerShell:

**URL**: `https://pseudogram-api.onrender.com/v1/apply`

**Method**: POST

**Body** (JSON):
```json
{
  "name": "Your Full Name",
  "email": "your.email@example.com",
  "phone": "+91XXXXXXXXXX",
  "linkedin_url": "https://linkedin.com/in/your-profile",
  "whatsapp": "+91XXXXXXXXXX"
}
```

**Note**: If `whatsapp` is same as `phone`, you can omit it.

### Step 2: Get Your API Key

After applying (wait 1-2 minutes), make another request:

**URL**: `https://pseudogram-api.onrender.com/v1/keygen`

**Method**: POST

**Body** (JSON):
```json
{
  "email": "your.email@example.com"
}
```

**Response**:
```json
{
  "api_key": "your_api_key_here",
  "email": "your.email@example.com"
}
```

**Save the API key!**

---

## Option 2: Using PowerShell (Windows)

### Step 1: Apply
```powershell
$body = @{
    name = "Your Full Name"
    email = "your.email@example.com"
    phone = "+91XXXXXXXXXX"
    linkedin_url = "https://linkedin.com/in/your-profile"
    whatsapp = "+91XXXXXXXXXX"
} | ConvertTo-Json

Invoke-RestMethod -Uri "https://pseudogram-api.onrender.com/v1/apply" `
    -Method POST `
    -Body $body `
    -ContentType "application/json"
```

### Step 2: Get Key (wait 1-2 minutes after Step 1)
```powershell
$body = @{
    email = "your.email@example.com"
} | ConvertTo-Json

$response = Invoke-RestMethod -Uri "https://pseudogram-api.onrender.com/v1/keygen" `
    -Method POST `
    -Body $body `
    -ContentType "application/json"

Write-Host "Your API Key: $($response.api_key)"
```

---

## Option 3: Using curl (Mac/Linux/Git Bash)

### Step 1: Apply
```bash
curl -X POST https://pseudogram-api.onrender.com/v1/apply \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Your Full Name",
    "email": "your.email@example.com",
    "phone": "+91XXXXXXXXXX",
    "linkedin_url": "https://linkedin.com/in/your-profile"
  }'
```

### Step 2: Get Key (wait 1-2 minutes)
```bash
curl -X POST https://pseudogram-api.onrender.com/v1/keygen \
  -H "Content-Type: application/json" \
  -d '{"email": "your.email@example.com"}'
```

---

## After Getting Your API Key

1. **Create .env file**:
```bash
copy .env.example .env
```

2. **Edit .env file** and add:
```
PSEUDOGRAM_API_KEY=your_api_key_here
```

3. **Continue with setup**:
```bash
pip install -r requirements.txt
python -m app.db_init
pytest tests/ -v
```

---

## Troubleshooting

**Error: 403 Forbidden**
- You haven't applied yet. Do Step 1 first, wait 1-2 minutes, then do Step 2.

**Error: Application not found**
- Wait a bit longer (2-3 minutes) after applying.
- Make sure you're using the exact same email in both steps.

**Error: Invalid request**
- Check your JSON format is correct.
- Make sure phone number includes country code (+91 for India).
- LinkedIn URL should be complete (https://linkedin.com/in/...).

---

## Quick Copy-Paste Template

**Replace these with your actual information:**
- `Your Full Name` → Your actual name
- `your.email@example.com` → Your email
- `+91XXXXXXXXXX` → Your phone number with country code
- `https://linkedin.com/in/your-profile` → Your LinkedIn URL

Then use Option 2 (PowerShell) above!
