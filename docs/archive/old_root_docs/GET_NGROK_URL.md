# How to Get Your ngrok URL

## From the ngrok Terminal

Look at your ngrok terminal window. You should see a line like:

```
Forwarding   https://5941e5d36038.ngrok-free.app -> http://localhost:8000
```

**The full URL you need is:** `https://5941e5d36038.ngrok-free.app`

(Your URL might be slightly different - copy the complete URL from the "Forwarding" line)

---

## Alternative: Check ngrok Web Interface

1. Open your browser
2. Go to: `http://127.0.0.1:4040`
3. You'll see the ngrok dashboard
4. Copy the HTTPS URL shown there

---

## Update Google Apps Script

Once you have the full URL, update line 21 in your Google Apps Script:

```javascript
const RENDER_URL = 'https://5941e5d36038.ngrok-free.app/run-comparison-json';
```

**Important:** Make sure to add `/run-comparison-json` at the end!
