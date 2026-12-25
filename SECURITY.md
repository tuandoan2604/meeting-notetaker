# Security Policy

## Supported versions

Only the latest release receives security fixes. If you are running an older version, update before reporting an issue.

## Reporting a vulnerability

Do not open a public GitHub issue for security vulnerabilities. Report them privately using GitHub's [Report a vulnerability](https://github.com/tuandoan2604/meeting-notetaker/security/advisories/new) form under the repository's **Security** tab.

Please include:

- The Meeting Notetaker version and macOS version
- Steps to reproduce the issue and its expected impact

You can expect an acknowledgment within 7 days.

## Security model

- **Local-only server:** The embedded server listens on `127.0.0.1` and only answers requests addressed to `127.0.0.1` or `localhost` from its own interface (checking `Host`, `Origin`, and `Sec-Fetch-Site`). When running from source on another address (`HOST=0.0.0.0`), set `ALLOWED_HOSTS` explicitly.
- **Input and response hardening:** Note IDs and uploaded filenames are validated to prevent path traversal, interactive API docs (`/docs`, `/openapi.json`) are disabled, and responses block MIME sniffing, cross-site framing, and cross-origin loading of images and audio.
- **Local secrets:** Your AssemblyAI API key (`config.env` or `.env`) and optional Google Drive session cookies are stored locally with permissions restricted to the current user.
- **Known limits:**
  - Any program running on the same Mac under any user account can still talk to the local server.
  - Audio, text, and slide images are sent to AssemblyAI for transcription and summarization under your own API key.
  - Updates are not auto-installed. Update checks read a small static version file and open a notarized `.dmg` download for manual installation.

## Verifying a download

Official `.dmg` releases are signed with an Apple Developer ID certificate and notarized by Apple. Each release lists the SHA-256 checksum of its `.dmg` in the release notes.

Verify the checksum and Apple notarization after downloading:

```bash
shasum -a 256 Meeting-Notetaker-<version>.dmg
spctl -a -t open --context context:primary-signature -v Meeting-Notetaker-<version>.dmg
```
