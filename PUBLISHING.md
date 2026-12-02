# Publishing to GitHub

The staging repository is ready but **not pushed**. Choose a repository name, then:

```bash
cd ma_github_repo
git init -b main
git add .
git -c user.name="Your Name" -c user.email="you@example.com" commit -m "Add Spotify stream-slot hand-over patch for Music Assistant 2.10.14"
```

Create the remote. GitHub repository names cannot contain spaces, so the requested title
"Fix for Home Assistant Music Assistant not switching tracks" becomes the repository name
`home-assistant-music-assistant-not-switching-tracks-fix`; use the full phrase as the
description.

```bash
# with GitHub CLI
gh repo create home-assistant-music-assistant-not-switching-tracks-fix \
  --private \
  --source=. \
  --remote=origin \
  --description "Fix for Home Assistant Music Assistant not switching tracks"

git push -u origin main
```

Or create the private repository on github.com, then:

```bash
git remote add origin git@github.com:randomname1212/home-assistant-music-assistant-not-switching-tracks-fix.git
git push -u origin main
```

## Before pushing

1. Read `README.md` and confirm the repository name/description.
2. Confirm the license and attribution are acceptable (`LICENSE`, `NOTICE`).
3. Check for secrets (there should be none):

   ```bash
   git grep -nE "token|password|secret|BEGIN OPENSSH|api[_-]?key" -- . || true
   ```

   The only expected matches are words in documentation or code identifiers, not values.
4. Verify the patch checksum:

   ```bash
   sha256sum patches/spotify_stream_slot_handover.patch
   # 10FDA93798FA244A428271669FF1E24E75B4156B6E21B277C0A37CADCCA0ADA4
   ```

5. Run the tests against a clean 2.10.14 checkout (see `docs/TESTING.md`).

## Suggested repository metadata

- **Name:** `home-assistant-music-assistant-not-switching-tracks-fix`
- **Description:** `Fix for Home Assistant Music Assistant not switching tracks`
- **Topics:** `music-assistant`, `spotify`, `home-assistant`, `bugfix`, `soloist`
- **Release:** attach `patches/spotify_stream_slot_handover.patch` as a release asset and paste
  the checksum.
- **Issues:** ask reporters to include Music Assistant version, playback backend, player types,
  and the relevant log lines. Do not ask for tokens or credentials.

## If this becomes an upstream PR

Open it against `music-assistant/server` on `dev` with `bugfix` + `backport-to-stable`, and link
the related upstream PRs listed in `docs/UPSTREAM.md`. Do not open issues/PRs on the user's
behalf without explicit consent.
