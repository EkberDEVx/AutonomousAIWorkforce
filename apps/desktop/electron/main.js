const { app, BrowserWindow, ipcMain, shell } = require('electron');
const { spawn } = require('node:child_process');
const http = require('node:http');
const path = require('node:path');

let backendProcess;

function findPython() {
  const candidates = [
    'C:\\Program Files\\Python312\\python.exe',
    'C:\\Users\\azureuser\\AppData\\Local\\Programs\\Python\\Python312\\python.exe',
  ];
  const fs = require('node:fs');
  return candidates.find((candidate) => fs.existsSync(candidate)) || 'python';
}

function startBackend() {
  const workspace = path.resolve(__dirname, '../../..');
  backendProcess = spawn(findPython(), ['-m', 'uvicorn', 'backend.api.main:app', '--host', '127.0.0.1', '--port', '8000'], {
    cwd: workspace,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  backendProcess.stdout?.on('data', () => {});
  backendProcess.stderr?.on('data', () => {});
}

function getHealth() {
  return new Promise((resolve) => {
    const request = http.get('http://127.0.0.1:8000/health', { timeout: 1500 }, (response) => {
      let body = '';
      response.on('data', (chunk) => { body += chunk; });
      response.on('end', () => {
        try {
          resolve({ ok: response.statusCode === 200, data: JSON.parse(body) });
        } catch {
          resolve({ ok: false, error: 'Invalid backend response' });
        }
      });
    });
    request.on('timeout', () => { request.destroy(); resolve({ ok: false, error: 'Backend health request timed out' }); });
    request.on('error', (error) => resolve({ ok: false, error: error.message }));
  });
}

function createWindow() {
  const window = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1024,
    minHeight: 720,
    backgroundColor: '#090b10',
    titleBarStyle: 'hiddenInset',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  window.webContents.session.webRequest.onHeadersReceived((details, callback) => {
    callback({
      responseHeaders: {
        ...details.responseHeaders,
        'Content-Security-Policy': ["default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' http://127.0.0.1:8000; font-src 'self' data:"],
      },
    });
  });
  window.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  window.webContents.on('will-navigate', (event, url) => {
    if (!process.env.ELECTRON_START_URL || url !== process.env.ELECTRON_START_URL) event.preventDefault();
  });

  if (process.env.ELECTRON_START_URL) {
    window.loadURL(process.env.ELECTRON_START_URL);
  } else {
    window.loadFile(path.resolve(__dirname, '../renderer/dist/index.html'));
  }
}

ipcMain.handle('desktop:health', async () => getHealth());

app.whenReady().then(() => {
  startBackend();
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', () => {
  if (backendProcess && !backendProcess.killed) backendProcess.kill();
});
