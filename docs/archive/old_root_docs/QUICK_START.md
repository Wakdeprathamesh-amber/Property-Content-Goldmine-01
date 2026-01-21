# 🚀 Quick Start: ngrok Setup (5 Minutes)

## Step 1: Start Local Server

**Terminal 1:**
```bash
cd "/Users/amberuser/Desktop/Property Content Goldmine/AI-POC-s"
python run_local_server.py
```

✅ You should see: `Starting Local FastAPI Server` on port 8000

---

## Step 2: Start ngrok

**Terminal 2 (NEW terminal window):**
```bash
ngrok http 8000
```

✅ You'll see something like:
```
Forwarding   https://abc123-def456.ngrok-free.app -> http://localhost:8000
```

**📋 COPY THIS URL:** `https://abc123-def456.ngrok-free.app`

---

## Step 3: Update Google Apps Script

1. Open your Google Sheet
2. Go to **Extensions** → **Apps Script**
3. Find this line:
   ```javascript
   const RENDER_URL = 'https://YOUR-NGROK-URL.ngrok-free.app/run-comparison-json';
   ```
4. Replace `YOUR-NGROK-URL.ngrok-free.app` with your actual ngrok URL

**Example:**
```javascript
const RENDER_URL = 'https://abc123-def456.ngrok-free.app/run-comparison-json';
```

5. **Save** the script (💾 or Cmd+S)
6. **Reload** the Google Sheet

---

## Step 4: Test It!

1. In Google Sheets, click **Amber AI** → **Run Comparison**
2. Click **Yes**
3. Watch the Status column update!

---

## ⚠️ Important

- **ngrok URL changes** every time you restart ngrok
- If you restart ngrok, update the Google Apps Script with the new URL
- Keep both terminals open while testing

---

## 🛑 To Stop

- Press `Ctrl+C` in both terminals
