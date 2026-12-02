# Phase 1 Data Flow

1. Electron starts and spawns the local FastAPI process.
2. The renderer loads only through Vite in development or packaged static files in production.
3. Renderer requests enter only through the explicit preload API.
4. IPC handlers validate channels and call the Electron main process.
5. The main process communicates with FastAPI over loopback HTTP.
6. Credentials and filesystem/process access remain in the main process or backend, never in the renderer.
