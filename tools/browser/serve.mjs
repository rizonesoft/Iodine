/* The built site as GitHub Pages serves it: folders, compression, and 404.html. */
import {readFileSync, statSync} from 'node:fs';
import {createServer} from 'node:http';
import {extname, join, normalize} from 'node:path';
import {gzipSync} from 'node:zlib';

const TYPES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.txt': 'text/plain', '.xml': 'application/xml'};
const file = path => { try { return statSync(path).isFile(); } catch { return false; } };

export async function serve(folder, port = 0) {
  const ready = new Map(), body = (from, small) => {
    const key = from + small;
    if (!ready.has(key)) ready.set(key, small ? gzipSync(readFileSync(from)) : readFileSync(from));
    return ready.get(key);
  };
  const server = createServer((ask, answer) => {
    let path = normalize(decodeURIComponent(new URL(ask.url, 'http://x').pathname));
    if (path.endsWith('/')) path += 'index.html';
    const there = file(join(folder, path)), from = join(folder, there ? path : '404.html'), type = TYPES[extname(from)] ?? 'application/octet-stream';
    const small = /text|json|xml|svg/.test(type) && /gzip/.test(ask.headers['accept-encoding'] ?? '');
    answer.writeHead(there ? 200 : 404, {'content-type': type, 'cache-control': 'max-age=600', ...(small ? {'content-encoding': 'gzip'} : {})});
    answer.end(body(from, small));
  });
  await new Promise(done => server.listen(port, '127.0.0.1', done));
  return {address: `http://127.0.0.1:${server.address().port}`, close: () => { server.closeAllConnections(); server.close(); }};
}
