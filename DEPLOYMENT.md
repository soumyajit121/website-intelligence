# Deploy Website Intelligence to Streamlit Community Cloud

## Before you start
- Sign in to GitHub.
- This app requires a password configured as a Streamlit secret. Never publish the password in source code or commit a real `secrets.toml`.

## 1. Repository
Repository: `soumyajit121/website-intelligence`
Default branch: `main`
Application entrypoint: `app.py`

## 2. Deploy
1. Visit https://share.streamlit.io/ and sign in with GitHub.
2. Choose **Create app**.
3. Select repository `soumyajit121/website-intelligence`.
4. Select branch `main`.
5. Set main file path to `app.py`.
6. Open **Advanced settings** and choose Python 3.12 if available.
7. In **Secrets**, add the TOML below with a long, unique password:

```toml
APP_PASSWORD = "replace-with-a-long-unique-password"
```

8. Click **Deploy** and wait for the build to complete.

## 3. Test
Open the `streamlit.app` URL shown in your Streamlit workspace and enter the password you configured. Test only a website you are authorized to inspect.

## 4. Updates
Push commits to the `main` branch. Streamlit Community Cloud watches the linked repository and redeploys when it detects changes.

## Security and scope
- Anyone who knows the shared app password can use the app. Do not reuse an important account password.
- Never commit passwords, API keys, tokens, or `.streamlit/secrets.toml`.
- This is a limited diagnostic tool, not a hardened multi-user scraping service.
- Do not bypass logins, paywalls, CAPTCHAs, robots restrictions, rate limits, or other access controls.
- Use it only for websites you are authorized to inspect and respect site terms and applicable law.
