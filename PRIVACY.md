# PRIVACY — DRAFT, pending Rudro review

- The Nirjas app has no login and no account system. Study progress
  (revision, SRS, missed cards, design profiles) is stored locally
  on the device.
- The app downloads edition files from the public editions feed
  (GitHub Pages). No personal data is sent with those requests
  beyond what any HTTPS request carries.
- Notifications are local (on-device); no push service, no Firebase.
- The engine collects publicly available news feeds/pages with an
  identifiable collector user-agent, honouring robots.txt crawl
  delays. It does not bypass bot protection.
