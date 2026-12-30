PUBLIC DEPLOYMENT — SAFE CLASSROOM DEMO

This app is a consent-based security-awareness simulation.
It does NOT collect passwords, OTPs, session cookies, or social-media credentials.

LOCAL TEST
1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Windows:
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   set SECRET_KEY=replace-with-a-long-random-secret
   set ADMIN_PASSWORD=choose-a-unique-long-password
   set ADMIN_USERNAME=admin
   python app.py
4. Open http://127.0.0.1:5000
5. Admin: http://127.0.0.1:5000/admin/login

PUBLIC DEPLOYMENT ON RENDER
1. Create a GitHub repository and upload the contents of this folder.
2. In Render, choose New > Web Service and connect that repository.
3. Runtime: Python 3
4. Build Command: pip install -r requirements.txt
5. Start Command: gunicorn app:app
6. Add Environment Variables:
   SECRET_KEY = a long random secret (do not share it or commit it)
   ADMIN_USERNAME = admin (or another username)
   ADMIN_PASSWORD = a unique strong password
   DATABASE_PATH = /var/data/demo.db (only if you attach a persistent disk at /var/data)
7. Deploy. Render provides a public https://....onrender.com URL.
8. Share only the public homepage URL with consenting test participants.
9. Admin page is at https://YOUR-SERVICE.onrender.com/admin/login

DATA PERSISTENCE
- SQLite is used for this small classroom demo.
- Without a persistent disk, local SQLite data can be lost when the service is replaced/restarted.
- If you need records to persist, attach a paid persistent disk mounted at /var/data, then set DATABASE_PATH=/var/data/demo.db.
- Do not store real personal credentials or sensitive information.

SECURITY NOTES
- Admin dashboard requires a login.
- CSRF tokens protect form submissions.
- Session cookies are Secure, HttpOnly and SameSite=Lax.
- IP is hashed before storage; the raw IP is not shown or stored in the event table.
- Use a unique admin password and keep SECRET_KEY private.
- The app is for authorized awareness training only. Inform participants and obtain consent.
- This starter is not a full production SOC platform; do not use it to monitor people secretly.
