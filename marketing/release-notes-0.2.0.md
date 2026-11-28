**RealityCheck can now prove whether your app actually works, not just read its code.**

Point it at your running dev server:

```sh
paradox reality --url http://localhost:3000 --execute
```

- **HTTP routes:** every GET route without parameters found in your code is requested. A 500/404/501 is reported as **non-functional (verified)**. A normal response is recorded as "responds", which isn't treated as proof of correct behaviour.
- **Buttons (with Playwright):** each button is clicked in Chromium on a fresh page. If nothing happens (no request, DOM change, dialog or navigation), it is reported as **non-functional (verified)**. Buttons that can't be clicked stay "not verified".
- **Safe by default:** localhost only, nothing runs without `--execute`, buttons labelled delete/pay/checkout/logout/reset are never clicked, and runtime results are never cached.

To enable button checks: `pip install playwright && python -m playwright install chromium`. Without Playwright the HTTP route checks still run, and `paradox doctor` tells you button checks are off.

**Also in this release:** CI now runs the browser tests on Linux (40 tests pass); the README has a latest-release badge, and its architecture diagram renders on GitHub.

**Not covered yet:** form submission and checking API response contents. Both are on the roadmap.

Upgrade: `git pull` in your skill folder, or re-run the installer.
