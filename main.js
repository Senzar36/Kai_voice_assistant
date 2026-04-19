const { app, BrowserWindow, ipcMain, Tray, Menu, nativeImage, shell, dialog } = require('electron');
const path  = require('path');
const { spawn, execSync } = require('child_process');
const fs    = require('fs');
const http  = require('http');

// ── Paths ─────────────────────────────────────────────────────────
const KAI_DIR   = path.join(__dirname, '..');          // kai/ root
const ASSETS    = path.join(__dirname, 'assets');
const IS_WIN    = process.platform === 'win32';
const IS_MAC    = process.platform === 'darwin';
const IS_LINUX  = process.platform === 'linux';

// ── State ─────────────────────────────────────────────────────────
let mainWindow   = null;
let tray         = null;
let pyProcess    = null;
let ollamaProcess = null;
let backendReady = false;
let quitting     = false;

// ─────────────────────────────────────────────────────────────────
// 1. FIND PYTHON
// ─────────────────────────────────────────────────────────────────
function findPython() {
  const candidates = IS_WIN
    ? ['python', 'python3', 'py']
    : ['python3', 'python3.12', 'python3.11', 'python3.10', 'python3.9', 'python'];

  for (const cmd of candidates) {
    try {
      const out = execSync(`${cmd} --version 2>&1`).toString();
      if (/3\.[9-9]|3\.1[0-9]/.test(out)) return cmd;
    } catch (_) {}
  }
  return null;
}

// ─────────────────────────────────────────────────────────────────
// 2. FIND / START OLLAMA
// ─────────────────────────────────────────────────────────────────
function isOllamaRunning() {
  return new Promise(resolve => {
    http.get('http://localhost:11434/api/tags', res => {
      resolve(res.statusCode === 200);
    }).on('error', () => resolve(false));
  });
}

function findOllamaBinary() {
  const candidates = IS_WIN
    ? [
        path.join(process.env.LOCALAPPDATA || '', 'Programs', 'Ollama', 'ollama.exe'),
        'C:\\Program Files\\Ollama\\ollama.exe',
        'ollama'
      ]
    : IS_MAC
      ? ['/usr/local/bin/ollama', '/opt/homebrew/bin/ollama',
         path.join(process.env.HOME || '', '.local/bin/ollama'), 'ollama']
      : ['/usr/local/bin/ollama', '/usr/bin/ollama',
         path.join(process.env.HOME || '', '.local/bin/ollama'), 'ollama'];

  for (const c of candidates) {
    try { execSync(`"${c}" --version 2>&1`); return c; } catch (_) {}
  }
  return null;
}

async function ensureOllama() {
  if (await isOllamaRunning()) return true;

  const binary = findOllamaBinary();
  if (!binary) return false;

  sendToWindow({ type: 'boot', step: 'ollama', text: 'Starting Ollama engine...' });

  ollamaProcess = spawn(binary, ['serve'], {
    detached: !IS_WIN,
    stdio: 'ignore',
    ...(IS_WIN ? { windowsHide: true } : {})
  });
  if (!IS_WIN) ollamaProcess.unref();

  // Wait up to 20s for it to be ready
  for (let i = 0; i < 40; i++) {
    await sleep(500);
    if (await isOllamaRunning()) return true;
  }
  return false;
}

// ─────────────────────────────────────────────────────────────────
// 3. START PYTHON BACKEND
// ─────────────────────────────────────────────────────────────────
function startPythonBackend(python) {
  const script = path.join(KAI_DIR, 'kai_server.py');

  sendToWindow({ type: 'boot', step: 'backend', text: 'Starting Kai backend...' });

  const env = { ...process.env, PYTHONUNBUFFERED: '1' };

  pyProcess = spawn(python, [script], {
    cwd: KAI_DIR,
    env,
    stdio: ['ignore', 'pipe', 'pipe'],
    ...(IS_WIN ? { windowsHide: true } : {})
  });

  pyProcess.stdout.on('data', d => {
    const line = d.toString().trim();
    console.log('[PY]', line);
    if (line.includes('Waiting for UI connection')) {
      backendReady = true;
      sendToWindow({ type: 'boot', step: 'ready', text: 'Kai is ready.' });
    }
  });

  pyProcess.stderr.on('data', d => console.error('[PY ERR]', d.toString().trim()));

  pyProcess.on('exit', code => {
    console.log(`[PY] exited with code ${code}`);
    if (!quitting) {
      sendToWindow({ type: 'backend_error', text: 'Backend stopped unexpectedly.' });
    }
  });
}

// ─────────────────────────────────────────────────────────────────
// 4. WINDOW
// ─────────────────────────────────────────────────────────────────
function createWindow() {
  mainWindow = new BrowserWindow({
    width:  430,
    height: 720,
    minWidth:  390,
    minHeight: 600,
    frame: false,
    transparent: true,
    backgroundColor: '#00000000',
    hasShadow: true,
    roundedCorners: true,
    ...(IS_MAC ? { vibrancy: 'under-window', visualEffectState: 'active' } : {}),
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
    icon: path.join(ASSETS, 'icon.png'),
    show: false,   // show after ready-to-show
  });

  mainWindow.loadFile(path.join(__dirname, 'index.html'));

  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
    mainWindow.focus();
    // Kick off boot sequence now that window is ready
    bootSequence();
  });

  // Hide instead of quit when user clicks close
  mainWindow.on('close', e => {
    if (!quitting) {
      e.preventDefault();
      mainWindow.hide();
    }
  });

  mainWindow.on('closed', () => { mainWindow = null; });
}

// ─────────────────────────────────────────────────────────────────
// 5. TRAY
// ─────────────────────────────────────────────────────────────────
function createTray() {
  try {
    const img = nativeImage.createFromPath(path.join(ASSETS, 'tray.png'));
    tray = new Tray(img.isEmpty() ? nativeImage.createEmpty() : img);
    tray.setToolTip('Kai — AI Assistant');

    const menu = Menu.buildFromTemplate([
      { label: 'Show Kai',      click: () => { mainWindow?.show(); mainWindow?.focus(); } },
      { label: 'Hide',          click: () => mainWindow?.hide() },
      { type: 'separator' },
      { label: 'Open Workspace',click: () => shell.openPath(path.join(require('os').homedir(), 'kai_workspace')) },
      { type: 'separator' },
      { label: 'Quit Kai',      click: () => quitApp() },
    ]);

    tray.setContextMenu(menu);
    tray.on('click',        () => { mainWindow?.show(); mainWindow?.focus(); });
    tray.on('double-click', () => { mainWindow?.show(); mainWindow?.focus(); });
  } catch (e) {
    console.warn('Tray creation failed:', e.message);
  }
}

// ─────────────────────────────────────────────────────────────────
// 6. BOOT SEQUENCE (runs after window is shown)
// ─────────────────────────────────────────────────────────────────
async function bootSequence() {
  sendToWindow({ type: 'boot', step: 'start', text: 'Initializing Kai...' });

  // Step 1 — find Python
  sendToWindow({ type: 'boot', step: 'python', text: 'Locating Python...' });
  const python = findPython();
  if (!python) {
    sendToWindow({ type: 'boot_error', text: 'Python 3.9+ not found. Please install from python.org' });
    return;
  }

  // Step 2 — ensure Ollama is running
  sendToWindow({ type: 'boot', step: 'ollama', text: 'Starting Ollama engine...' });
  const ollamaOk = await ensureOllama();
  if (!ollamaOk) {
    sendToWindow({
      type: 'boot_error',
      text: 'Ollama not found. Please install from ollama.com then restart Kai.'
    });
    return;
  }
  sendToWindow({ type: 'boot', step: 'ollama_ok', text: 'Ollama ready.' });

  // Step 3 — start Python backend
  startPythonBackend(python);

  // Step 4 — wait for WebSocket server to be ready
  sendToWindow({ type: 'boot', step: 'connecting', text: 'Connecting to backend...' });
  for (let i = 0; i < 60; i++) {
    await sleep(500);
    if (backendReady) break;
  }

  if (!backendReady) {
    sendToWindow({ type: 'boot_error', text: 'Backend took too long to start. Check your Python packages.' });
  }
}

// ─────────────────────────────────────────────────────────────────
// 7. IPC HANDLERS
// ─────────────────────────────────────────────────────────────────
ipcMain.on('window-minimize', () => mainWindow?.minimize());
ipcMain.on('window-hide',     () => mainWindow?.hide());
ipcMain.on('window-quit',     () => quitApp());
ipcMain.on('open-workspace',  () => shell.openPath(path.join(require('os').homedir(), 'kai_workspace')));
ipcMain.on('open-config',     () => shell.openPath(path.join(KAI_DIR, 'config.py')));

// ─────────────────────────────────────────────────────────────────
// 8. HELPERS
// ─────────────────────────────────────────────────────────────────
function sendToWindow(obj) {
  try { mainWindow?.webContents.send('from-main', obj); } catch (_) {}
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

function quitApp() {
  quitting = true;
  try { pyProcess?.kill(); }      catch (_) {}
  try { ollamaProcess?.kill(); }  catch (_) {}
  tray?.destroy();
  app.quit();
}

// ─────────────────────────────────────────────────────────────────
// 9. APP LIFECYCLE
// ─────────────────────────────────────────────────────────────────
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.show();
      mainWindow.focus();
    }
  });

  app.whenReady().then(() => {
    createWindow();
    createTray();
  });

  app.on('window-all-closed', () => {
    // Don't quit — stay in tray
  });

  app.on('activate', () => {
    if (!mainWindow) createWindow();
    else { mainWindow.show(); mainWindow.focus(); }
  });

  app.on('before-quit', () => { quitting = true; });
}
