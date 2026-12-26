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

## Team, sponsors and KPIs

- Writers apply at `/en/accounts/join/`. Approve them in the admin under "Contributor applications" (select, then "Approve").
- Their articles arrive as "Waiting for review" at the top of the dashboard. To let a trusted writer publish directly, give the user the permission "Can publish own posts without review".
- Sponsors are added in the admin under "Sponsors"; they appear on article pages with a "Sponsored" label.
- KPIs: `/en/dashboard/kpis/` (staff only).
- Set `SITE_URL` and `CONTACT_EMAIL` in the host's environment. After deploying, submit `/sitemap.xml` in Google Search Console.

## Courses (merged from CourseHub)

- Set `BASE_URL` (used in magic-link emails), the `EMAIL_*` SMTP values and the three `CLOUDINARY_*` keys in the host's environment. Without SMTP settings the login link is printed to the console only.
- Add courses and lessons in the admin. Lesson video is private on Cloudinary and is signed only after the access check passes.
- The light/dark switch in the header remembers the visitor's choice and otherwise follows their system setting.
- The Cloudinary video player is self-hosted in `static/vendor/cloudinary-video-player/` (MIT licence) so the Content Security Policy needs no CDN.
