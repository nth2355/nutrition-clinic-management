const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const ts = require('typescript');

function clientWith(fetch) {
  const code = ts.transpileModule(fs.readFileSync('src/services/api/client.ts', 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const exports = {};
  const events = [];
  vm.runInNewContext(code, {
    exports, require: () => ({ appConfig: { apiBaseUrl: 'http://local/api/v1' } }),
    fetch, Headers, Event, window: { dispatchEvent: e => events.push(e.type) },
  });
  return { client: exports, events };
}
const reply = (status, data) => new Response(JSON.stringify(data), { status });

test('a CSRF failure never replays an old write with a different browser session', async () => {
  let writes = 0;
  const { client, events } = clientWith(async (url) => {
    if (url.endsWith('/auth/csrf')) return reply(200, { csrf_token: 'synthetic-csrf' });
    writes++;
    return writes === 1 ? reply(403, { error: { message: 'CSRF verification failed' } })
      : reply(200, { saved: true });
  });
  await assert.rejects(client.apiRequest('/admin/staff', { method: 'POST', body: '{}' }),
    error => error.status === 403);
  assert.equal(writes, 1);
  assert.ok(events.includes('auth:session-changed'));
});

module.exports = { clientWith, reply };


test('a freshly fetched CSRF token cannot authorize a form from a different login', async () => {
  let writes = 0;
  const { client } = clientWith(async url => {
    if (url.endsWith('/auth/csrf')) return reply(200, { csrf_token: 'synthetic', session_context: 'login-b' });
    writes++; return reply(200, { saved: true });
  });
  client.bindSession('login-a');
  await assert.rejects(client.apiRequest('/admin/staff', { method: 'POST', body: '{}' }),
    error => error.status === 409);
  assert.equal(writes, 0);
});

test('data arriving after a login change is discarded', async () => {
  let finish;
  const { client } = clientWith(() => new Promise(resolve => { finish = resolve; }));
  client.bindSession('login-a');
  const pending = client.apiRequest('/admin/staff');
  client.bindSession('login-b');
  finish(reply(200, { items: [{ display_name: 'Previous account data' }] }));
  await assert.rejects(pending, error => error.status === 409);
});
