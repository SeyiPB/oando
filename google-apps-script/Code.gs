const SHEET_ID = '1nWZs7FDAuMd32XCfLOLn_sJmfECBxOZaUTchQihKGR0';
const CANDIDATE_SHEET = 'candidates';
const GUIDE_SHEET = 'guide_leads';

const CANDIDATE_HEADERS = [
  'submitted_at', 'name', 'email', 'phone', 'gender', 'track', 'stage',
  'state', 'business_interests', 'intent', 'contact_consent',
  'terms_accepted', 'terms_version'
];

const GUIDE_HEADERS = [
  'submitted_at', 'name', 'email', 'phone', 'location', 'role',
  'acquisition_stage', 'primary_interest', 'contact_consent', 'source'
];

function doPost(e) {
  try {
    const body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    const submissionType = String(body.submission_type || 'cohort_application').trim();

    if (submissionType === 'guide_access') {
      return storeGuideLead(body);
    }
    if (submissionType === 'cohort_application') {
      return storeCohortApplication(body);
    }

    return jsonResponse({ ok: false, error: 'Unsupported submission type' });
  } catch (error) {
    return jsonResponse({ ok: false, error: error.message || 'Submission failed' });
  }
}

function storeGuideLead(body) {
  const row = GUIDE_HEADERS.map((field) => clean(body[field]));
  if (!row[1] || !row[2] || !row[5] || !row[6] || !row[7] || row[8] !== 'yes') {
    return jsonResponse({ ok: false, error: 'Missing required guide fields' });
  }
  appendLocked(GUIDE_SHEET, GUIDE_HEADERS, row);
  return jsonResponse({ ok: true });
}

function storeCohortApplication(body) {
  const row = CANDIDATE_HEADERS.map((field) => clean(body[field]));
  if (!row[1] || !row[2] || !row[5] || !row[7] || !row[8] || !row[9] || row[10] !== 'yes' || row[11] !== 'yes') {
    return jsonResponse({ ok: false, error: 'Missing required application fields' });
  }
  appendLocked(CANDIDATE_SHEET, CANDIDATE_HEADERS, row);
  return jsonResponse({ ok: true });
}

function appendLocked(sheetName, headers, row) {
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const spreadsheet = SpreadsheetApp.openById(SHEET_ID);
    const sheet = spreadsheet.getSheetByName(sheetName) || spreadsheet.insertSheet(sheetName);
    const currentHeaders = sheet.getRange(1, 1, 1, headers.length).getValues()[0];
    const needsHeaders = headers.some((header, index) => currentHeaders[index] !== header);
    if (needsHeaders) {
      sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
      sheet.setFrozenRows(1);
    }
    sheet.appendRow(row);
  } finally {
    lock.releaseLock();
  }
}

function clean(value) {
  return neutralizeFormula(String(value || '').trim());
}

function neutralizeFormula(value) {
  return /^[=+\-@]/.test(value) ? "'" + value : value;
}

function jsonResponse(payload) {
  return ContentService
    .createTextOutput(JSON.stringify(payload))
    .setMimeType(ContentService.MimeType.JSON);
}
