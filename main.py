from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from playwright.async_api import async_playwright
from contextlib import asynccontextmanager
import asyncio
import os

# Global browser and page instances
browser = None
page = None
playwright_instance = None


async def init_whatsapp():
    """Initialize WhatsApp Web browser session"""
    global browser, page, playwright_instance
    
    playwright_instance = await async_playwright().start()
    
    # Launch browser with user data directory to persist session
    user_data_dir = os.path.join(os.getcwd(), "whatsapp_session")
    
    browser = await playwright_instance.chromium.launch_persistent_context(
        user_data_dir=user_data_dir,
        headless=True,
        args=['--no-sandbox', '--disable-setuid-sandbox', '--disable-gpu']
    )
    
    page = await browser.new_page()
    
    # Set a realistic user agent
    await page.set_extra_http_headers({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    })
    
    # Use 'load' instead of 'networkidle' to avoid timeout
    await page.goto("https://web.whatsapp.com", wait_until="load", timeout=60000)
    
    # Wait for page to fully load
    await asyncio.sleep(5)
    
    print("WhatsApp Web initialized. Check /qr endpoint for QR code if not logged in.")


async def close_whatsapp():
    """Close browser session"""
    global browser, playwright_instance
    if browser:
        await browser.close()
    if playwright_instance:
        await playwright_instance.stop()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    await init_whatsapp()
    yield
    await close_whatsapp()


app = FastAPI(lifespan=lifespan)


class MessageRequest(BaseModel):
    phone_no: str  # Phone number with country code (e.g., "919876543210")
    message: str


@app.get("/")
async def root():
    return {"message": "WhatsApp API is running. Scan QR at /qr if not logged in."}


@app.get("/refresh")
async def refresh_page():
    """Refresh WhatsApp Web page"""
    global page
    
    if not page:
        raise HTTPException(status_code=500, detail="Browser not initialized")
    
    await page.goto("https://web.whatsapp.com", wait_until="load", timeout=60000)
    await asyncio.sleep(5)
    
    return {"status": "refreshed", "message": "Page refreshed. Check /qr or /status"}


@app.get("/screenshot")
async def get_screenshot():
    """Get a screenshot of current page state for debugging"""
    global page
    
    if not page:
        raise HTTPException(status_code=500, detail="Browser not initialized")
    
    screenshot_path = os.path.join(os.getcwd(), "debug_screenshot.png")
    await page.screenshot(path=screenshot_path, full_page=True)
    
    return FileResponse(screenshot_path, media_type="image/png")


@app.get("/qr")
async def get_qr_code():
    """
    Get QR code image for WhatsApp Web login.
    Scan this QR code with your WhatsApp mobile app.
    """
    global page
    
    if not page:
        raise HTTPException(status_code=500, detail="Browser not initialized")
    
    try:
        # DON'T refresh - just wait for QR to be visible
        # Refreshing causes a new QR which expires quickly
        
        # Wait a moment for QR to be fully rendered
        await asyncio.sleep(1)
        
        # Try multiple selectors for QR code
        qr_selectors = [
            'canvas',
            '[data-testid="qrcode"]',
            'div[data-ref] canvas',
        ]
        
        for selector in qr_selectors:
            try:
                qr_element = await page.wait_for_selector(selector, timeout=5000)
                if qr_element:
                    qr_path = os.path.join(os.getcwd(), "qr_code.png")
                    # Take high quality screenshot
                    await qr_element.screenshot(path=qr_path, type="png")
                    return FileResponse(qr_path, media_type="image/png")
            except:
                continue
        
        # If no QR found, take full screenshot
        screenshot_path = os.path.join(os.getcwd(), "page_screenshot.png")
        await page.screenshot(path=screenshot_path, full_page=True)
        return FileResponse(screenshot_path, media_type="image/png", filename="page_state.png")
        
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/qr-page")
async def get_qr_page():
    """
    Returns an HTML page that auto-refreshes the QR code every 2 seconds.
    Open this in browser and scan from there.
    """
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>WhatsApp QR Code</title>
        <style>
            body {
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                min-height: 100vh;
                margin: 0;
                background: #111b21;
                color: white;
                font-family: Arial, sans-serif;
            }
            h1 { color: #25D366; }
            img { 
                max-width: 300px; 
                border: 4px solid #25D366;
                border-radius: 10px;
            }
            p { color: #aaa; }
        </style>
    </head>
    <body>
        <h1>📱 Scan QR Code</h1>
        <p>Open WhatsApp → Settings → Linked Devices → Link a Device</p>
        <img id="qr" src="/qr" alt="QR Code">
        <p>QR refreshes automatically every 3 seconds</p>
        <p id="status">Checking status...</p>
        <script>
            // Refresh QR image every 3 seconds
            setInterval(() => {
                document.getElementById('qr').src = '/qr?' + new Date().getTime();
            }, 3000);
            
            // Check login status every 2 seconds
            setInterval(async () => {
                try {
                    const res = await fetch('/status');
                    const data = await res.json();
                    document.getElementById('status').textContent = data.message;
                    if (data.status === 'logged_in') {
                        document.getElementById('status').textContent = '✅ ' + data.message;
                        document.getElementById('status').style.color = '#25D366';
                    }
                } catch(e) {}
            }, 2000);
        </script>
    </body>
    </html>
    """
    from fastapi.responses import HTMLResponse
    return HTMLResponse(content=html_content)


@app.get("/status")
async def check_status():
    """Check if WhatsApp Web is logged in"""
    global page
    
    if not page:
        raise HTTPException(status_code=500, detail="Browser not initialized")
    
    try:
        # Multiple selectors that indicate logged in state
        logged_in_selectors = [
            '[data-testid="chat-list-search"]',
            '[data-testid="chat-list"]',
            '#side',
            '[data-testid="default-user"]',
            'div[data-testid="cell-frame-container"]'
        ]
        
        for selector in logged_in_selectors:
            try:
                element = await page.wait_for_selector(selector, timeout=3000)
                if element:
                    return {"status": "logged_in", "message": "WhatsApp Web is ready"}
            except:
                continue
        
        # Check for QR code (means not logged in)
        qr_selectors = ['canvas', '[data-testid="qrcode"]']
        for selector in qr_selectors:
            try:
                qr = await page.wait_for_selector(selector, timeout=3000)
                if qr:
                    return {"status": "waiting_for_qr", "message": "Please scan QR code at /qr endpoint"}
            except:
                continue
        
        # Check page title
        title = await page.title()
        if "WhatsApp" in title:
            return {"status": "loading", "message": "WhatsApp is loading, please wait..."}
        
        return {"status": "unknown", "message": "Check /screenshot for page state"}
        
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/send-message")
async def send_whatsapp_message(request: MessageRequest):
    """
    Send WhatsApp message to a phone number.
    Make sure to scan the QR code first at /qr endpoint.
    """
    global page
    
    if not page:
        raise HTTPException(status_code=500, detail="Browser not initialized")
    
    phone = request.phone_no.lstrip("+")
    message = request.message
    
    try:
        # Navigate to chat using wa.me link - use 'load' instead of 'networkidle'
        url = f"https://web.whatsapp.com/send?phone={phone}&text={message}"
        await page.goto(url, wait_until="load", timeout=60000)
        
        # Wait for page to stabilize
        await asyncio.sleep(8)
        
        # Check if there's an "invalid phone" popup
        try:
            invalid_popup = await page.query_selector('div[data-testid="popup-contents"]')
            if invalid_popup:
                popup_text = await invalid_popup.inner_text()
                if "invalid" in popup_text.lower() or "not on whatsapp" in popup_text.lower():
                    raise HTTPException(status_code=400, detail=f"Invalid phone number or not on WhatsApp: {phone}")
        except HTTPException:
            raise
        except:
            pass
        
        # Multiple selectors for message input box
        input_selectors = [
            '[data-testid="conversation-compose-box-input"]',
            'div[contenteditable="true"][data-tab="10"]',
            'footer div[contenteditable="true"]',
            'div[title="Type a message"]',
            '#main footer div[contenteditable="true"]',
            'div[role="textbox"]'
        ]
        
        input_box = None
        for selector in input_selectors:
            try:
                input_box = await page.wait_for_selector(selector, timeout=15000)
                if input_box:
                    break
            except:
                continue
        
        if not input_box:
            # Take screenshot for debugging
            await page.screenshot(path="error_screenshot.png")
            raise HTTPException(status_code=500, detail="Could not find message input. Check /screenshot")
        
        # Click on input and type message (in case URL encoding didn't work)
        await input_box.click()
        await asyncio.sleep(1)
        
        # Multiple selectors for send button
        send_selectors = [
            '[data-testid="send"]',
            'button[aria-label="Send"]',
            'span[data-icon="send"]',
            '[aria-label="Send"]'
        ]
        
        send_button = None
        for selector in send_selectors:
            try:
                send_button = await page.wait_for_selector(selector, timeout=5000)
                if send_button:
                    break
            except:
                continue
        
        if send_button:
            await send_button.click()
            await asyncio.sleep(2)
            
            return {
                "status": "success",
                "message": f"Message sent to {phone}"
            }
        else:
            # Try pressing Enter as fallback
            await page.keyboard.press("Enter")
            await asyncio.sleep(2)
            
            return {
                "status": "success",
                "message": f"Message sent to {phone} (via Enter key)"
            }
        
    except HTTPException:
        raise
    except Exception as e:
        # Take screenshot on error
        try:
            await page.screenshot(path="error_screenshot.png")
        except:
            pass
        raise HTTPException(status_code=500, detail=f"Failed to send message: {str(e)}")
