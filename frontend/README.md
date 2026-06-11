# Push Notification Dashboard

A Next.js 15 web dashboard for sending and broadcasting push notifications via the [Push Notification System](https://github.com/thatIsSharif/push-notification) backend API.

## Getting Started

### Prerequisites

- Node.js 18+
- A running instance of the Push Notification System backend (default: `http://localhost:8000`)

### Setup

```bash
cp .env.example .env.local
# Edit .env.local if your backend is running elsewhere
```

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Features

- **Send Notification** — Send a push notification to a specific user (POST /notify)
- **Broadcast Notification** — Send a push notification to all registered users (POST /notify/broadcast)
- **Request Payload Viewer** — See the exact JSON payload sent to the API
- **API Response Viewer** — View formatted API responses including event IDs and status

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `NEXT_PUBLIC_BACKEND_URL` | `http://localhost:8000` | Backend API base URL |

## Tech Stack

- Next.js 16 (App Router)
- React 19
- TypeScript
- Tailwind CSS v4
