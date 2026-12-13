# Frontend for Workout Logger

This is a Next.js frontend for the Flask backend in the parent repository.

## Setup

1. From the backend directory, run `flask --app __init__:app run --port 7020`
2. In the frontend directory, run `npm install`
3. Run `npm run dev`
4. Open `http://localhost:7010`

## Notes

- API requests go directly to `http://localhost:7020/api/...`
- The Flask backend allows credentialed CORS requests from `http://localhost:7010`
- Frontend assets under `/static/...` are served by Next.js
