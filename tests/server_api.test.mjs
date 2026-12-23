// Download / reload tests for server.ts.
// The repo has no package.json, so point NODE_DEPS at a folder whose node_modules has express@4, @google/genai, dotenv and tsx:
//   NODE_DEPS=/path/to/deps node --test tests/server_api.test.mjs
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';

const repo = path.resolve(import.meta.dirname, '..');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'raptar-'));
const app = path.join(dir, 'Automated-video-creation');
const base = 'http://127.0.0.1:3000';
let server;

function video(folder, title, language, bytes) {
  fs.mkdirSync(folder, { recursive: true });
  fs.writeFileSync(path.join(folder, 'video.mp4'), Buffer.alloc(bytes, language));
  fs.writeFileSync(path.join(folder, 'thumbnail.jpg'), language);
  fs.writeFileSync(path.join(folder, 'metadata.json'), JSON.stringify({ title, language, format: 'short' }));
}

async function start() {
  server = spawn(path.join(process.env.NODE_DEPS, 'node_modules/.bin/tsx'), ['server.ts'], { cwd: dir, stdio: 'ignore', detached: true });
  for (let i = 0; i < 100; i++) {
    try { await fetch(`${base}/health`); return; } catch { await new Promise((r) => setTimeout(r, 100)); }
  }
  throw new Error('server did not start');
}
async function stop() {
  const closed = new Promise((r) => server.once('close', r));
  process.kill(-server.pid, 'SIGKILL');
  await closed;
}
const videos = async () => (await (await fetch(`${base}/api/videos`)).json()).videos;

before(async () => {
  fs.copyFileSync(path.join(repo, 'server.ts'), path.join(dir, 'server.ts'));
  fs.writeFileSync(path.join(dir, 'package.json'), '{"type":"module"}');
  fs.symlinkSync(path.join(process.env.NODE_DEPS, 'node_modules'), path.join(dir, 'node_modules'));
  video(path.join(app, 'output'), 'Moon Story', 'en', 1000);
  video(path.join(app, 'output/lang_ta'), 'நிலா கதை', 'ta', 1100);
  video(path.join(app, 'output/lang_hi'), 'चाँद की कहानी', 'hi', 1200);
  video(path.join(app, 'archive/vid_1'), 'Old Story', 'en', 900);
  video(path.join(app, 'archive/vid_1/lang_ta'), 'பழைய கதை', 'ta', 950);
  await start();
});
after(stop);

test('every language is listed with its own video and thumbnail', async () => {
  const list = await videos();
  assert.equal(list.length, 5);
  for (const v of list) {
    const body = Buffer.from(await (await fetch(base + v.videoUrl)).arrayBuffer());
    assert.equal(body.length, v.sizeBytes);
    assert.equal(await (await fetch(base + v.thumbnailUrl)).text(), v.language);
  }
});

test('download link gives a complete file with a distinct name', async () => {
  const names = new Set();
  for (const v of await videos()) {
    const res = await fetch(base + v.downloadUrl);
    assert.match(res.headers.get('content-disposition'), /^attachment/);
    assert.equal((await res.arrayBuffer()).byteLength, v.sizeBytes);
    names.add(res.headers.get('content-disposition'));
  }
  assert.equal(names.size, 5);
});

test('suffix and out-of-bounds byte ranges are handled', async () => {
  const url = `${base}/api/media/output/video.mp4`;
  const tail = await fetch(url, { headers: { Range: 'bytes=-100' } });
  assert.equal(tail.status, 206);
  assert.equal((await tail.arrayBuffer()).byteLength, 100);
  assert.equal((await fetch(url, { headers: { Range: 'bytes=5000-' } })).status, 416);
});

test('approving an archived video does not publish the current one', async () => {
  const res = await fetch(`${base}/api/videos/vid_1/approve`, { method: 'POST' });
  assert.equal(res.status, 409);
});

test('pause and mode survive a restart', async () => {
  await fetch(`${base}/api/agent/pause`, { method: 'POST' });
  await fetch(`${base}/api/agent/mode`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"mode":"autonomous"}' });
  await stop();
  await start();
  const state = await (await fetch(`${base}/api/agent/state`)).json();
  assert.equal(state.isPaused, true);
  assert.equal(state.mode, 'autonomous');
});

test('a pipeline run archives every language with a thumbnail cut from its own video', async () => {
  // stand-in renderer: a primary and one dub, neither with a thumbnail
  fs.writeFileSync(path.join(app, 'make_video.py'), `
import json, shutil, subprocess
shutil.rmtree('output', ignore_errors=True)
for folder, lang, colour in (('output', 'en', 'red'), ('output/lang_ta', 'ta', 'blue')):
    import os; os.makedirs(folder, exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'color={colour}:s=64x64:d=3', '-pix_fmt', 'yuv420p', folder + '/video.mp4'], check=True)
    open(folder + '/metadata.json', 'w').write(json.dumps({'title': 'New', 'language': lang, 'format': 'short'}))
`);
  const json = { 'Content-Type': 'application/json' };
  await fetch(`${base}/api/agent/mode`, { method: 'POST', headers: json, body: '{"mode":"approval"}' });
  await fetch(`${base}/api/agent/resume`, { method: 'POST' });
  await fetch(`${base}/api/agent/trigger`, { method: 'POST', headers: json, body: '{}' });
  let state;
  for (let i = 0; i < 100 && state !== 'ready_for_approval'; i++) {
    await new Promise((r) => setTimeout(r, 200));
    state = (await (await fetch(`${base}/api/agent/state`)).json()).status;
  }
  assert.equal(state, 'ready_for_approval');
  const archive = path.join(app, 'archive');
  const run = fs.readdirSync(archive).find((name) => name !== 'vid_1');
  const thumbs = ['', 'lang_ta'].map((sub) => fs.readFileSync(path.join(archive, run, sub, 'thumbnail.jpg')));
  assert.notDeepEqual(thumbs[0], thumbs[1]);
});
