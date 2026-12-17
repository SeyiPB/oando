# Google Apps Script webhook setup

This web app accepts two submission types and stores them in separate tabs of the same spreadsheet:

- `cohort_application` → `candidates`
- `guide_access` → `guide_leads`

## Deploy

1. Open the existing Apps Script project.
2. Replace its code with `Code.gs` from this folder.
3. Save the project.
4. Select **Deploy → Manage deployments**.
5. Edit the existing Web app deployment and create a new version.
6. Set **Execute as** to **Me**.
7. Set **Who has access** to **Anyone**.
8. Deploy and keep the web app URL aligned with the Vercel API handlers.

Apps Script changes are not live until a new web-app version is deployed.

## Candidate columns

`submitted_at`, `name`, `email`, `phone`, `gender`, `track`, `stage`, `state`, `business_interests`, `intent`, `contact_consent`, `terms_accepted`, `terms_version`

## Guide-lead columns

`submitted_at`, `name`, `email`, `phone`, `location`, `role`, `acquisition_stage`, `primary_interest`, `contact_consent`, `source`

The script uses `SpreadsheetApp.openById(...)` and `LockService.getScriptLock()` so standalone web-app requests write safely to the intended spreadsheet.
