const APPS_SCRIPT_URL = 'https://script.google.com/macros/s/AKfycbwifdYGDjuYDjoZFxKMGSY8L0MMU-18KBT6tzL7ZvUgYtn4HxlbBVQAMAGiWvV0aYGe/exec';
const DOWNLOAD_URL = 'https://drive.google.com/uc?export=download&id=1CnOFxUTh_9zGO1TGg8utoyul6pcU-n8H';
const MAX_BODY_BYTES = 12_000;
const MIN_COMPLETION_MS = 2_500;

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

function clean(value, max = 240) {
  return String(value ?? '').trim().slice(0, max);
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
    const body = {
      submission_type: 'guide_access',
      name: clean(incoming.name, 120),
      email: clean(incoming.email, 160).toLowerCase(),
      phone: clean(incoming.phone, 50),
      location: clean(incoming.location, 120),
      role: clean(incoming.role, 80),
      acquisition_stage: clean(incoming.acquisition_stage, 100),
      primary_interest: clean(incoming.primary_interest, 120),
      contact_consent: clean(incoming.contact_consent, 10),
      source: clean(incoming.source, 80) || 'guide-page',
      started_at: clean(incoming.started_at, 40),
      website: clean(incoming.website, 200),
      submitted_at: new Date().toISOString(),
    };

    if (body.website) {
      return json({ ok: true, redirect_url: DOWNLOAD_URL }, 200);
    }

    const startedAt = Date.parse(body.started_at);
    if (!Number.isFinite(startedAt) || Date.now() - startedAt < MIN_COMPLETION_MS) {
      return json({ ok: false, error: 'Please take a moment to complete the form' }, 400);
    }

    const required = ['name', 'email', 'role', 'acquisition_stage', 'primary_interest'];
    if (required.some((field) => !body[field])) {
      return json({ ok: false, error: 'Complete all required fields' }, 400);
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email)) {
      return json({ ok: false, error: 'Enter a valid email address' }, 400);
    }
    if (body.contact_consent !== 'yes') {
      return json({ ok: false, error: 'Consent is required to provide the guide' }, 400);
    }

    // Legacy field aliases keep the currently deployed intake compatible until
    // the routing-aware Apps Script version is promoted.
    const storagePayload = {
      ...body,
      track: body.role,
      state: body.location || 'Not provided',
      business_interests: body.primary_interest,
      intent: body.acquisition_stage,
      terms_accepted: 'yes',
      terms_version: 'guide-access-v1',
    };

    const response = await fetch(APPS_SCRIPT_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(storagePayload),
      // Apps Script returns a redirect to the JSON result. Following that
      // redirect can exceed an edge-function timeout, while the initial 302
      // confirms the script accepted and processed the POST.
      redirect: 'manual',
    });

    const redirectStatuses = new Set([301, 302, 303, 307, 308]);
    if (!response.ok && !redirectStatuses.has(response.status)) {
      return json({ ok: false, error: 'Guide access is temporarily unavailable' }, 502);
    }

    if (response.ok) {
      const result = await response.json().catch(() => null);
      if (!result || (result.ok !== true && result.status !== 'success')) {
        return json({ ok: false, error: 'Guide access is temporarily unavailable' }, 502);
      }
    }

    return json({ ok: true, redirect_url: DOWNLOAD_URL }, 200);
  } catch (error) {
    return json({ ok: false, error: 'Submission failed' }, 500);
  }
}
