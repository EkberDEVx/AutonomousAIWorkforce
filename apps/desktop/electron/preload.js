const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('desktop', Object.freeze({
  getBackendHealth: () => ipcRenderer.invoke('desktop:health'),
}));
