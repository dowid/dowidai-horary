# Ask Horary GA4 reader setup

Updated 2026-12-08 (America/Indianapolis).

- Google owner: dowidaisupport@gmail.com, verified in Cloud and Analytics.
- Cloud project: ask-horary-analytics. Analytics Data API enabled; no billing/trial activated.
- Service account: ask-horary-ga4-reader@ask-horary-analytics.iam.gserviceaccount.com.
- GA4 property: 560879396. Intended role: Viewer only, with no cost/revenue metrics.
- Credential file: `.key-setup/analytics/ga4-service-account.json`. The directory is excluded from Git and Vercel uploads. Local Windows ACL limited to current owner and SYSTEM.
- Vercel: dowidaiprojects/dowidai-horary, GA4_SERVICE_ACCOUNT_JSON, Sensitive, Production only. Preview is explicitly blocked from reading production analytics.
- Active public key ID: 14f6d056c3ae57aaf0818074a7af8b4b35081b16. Expires 2027-12-08 local time. Rotate before expiry.
- Google credential authentication verified successfully. Do not expose the JSON content in logs, chat, source code or browser bundles.
- Two unused download-generated keys (4efeb1c931cf… and effef1d6c221…) deleted with owner confirmation. The local uploaded key is retained.

## Remaining external blocker

Google Analytics rejects adding the verified service account email with “This email doesn’t match a Google Account”. The role has NOT been granted. Production admin correctly shows an access error, not zero visitors. Retry Viewer assignment when Google recognises the account; do not broaden IAM roles or grant access at account level as a workaround. Verify `/admin#articleAnalyticsPanel` returns actual aggregate report after granting access.

## Multilingual measurement

GA4 custom definitions: article_path, traffic_mode, site_language (event scope). Site language is the selected interface language, distinct from browser language. Article attribution is last article in the same tab, expiring after 30 minutes without tracked activity. Only consented live traffic is included. No question, answer, city, query string or share token is sent to Analytics. This is not session conversion; article visitor counts cannot be summed as unique site visitors. New dimensions are not retroactive and reporting may take up to 48 hours.
