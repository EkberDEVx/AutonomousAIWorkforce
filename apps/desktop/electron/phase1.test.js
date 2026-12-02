const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const main = fs.readFileSync(path.join(__dirname, 'main.js'), 'utf8');
const preload = fs.readFileSync(path.join(__dirname, 'preload.js'), 'utf8');

test('Electron security boundary is isolated', () => {
  assert.match(main, /contextIsolation:\s*true/);
  assert.match(main, /nodeIntegration:\s*false/);
  assert.match(main, /sandbox:\s*true/);
  assert.match(main, /setWindowOpenHandler/);
  assert.match(main, /Content-Security-Policy/);
});

test('Preload exposes only validated health operation', () => {
  assert.match(preload, /contextBridge\.exposeInMainWorld/);
  assert.match(preload, /getBackendHealth/);
  assert.doesNotMatch(preload, /require\(['"]node:fs['"]\)/);
  assert.doesNotMatch(preload, /require\(['"]node:child_process['"]\)/);
});
