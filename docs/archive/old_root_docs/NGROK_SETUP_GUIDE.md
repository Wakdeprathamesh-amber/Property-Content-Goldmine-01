# Quick Start: ngrok Setup Guide

Step-by-step instructions to test the API locally using ngrok.

---

## Prerequisites

1. **Python dependencies installed:**
   ```bash
   pip install -r requirements.txt
   ```

2. **ngrok installed:**
   ```bash
   # macOS
   brew install ngrok
   
   # Or download from: https://ngrok.com/download
   # Then unzip and add to PATH
   ```

3. **Google Sheets credentials configured** (service account JSON file)

---

## Step-by-Step Instructions

### Step 1: Create/Update .env File

Create a `.env` file in the project root (if it doesn't exist):

```bash
# In project root directory
cat > .env << EOF
SPREADSHEET_NAME=Property_Comparison_Data_DEV
SHARED_SECRET=amber-comparison
EOF
```

Or manually create `.env` with:
```env
SPREADSHEET_NAME=Property_Comparison_Data_DEV
SHARED_SECRET=amber-comparison
```

---

### Step 2: Start Local Server

Open **Terminal 1** and run:

```bash
cd "/Users/amberuser/Desktop/Property Content Goldmine/AI-POC-s"
python run_local_server.py
```

You should see:
```
Starting Local FastAPI Server
Host: 0.0.0.0
Port: 8000
...
```

**Keep this terminal open** - the server is now running at `http://localhost:8000`

---

### Step 3: Start ngrok Tunnel

Open **Terminal 2** (new terminal window) and run:

```bash
ngrok http 8000
```

You'll see output like:
```
Session Status                online
Account                       Your Name (Plan: Free)
Version                       3.x.x
Region                        United States (us)
Latency                       -
Web Interface                 http://127.0.0.1:4040
Forwarding                    https://abc123-def456.ngrok-free.app -> http://localhost:8000

Connections                   ttl     opn     rt1     rt5     p50     p90
                              0       0       0.00    0.00    0.00    0.00
```

**Copy the HTTPS URL** from the "Forwarding" line:
- Example: `https://abc123-def456.ngrok-free.app`

**Keep this terminal open** - ngrok is now forwarding requests to your local server.

---

### Step 4: Test the Endpoint (Optional)

Test that everything works:

```bash
# Test health endpoint
curl https://YOUR-NGROK-URL.ngrok-free.app/health

# Test comparison endpoint (replace YOUR-NGROK-URL with your actual URL)
curl -X POST https://YOUR-NGROK-URL.ngrok-free.app/run-comparison-json \
  -H "Content-Type: application/json" \
  -d '{"secret": "amber-comparison"}'
```

You should get a response like:
```json
{"ok":true,"message":"Run started in background. Check Status / error_message columns and V0_Comparison_Results."}
```

---

### Step 5: Update Google Apps Script

1. **Open your Google Sheet**
   - Go to the Google Sheet with your property data

2. **Open Apps Script Editor**
   - Click **Extensions** → **Apps Script**

3. **Update the Script**
   - Replace the `RENDER_URL` with your ngrok URL
   - The URL should end with `/run-comparison-json`

   ```javascript
   // LOCAL TESTING (with ngrok)
   const RENDER_URL = 'https://YOUR-NGROK-URL.ngrok-free.app/run-comparison-json';
   const SHARED_SECRET = 'amber-comparison';
   ```

   **Example:**
   ```javascript
   const RENDER_URL = 'https://abc123-def456.ngrok-free.app/run-comparison-json';
   const SHARED_SECRET = 'amber-comparison';
   ```

4. **Save the Script**
   - Click **Save** (💾 icon or Cmd+S)
   - Give it a name if prompted (e.g., "Amber AI Comparison")

5. **Reload the Google Sheet**
   - Go back to your Google Sheet
   - Refresh the page (F5 or Cmd+R)

---

### Step 6: Test from Google Sheets

1. **Open the Menu**
   - In your Google Sheet, you should see **"Amber AI"** in the menu bar

2. **Run Comparison**
   - Click **Amber AI** → **Run Comparison**
   - Click **Yes** when prompted

3. **Check Status**
   - Watch the **Status** column in `Input_Properties` sheet
   - Status will change: PENDING → SCRAPING → EXTRACTING → COMPARING → DONE
   - Check `V0_Comparison_Results` sheet (or `V0_Amber_vs_UHomes`, etc.) for results

4. **Check Server Logs**
   - Look at **Terminal 1** (where server is running) for detailed logs
   - Look at **Terminal 2** (ngrok) for HTTP request logs

---

## Important Notes

### ⚠️ ngrok URL Changes

**Free ngrok URLs change every time you restart ngrok!**

- If you restart ngrok, you'll get a new URL
- You must update the Google Apps Script with the new URL
- **Solution:** Use ngrok paid plan for static domains, or keep ngrok running

### 🔄 Restarting ngrok

If you need to restart ngrok:

1. Stop ngrok (Ctrl+C in Terminal 2)
2. Start ngrok again: `ngrok http 8000`
3. Copy the new URL
4. Update Google Apps Script with new URL
5. Save and reload Google Sheet

### 🛑 Stopping the Server

To stop everything:

1. **Stop ngrok:** Press `Ctrl+C` in Terminal 2
2. **Stop server:** Press `Ctrl+C` in Terminal 1

---

## Troubleshooting

### "Connection refused" or "Tunnel not found"
- Make sure the local server is running (Terminal 1)
- Make sure ngrok is running (Terminal 2)
- Check that ngrok is pointing to port 8000: `ngrok http 8000`

### "401 Unauthorized" error
- Check that `SHARED_SECRET` in `.env` matches the secret in Google Apps Script
- Default is `amber-comparison` for local testing

### "Service may be sleeping"
- This happens if ngrok is not running
- Start ngrok again: `ngrok http 8000`
- Update the URL in Google Apps Script

### Server crashes
- Check Terminal 1 for error messages
- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Verify Google Sheets credentials are set up correctly

### ngrok shows "Your account is limited"
- Free ngrok has connection limits
- Wait a few minutes and try again
- Or sign up for ngrok paid plan

---

## Quick Reference

### Terminal 1 (Server)
```bash
cd "/Users/amberuser/Desktop/Property Content Goldmine/AI-POC-s"
python run_local_server.py
```

### Terminal 2 (ngrok)
```bash
ngrok http 8000
```

### Google Apps Script URL Format
```javascript
const RENDER_URL = 'https://YOUR-NGROK-URL.ngrok-free.app/run-comparison-json';
```

### Test Command
```bash
curl https://YOUR-NGROK-URL.ngrok-free.app/health
```

---

## Next Steps

Once local testing works:
1. Test with a few PENDING properties
2. Verify results appear in Google Sheets
3. Check logs for any errors
4. When ready, deploy to Render and update Google Apps Script with production URL
