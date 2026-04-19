const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('kai', {
  // Window controls
  minimize:      () => ipcRenderer.send('window-minimize'),
  hide:          () => ipcRenderer.send('window-hide'),
  quit:          () => ipcRenderer.send('window-quit'),
  openWorkspace: () => ipcRenderer.send('open-workspace'),
  openConfig:    () => ipcRenderer.send('open-config'),

  // Receive messages from main process (boot events, errors)
  onMainMessage: (cb) => ipcRenderer.on('from-main', (_e, data) => cb(data)),
});
