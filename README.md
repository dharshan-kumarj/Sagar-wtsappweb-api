# WhatsApp Web API

A simple REST API to send WhatsApp messages using WhatsApp Web automation with Playwright.

## Features

- 📱 QR Code authentication (scan once, stay logged in)
- 📤 Send messages to any phone number
- 🔄 Session persistence (no need to re-scan QR after restart)
- 🚀 Fast and lightweight

---

## Prerequisites

- Python 3.9+
- Linux/WSL environment (recommended)

---

## Installation

### 1. Clone the repository

```bash
cd ~/projects
git clone <your-repo-url> sagar-wtsapp-api
cd sagar-wtsapp-api
```

### 2. Create virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright browser

```bash
playwright install chromium
```

If you encounter permission issues, also run:

```bash
playwright install-deps chromium
```

---

## Running the API

### Start the server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`

---

## First Time Setup - Link WhatsApp

1. **Start the server** (see above)

2. **Open QR page in browser:**
   ```
   http://localhost:8000/qr
   ```

3. **Scan the QR code:**
   - Open WhatsApp on your phone
   - Go to **Settings → Linked Devices → Link a Device**
   - Scan the QR code displayed on the webpage

4. **Wait for confirmation:**
   - The page will show "✅ WhatsApp Web is ready!" when logged in

5. **Start sending messages!**

> **Note:** Your session is saved in the `whatsapp_session/` folder. You won't need to scan again unless you logout or delete this folder.

---

## API Endpoints

### Health Check

```http
GET /
```

**Response:**
```json
{
  "status": "running",
  "message": "WhatsApp API is running. Open /qr to scan QR code."
}
```

---

### QR Code Page

```http
GET /qr
```

Opens an HTML page with auto-refreshing QR code for WhatsApp login.

---

### Check Login Status

```http
GET /status
```

**Response (logged in):**
```json
{
  "status": "logged_in",
  "message": "✅ WhatsApp Web is ready!"
}
```

**Response (not logged in):**
```json
{
  "status": "waiting_for_qr",
  "message": "⏳ Please scan QR code"
}
```

---

### Send Message

```http
POST /send-message
Content-Type: application/json

{
  "phone_no": "919876543210",
  "message": "Hello from WhatsApp API!"
}
```

**Parameters:**
| Field | Type | Description |
|-------|------|-------------|
| `phone_no` | string | Phone number with country code (no + sign) |
| `message` | string | Message to send |

**Example with country codes:**
- India: `919876543210` (91 + phone number)
- USA: `12025551234` (1 + phone number)
- UK: `447911123456` (44 + phone number)

**Response (success):**
```json
{
  "status": "success",
  "message": "Message sent to 919876543210"
}
```

**Response (error):**
```json
{
  "detail": "Phone number not on WhatsApp: 919876543210"
}
```

---

## Example Usage

### Using cURL

```bash
curl -X POST http://localhost:8000/send-message \
  -H "Content-Type: application/json" \
  -d '{"phone_no": "919876543210", "message": "Hello!"}'
```

### Using Python

```python
import requests

response = requests.post(
    "http://localhost:8000/send-message",
    json={
        "phone_no": "919876543210",
        "message": "Hello from Python!"
    }
)
print(response.json())
```

### Using JavaScript

```javascript
fetch('http://localhost:8000/send-message', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    phone_no: '919876543210',
    message: 'Hello from JavaScript!'
  })
})
.then(res => res.json())
.then(data => console.log(data));
```

---

## API Documentation

FastAPI provides automatic interactive documentation:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## Troubleshooting

### QR code not showing
- Wait a few seconds and refresh the `/qr` page
- Make sure the server started without errors

### Message not sending
- Ensure you're logged in (check `/status`)
- Verify phone number includes country code
- Make sure the recipient has WhatsApp

### Session expired
- Delete the `whatsapp_session/` folder
- Restart the server
- Scan QR code again

### Timeout errors
- WhatsApp Web may be slow to load
- Try restarting the server

---

## Project Structure

```
sagar-wtsapp-api/
├── main.py              # Main FastAPI application
├── requirements.txt     # Python dependencies
├── README.md           # This file
└── whatsapp_session/   # Browser session data (auto-created)
```

---

## Important Notes

⚠️ **Disclaimer:** This tool automates WhatsApp Web. Use responsibly and follow WhatsApp's Terms of Service. Excessive automated messaging may result in your account being banned.

---

## License

MIT License
