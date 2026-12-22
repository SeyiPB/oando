const APPS_SCRIPT_URL = 'https://script.google.com/macros/s/AKfycbwifdYGDjuYDjoZFxKMGSY8L0MMU-18KBT6tzL7ZvUgYtn4HxlbBVQAMAGiWvV0aYGe/exec';
const MAX_BODY_BYTES = 20_000;
const MAX_FIELD_LENGTH = 2_500;

export const config = { runtime: 'edge' };

function json(payload, status) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
    },
  });
}

function cleanValue(value) {
  if (Array.isArray(value)) {
    return value.slice(0, 20).map((item) => String(item).trim().slice(0, 240));
  }
  return String(value ?? '').trim().slice(0, MAX_FIELD_LENGTH);
}

function neutralizeForSheet(value) {
  if (Array.isArray(value)) {
    return value.map(neutralizeForSheet);
  }
  const text = String(value ?? '');
  return /^[=+\-@]/.test(text) ? `'${text}` : text;
}

export default async function handler(req) {
  if (req.method !== 'POST') {
    return json({ ok: false, error: 'Method not allowed' }, 405);
  }

  const contentType = req.headers.get('Content-Type') || '';
  if (!contentType.toLowerCase().includes('application/json')) {
    return json({ ok: false, error: 'Content-Type must be application/json' }, 415);
  }

  const declaredLength = Number(req.headers.get('Content-Length') || 0);
  if (declaredLength > MAX_BODY_BYTES) {
    return json({ ok: false, error: 'Request is too large' }, 413);
  }

  try {
    const raw = await req.text();
    if (!raw || new TextEncoder().encode(raw).length > MAX_BODY_BYTES) {
      return json({ ok: false, error: 'Request is empty or too large' }, 413);
    }

    const incoming = JSON.parse(raw);
    const allowedFields = [
      'name', 'email', 'phone', 'location', 'state', 'background', 'track', 'cohort',
      'stage', 'capital_readiness', 'funding_sources', 'business_interests',
      'time_commitment', 'target_timing', 'intent', 'tuition_acknowledgement',
      'contact_consent', 'terms_accepted', 'terms_version', 'referrer', 'started_at'
    ];
    const body = Object.fromEntries(
      allowedFields.map((field) => [field, cleanValue(incoming[field])])
    );

    const required = [
      'name', 'email', 'location', 'background', 'stage', 'capital_readiness',
      'time_commitment', 'intent'
    ];
    if (required.some((field) => !body[field])) {
      return json({ ok: false, error: 'Missing required fields' }, 400);
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email) || body.email.length > 160) {
      return json({ ok: false, error: 'Enter a valid email address' }, 400);
    }
    if (body.contact_consent !== 'yes' || body.terms_accepted !== 'yes') {
      return json({ ok: false, error: 'Consent and terms acceptance are required' }, 400);
    }
    if (body.cohort !== 'OandO Buyer Membership — Founding Class of 2027' || body.terms_version !== '2027-membership-v2') {
      return json({ ok: false, error: 'Invalid membership application' }, 400);
    }
    if (/https?:\/\/|www\./i.test(body.intent)) {
      return json({ ok: false, error: 'Links are not accepted in the application response' }, 400);
    }

    body.state = body.location;
    body.business_interests = body.business_interests || body.intent;
    body.submission_type = 'cohort_application';
    body.submitted_at = new Date().toISOString();
    const storageBody = Object.fromEntries(
      Object.entries(body).map(([key, value]) => [key, neutralizeForSheet(value)])
    );
    const response = await fetch(APPS_SCRIPT_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(storageBody),
      redirect: 'follow',
    });

    if (!response.ok) {
      return json({ ok: false, error: 'Application storage is unavailable' }, 502);
    }
    let downstream;
    try {
      downstream = await response.json();
    } catch (error) {
      return json({ ok: false, error: 'Application storage returned an invalid response' }, 502);
    }
    const stored = downstream.ok === true || downstream.status === 'success';
    if (!stored) {
      return json({ ok: false, error: 'Application could not be stored' }, 502);
    }

    return json({ ok: true, message: 'Application submitted successfully' }, 200);
  } catch (error) {
    return json({ ok: false, error: 'Submission failed' }, 500);
  }
}
