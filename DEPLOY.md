# Deploying for free (Render + Postgres)

1. Create a free Postgres database (Supabase or Neon) and copy its connection string.
2. On Render, choose New > Blueprint and select this repo; it reads `render.yaml`.
3. Set `DATABASE_URL`. Update `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` to your real Render hostname.
4. Open the service shell and run `python manage.py createsuperuser`, then sign in at `/en/accounts/login/`. The first staff sign-in shows a QR code for your authenticator app.
5. The private admin path is the generated `ADMIN_URL` value (Render > Environment).

Notes
- Free hosts erase local files. Embed videos from YouTube or Vimeo. Uploaded images and audio need external storage before launch (Supabase Storage or Cloudflare R2); until then uploads disappear on redeploy.
- The free service sleeps when idle, so the first visit can be slow.
- Rebuild CSS after template changes: `tailwindcss -i src/source.css -o static/css/tailwind.css --minify` (or `pip install pytailwindcss`).
- Run `python manage.py check --deploy` and `pip-audit` before each release.
