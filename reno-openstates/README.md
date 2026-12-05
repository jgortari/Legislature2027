# Reno Legislative Bill Finder — Open States edition

## Deploy without installing Python
1. Extract this ZIP. Create a private GitHub repository at https://github.com/new.
2. Upload app.py, engine.py, requirements.txt, README.md and .gitignore to the repository root. Never upload actual keys.
3. Sign in at https://share.streamlit.io/ and choose Create app, select the repository and app.py as the entrypoint.
4. In Advanced settings / Secrets, enter the four settings below using your actual private values. Deploy.
5. Open the resulting URL, sign in with the app password, choose 2025 for testing or 2027 for current tracking, and run a prompt. Share the URL only with authorized colleagues. Prefer platform-level private access where available; shared password is not enterprise authentication.

```toml
OPENSTATES_API_KEY = "your replacement key"
OPENAI_API_KEY = "your private key"
APP_PASSWORD = "a strong unique password"
OPENAI_MODEL = "gpt-4.1-mini"
```

Rotate any previously disclosed keys. OpenAI API usage is billed separately. Every search screens all returned measures in batches of 15; repeated searches incur costs. Do not submit confidential City information. Refresh clears cached inventory; results are session-local. The app discovers regular sessions from provider metadata and paginates the inventory. It does not claim completeness against NELIS. If 2027 is unavailable, test 2025. Analysis uses titles, subjects and abstracts only; it does not download full text, fiscal notes or BDRs. Failed batches are explicitly reported. Review source documents before using findings. No automatic monitoring or persistent watchlist in this version.

API reference: https://docs.openstates.org/api-v3/

Local alternative: pip install -r requirements.txt; copy .streamlit/secrets.example.toml to .streamlit/secrets.toml and fill privately; streamlit run app.py --server.address 127.0.0.1
