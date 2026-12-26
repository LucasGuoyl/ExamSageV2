const {chromium} = require('playwright-core');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const {once} = require('node:events');
async function main() {
  const [python, kit] = process.argv.slice(2);
  if (!python || !kit) throw Error('Usage: node tests/run_studio_language_check.cjs <python> <extracted-student-kit>');
  const tests = __dirname;
  // The offline fixture and the browser need no account or developer configuration.
  const env = {};
  for (const key of ['PATH','HOME','TMPDIR','TMP','TEMP','USERPROFILE','LOCALAPPDATA',
    'SystemRoot','WINDIR','COMSPEC','ProgramFiles','ProgramFiles(x86)','LANG','LC_ALL']) {
    if (process.env[key] !== undefined) env[key] = process.env[key];
  }
  const host = spawn(python, ['-I', '-B', '-X', 'utf8', path.join(tests, 'studio_language_fixture.py'), path.resolve(kit), tests], {env,stdio:['pipe','pipe','inherit']});
  const lines = createInterface({input: host.stdout});
  const exit = once(host, 'exit');
  let browser;
  let pipeError;
  host.stdin.on('error', error => { pipeError = error; });
  const timer = setTimeout(() => host.kill(), 100_000);
  try {
    const [url] = await Promise.race([once(lines, 'line'), exit.then(() => {throw Error('Fixture exited before launching');})]);
    browser = await chromium.launch({env,headless:true,channel:process.platform === 'darwin' ? 'chrome' : 'msedge'});
    const page = await browser.newPage({viewport:{width:1400,height:900}});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(url);
    const test = eval('(' + readFileSync(path.join(tests, 'browser_studio_languages.js'), 'utf8') + ')');
    await test(page);
    if (errors.length) throw Error(errors.join('\n'));
  } finally {
    try {
      if (browser) await browser.close();
    } finally {
      lines.close();
      host.stdin.end('\n');
      try {
        const [code, signal] = await exit;
        if (code !== 0) throw Error('Student fixture failed during startup or shutdown (' + (signal || code) + ')');
        if (pipeError) throw pipeError;
      } finally {
        clearTimeout(timer);
      }
    }
  }
  console.log('PASS: extracted student kit, English example, two turns, citation and page, review, mixed-language import and original, draft, mobile, clean shutdown.');
}
main().catch(e => {console.error(e.message.replace(/(127\.0\.0\.1:\d+\/en\/#)\S+/g,'$1[private]'));process.exitCode=1;});
