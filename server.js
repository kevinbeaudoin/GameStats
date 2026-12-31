const http = require('http');
const fs = require('fs');
const path = require('path');
const { execFile } = require('child_process');

const ROOT = __dirname;
const args = process.argv.slice(2);
const noOpen = args.includes('--no-open');
const startPage = args.find(a => !a.startsWith('--')) || 'Editor.html';
const basePort = parseInt(process.env.PORT, 10) || 8000;

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.csv': 'text/csv; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.ico': 'image/x-icon',
  '.md': 'text/markdown; charset=utf-8'
};

function openBrowser(url) {
  if (noOpen) return;
  if (process.platform === 'darwin') {
    execFile('open', [url], () => {});
  } else if (process.platform === 'win32') {
    execFile('cmd', ['/c', 'start', '', url], () => {});
  } else {
    execFile('xdg-open', [url], () => {});
  }
}

const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
  const relPath = urlPath === '/' ? 'index.html' : urlPath.replace(/^\/+/, '');
  const fullPath = path.resolve(ROOT, relPath);

  if (!fullPath.startsWith(ROOT + path.sep) && fullPath !== ROOT) {
    res.writeHead(403);
    res.end('Forbidden');
    return;
  }

  fs.readFile(fullPath, (err, data) => {
    if (err) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not found: ' + relPath);
      return;
    }
    const ext = path.extname(fullPath).toLowerCase();
    res.writeHead(200, {
      'Content-Type': MIME[ext] || 'application/octet-stream',
      'Cache-Control': 'no-cache'
    });
    res.end(data);
  });
});

function listenOn(port) {
  server.once('error', err => {
    if (err.code === 'EADDRINUSE' && port < basePort + 10) {
      listenOn(port + 1);
    } else {
      console.error('Failed to start server:', err.message);
      process.exit(1);
    }
  });

  server.listen(port, '127.0.0.1', () => {
    const base = `http://localhost:${port}`;
    const targetUrl = `${base}/${startPage}`;
    console.log('');
    console.log('🏒 Hockey GameStats server running:');
    console.log(`   Editor: ${base}/Editor.html`);
    console.log(`   Viewer: ${base}/Viewer.html`);
    console.log(`   Home:   ${base}/`);
    console.log('');
    console.log('Press Ctrl+C to stop.');
    openBrowser(targetUrl);
  });
}

listenOn(basePort);

