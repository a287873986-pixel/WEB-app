# web-app

Small personal web app: a static reading-notes site plus a WebSocket gateway
endpoint used by my own devices.

- `server.js` — static site server + WebSocket forwarding on `/ray`
- `setup.sh` — build step, downloads the gateway binary
- `start.sh` — renders gateway config from the `UUID` environment variable and starts everything

Environment variables:
- `PORT` — provided by the platform
- `UUID` — gateway credential (set as a secret in the hosting dashboard)
