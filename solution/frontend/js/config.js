// Same-origin in production (frontend and API served by the same backend
// container). Falls back to the separate dev backend port only when this
// page itself is being served from the `npx serve frontend -l 3000` dev
// server (see playwright.config.ts's webServer entries).
export const API_BASE = window.location.port === "3000" ? "http://localhost:8000" : "";