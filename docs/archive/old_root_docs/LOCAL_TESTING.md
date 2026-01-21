# Local Testing with ngrok

This guide explains how to test the Property Comparison API locally using ngrok, so you can trigger it from Google Sheets just like in production.

## Prerequisites

1. **Python dependencies installed:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Google Sheets credentials configured:**
   - Service account JSON file set up
   - See `docs/04_GOOGLE_SHEETS.md` for details

3. **ngrok installed:**
   ```bash
   # macOS
   brew install ngrok
   
   # Or download from https://ngrok.com/download
   ```

## Quick Start

### Step 1: Configure Environment

Create a `.env` file (copy from `.env.example`):
```bash
cp .env.example .env
```

Edit `.env` and set:
```env
SPREADSHEET_NAME=Property_Comparison_Data_DEV
SHARED_SECRET=amber-comparison
```

### Step 2: Start Local Server

Run the local server:
```bash
python run_local_server.py
```

You should see:
```
Starting Local FastAPI Server
Host: 0.0.0.0
Port: 8000
...
```

The server is now running at `http://localhost:8000`

### Step 3: Start ngrok Tunnel

In a **new terminal window**, start ngrok:
```bash
ngrok http 8000
```

You'll see output like:
```
Forwarding   https://abc123-def456.ngrok-free.app -> http://localhost:8000
```

**Copy the HTTPS URL** (e.g., `https://abc123-def456.ngrok-free.app`)

> **Note:** Free ngrok URLs change each time you restart ngrok. For testing, you can use a free ngrok account with a static domain, or update your Google Apps Script each time.

### Step 4: Update Google Apps Script

1. Open your Google Sheet
2. Go to **Extensions → Apps Script**
3. Update the `RENDER_URL` in the script:

```javascript
// For local testing with ngrok
const RENDER_URL = 'https://abc123-def456.ngrok-free.app/run-comparison-json';
const SHARED_SECRET = 'amber-comparison';  // Must match .env file
```

4. Save the script
5. Reload the Google Sheet

### Step 5: Test

1. In Google Sheets, go to **Amber AI → Run Comparison**
2. Click **Yes** when prompted
3. Check the server terminal for logs
4. Check Google Sheets for status updates

## Testing Endpoints

### Health Check
```bash
curl http://localhost:8000/health
```

Or via ngrok:
```bash
curl https://your-ngrok-url.ngrok-free.app/health
```

### Run Comparison (via curl)
```bash
curl -X POST https://your-ngrok-url.ngrok-free.app/run-comparison-json \
  -H "Content-Type: application/json" \
  -d '{"secret": "amber-comparison"}'
```

## Troubleshooting

### ngrok shows "Tunnel not found"
- Make sure the local server is running on port 8000
- Check that ngrok is pointing to the correct port: `ngrok http 8000`

### "401 Unauthorized" error
- Check that `SHARED_SECRET` in `.env` matches the secret in Google Apps Script
- Default is `amber-comparison` for local testing

### "Connection refused" from Google Sheets
- Make sure ngrok is running and the URL is correct
- Free ngrok URLs expire when you close ngrok - restart and update the URL

### Server crashes or errors
- Check the terminal running `run_local_server.py` for error messages
- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Verify Google Sheets credentials are set up correctly

### ngrok free tier limitations
- Free ngrok URLs change on restart
- Consider ngrok paid plan for static domains
- Or use a service like `localtunnel` as an alternative

## Alternative: localtunnel

If you prefer an alternative to ngrok:

```bash
# Install
npm install -g localtunnel

# Start tunnel
lt --port 8000

# Use the provided URL in Google Apps Script
```

## Production vs Local

| Setting | Production (Render) | Local (ngrok) |
|---------|-------------------|---------------|
| URL | `https://property-content-goldmine.onrender.com` | `https://abc123.ngrok-free.app` |
| Secret | Set in Render env vars | Set in `.env` file |
| Spreadsheet | `Property_Comparison_Data` | `Property_Comparison_Data_DEV` |

## Next Steps

Once local testing works:
1. Test with a few PENDING properties
2. Verify results appear in Google Sheets
3. Check logs for any errors
4. When ready, deploy to Render and update Google Apps Script with production URL
