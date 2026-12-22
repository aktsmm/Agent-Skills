# Profile boundaries

Work-profile browser and a personal (consumer) Microsoft account: a share link on a consumer host (for example `*.microsoftpersonalcontent.com`) returns 401 or a `login.live.com` sign-in page in a work-profile CDP browser, and the work-tenant search does not index it. Do not enter personal credentials or retry HTTP variants; ask the user to open the link in their own signed-in browser, download the file, and pass the download path. Verify type and size of the downloaded file before placing it. For a work-tenant site that reports "not signed in" in a dedicated CDP profile, open that site's URL as a tab to trigger silent SSO and retry; if only a UPN prompt appears, entering the UPN is allowed, passwords and MFA stay with the user.

## Account selection and cleanup

A fresh Edge profile can auto-sign in the Windows work account through SSO: when a personal Microsoft account is needed, sign out of the service, open the account chooser, pick "use another account", enter the known sign-in ID, and let the user finish the password/MFA step; when a chooser tile reports "not stable" and a click times out, click the element through `evaluate`. When Playwright MCP is attached over CDP, `browser_close` may only detach and leave the owned tab open; re-list targets and close the owned one by ID (`/json/close/<id>`).
