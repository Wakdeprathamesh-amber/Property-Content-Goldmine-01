// ============================================
// Google Apps Script for Property Comparison
// ============================================
// Copy this script into your Google Sheet's Apps Script editor
// (Extensions → Apps Script)
//
// For LOCAL TESTING with ngrok:
//   1. Start local server: python run_local_server.py
//   2. Start ngrok: ngrok http 8000
//   3. Copy the ngrok HTTPS URL below
//
// For PRODUCTION:
//   Use the Render URL and production secret
// ============================================

// ============================================
// CONFIGURATION - UPDATE THESE VALUES
// ============================================

// LOCAL TESTING (with ngrok)
const RENDER_URL = 'https://5941e5d36038.ngrok-free.app/run-comparison-json';
const SHARED_SECRET = 'amber-comparison';  // Must match .env file

// PRODUCTION (uncomment when ready)
// const RENDER_URL = 'https://property-content-goldmine.onrender.com/run-comparison-json';
// const SHARED_SECRET = 'amber-comparison-secret-2024';  // Must match Render env var

// ============================================
// DO NOT EDIT BELOW THIS LINE
// ============================================

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('Amber AI')
    .addItem('🚀 Run Comparison', 'runComparison')
    .addItem('📊 Check API Health', 'checkHealth')
    .addToUi();
}

function runComparison() {
  const ui = SpreadsheetApp.getUi();
  
  const confirm = ui.alert(
    'Run Comparison',
    'Process all PENDING properties?',
    ui.ButtonSet.YES_NO
  );
  
  if (confirm !== ui.Button.YES) return;
  
  SpreadsheetApp.getActive().toast('Starting comparison...', 'Amber AI', 10);
  
  try {
    const response = UrlFetchApp.fetch(RENDER_URL, {
      method: 'post',
      contentType: 'application/json',
      payload: JSON.stringify({ secret: SHARED_SECRET }),
      headers: {
        'ngrok-skip-browser-warning': 'true'
      },
      muteHttpExceptions: true
    });
    
    const code = response.getResponseCode();
    const text = response.getContentText();
    
    if (code === 200) {
      const result = JSON.parse(text);
      ui.alert(
        '✅ Run started',
        `${result.message}\n\nWatch the Status column in Input_Properties and the V0_Comparison_Results sheet.`,
        ui.ButtonSet.OK
      );
    } else if (code === 401) {
      ui.alert('❌ Unauthorized', 'Check SHARED_SECRET matches server config.', ui.ButtonSet.OK);
    } else {
      ui.alert('❌ Error', `Status ${code}: ${text}`, ui.ButtonSet.OK);
    }
  } catch (e) {
    ui.alert('❌ Error', e.message, ui.ButtonSet.OK);
  }
}

function checkHealth() {
  const ui = SpreadsheetApp.getUi();
  const baseUrl = RENDER_URL.replace('/run-comparison-json', '');
  
  try {
    const response = UrlFetchApp.fetch(baseUrl + '/health', {
      headers: {
        'ngrok-skip-browser-warning': 'true'
      },
      muteHttpExceptions: true
    });
    if (response.getResponseCode() === 200) {
      ui.alert('✅ API Healthy', response.getContentText(), ui.ButtonSet.OK);
    } else {
      ui.alert('⚠️ Issue', `Status: ${response.getResponseCode()}`, ui.ButtonSet.OK);
    }
  } catch (e) {
    ui.alert('❌ Unreachable', 'Service may be sleeping. Try again in 30s.', ui.ButtonSet.OK);
  }
}
