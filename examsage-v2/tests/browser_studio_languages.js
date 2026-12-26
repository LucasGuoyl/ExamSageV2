async (page) => {
  const assert = (ok, message) => { if (!ok) throw new Error(message); };
  const mac = await page.evaluate(() => navigator.platform.startsWith('Mac'));
  await page.locator('.hero-mark').waitFor();
  const icons = await page.locator('.hero-mark, .brand-icon').evaluateAll(async images => {
    await Promise.all(images.map(image => image.decode()));
    return images.map(image => [image.currentSrc, image.naturalWidth, image.naturalHeight]);
  });
  const favicon = await page.locator('link[rel="icon"]').evaluate(e => e.href);
  assert(icons.length === 2 && icons.every(([src, w, h]) =>
    src === favicon && w === 256 && h === 256), 'Owl on welcome, sidebar and browser tab');
  if (mac) assert((await page.locator('#shortcut').innerText()).includes('⌘'), 'Show the Mac send shortcut');
  await page.getByRole('button', {name: 'Try the spring lesson'}).click();
  await page.waitForFunction(() => document.querySelector('#courseName').textContent.includes('Linear spring'));
  const questionBox = page.locator('#question');
  for (const failure of ['unsent', 'lost', 'truncated']) {
    const received = failure !== 'unsent';
    const question = received ? 'Explain the spring graph.' : 'Which spring should I study?';
    const followupDraft = 'Which part of the graph is linear?';
    let sends = 0;
    const disconnect = async route => {
      if (route.request().postDataJSON().action !== 'send') return route.continue();
      sends++;
      if (received) await route.fetch();
      if (failure === 'truncated') return route.fulfill({status:200, contentType:'application/json', body:'{'});
      await route.abort('failed');
    };
    await page.route('**/api/studio', disconnect);
    await questionBox.fill(question);
    await page.locator('#send').click();
    const reconnect = page.getByRole('button', {name:'Reconnect'});
    await reconnect.waitFor({timeout:3500});
    assert(await questionBox.inputValue() === question, 'Keep the draft after a dropped response');
    assert(await page.locator('#send').isDisabled(), 'Synchronize before another submission');
    if (failure === 'lost') await questionBox.fill(followupDraft);
    if (failure !== 'unsent') await reconnect.click();
    await reconnect.waitFor({state:'hidden', timeout:6500});
    assert(sends === 1, 'Reconnection never generates another answer');
    if (received) {
      await page.locator('#flow').getByText(question, {exact:true}).waitFor();
      await page.locator('.point-action').first().waitFor();
      const expectedDraft = failure === 'lost' ? followupDraft : '';
      assert(await questionBox.inputValue() === expectedDraft, 'Keep an edited follow-up in its assigned session');
      await page.locator('#newChat').click();
      await page.waitForFunction(() => !document.querySelector('.point-action'));
      assert(await questionBox.inputValue() === '', 'An edited follow-up stays with its own session');
    } else assert(await questionBox.inputValue() === question, 'Unsent draft can be submitted normally');
    await page.unroute('**/api/studio', disconnect);
  }
  for (const question of ['What is the spring stiffness?', 'What units appear on its source page?']) {
    await page.locator('#question').fill(question);
    await page.locator('#question').press(mac ? 'Meta+Enter' : 'Control+Enter');
    await page.getByText('The stiffness is 200 N/m.', {exact: true}).last().waitFor();
    await page.waitForFunction(n => document.querySelectorAll('.point-action').length === n,
      question.startsWith('What is') ? 1 : 2);
  }
  await page.locator('.point-action').last().click();
  await page.locator('.source-card').first().click();
  const checkNotes = async (limited, images) => {
    const content = await page.locator('#flow').innerText();
    assert(!/little_or_no_native_text|image_inventory_failed/.test(content), 'Explain scan limitations in the selected language');
    assert(content.includes(limited) && content.includes(images), 'Keep low-text and image warnings visible');
    assert(content.includes('Lab note: compare with the uncropped figure.'), 'Keep academic notes verbatim');
  };
  await checkNotes('little extractable text', 'Some images could not be indexed');
  const original = await page.locator('.page-text').innerText();
  assert(original.includes('An ideal Hooke spring') && original.includes('200 N/m'), 'Original passage');
  assert(/page\s*1\b/i.test(await page.locator('.paper-bar').innerText()), 'Original page number');
  const sourcePaper = page.getByRole('region', {name: /page 1/i});
  await sourcePaper.focus();
  assert(await sourcePaper.evaluate(e => document.activeElement === e), 'Source is keyboard accessible');
  await page.getByRole('button', {name: 'Add to course review'}).click();
  await page.locator('#openReview').click();
  await page.locator('.review-row').first().click();
  await page.getByRole('button', {name: 'Reveal source page'}).click();
  assert((await page.locator('.review-source-text').innerText()).includes('200 N/m'), 'Saved source');
  await page.getByRole('button', {name: 'Mark as learned'}).click();
  await page.locator('#closeReview').click();

  await page.locator('#language').selectOption('zh');
  await page.waitForFunction(() => document.documentElement.lang === 'zh-CN' && document.querySelector('.point-action'));
  await checkNotes('可提取的文字很少', '部分图片未能建立索引');
  await page.locator('#language').selectOption('en');
  await page.waitForFunction(() => document.documentElement.lang === 'en' && document.querySelector('.point-action'));
  await page.locator('#addCourse').click();
  await page.locator('#importName').fill('学生原文 · Field notes');
  await page.locator('#subject').fill('Physics');
  await page.locator('#files').setInputFiles({
    name: 'spring-notes.txt', mimeType: 'text/plain',
    buffer: Buffer.from('对照出处. Hooke spring stiffness is 200 N/m in the linear range.'),
  });
  await page.locator('#confirmImport').click();
  await page.waitForFunction(() => document.querySelector('#courseName').textContent === '学生原文 · Field notes');
  await page.locator('#question').fill('Keep my draft 对照出处');
  await page.locator('#language').selectOption('zh');
  await page.waitForFunction(() => document.documentElement.lang === 'zh-CN' && document.querySelector('#question').value.includes('Keep my draft'));
  await page.locator('#language').selectOption('en');
  await page.waitForFunction(() => document.documentElement.lang === 'en' && document.querySelector('#question').value.includes('Keep my draft'));
  assert(await page.locator('#courseName').innerText() === '学生原文 · Field notes', 'Course name is original');
  await page.locator('#question').fill('What is the stiffness of my spring?');
  await page.locator('#send').click();
  await page.locator('.point-action').first().click();
  await page.locator('.source-card').first().click();
  assert((await page.locator('.page-text').innerText()).includes('对照出处.'), 'Original text survives localisation');

  const problems = [];
  const check = (ok, label) => { if (!ok) problems.push(label); };
  // The first 235 characters occur twice. The cited text has a distinct heading.
  const shared = '对照出处. Spring stiffness in the linear range. '.repeat(7);
  const exact = '© Mechanics\n2024\n' + shared + 'Second experiment.';
  const preceding = 'Earlier example. ' + shared + '\n📖\n';
  let useOffsets = false;
  const linked = async route => {
    const {action} = route.request().postDataJSON();
    if (!['paragraph_sources', 'linked_page'].includes(action)) return route.continue();
    const response = await route.fetch();
    const data = await response.json();
    if (action === 'paragraph_sources') {
      data.items[0].quote = exact;
    } else {
      data.text = preceding + exact;
      data.highlight = exact;
      if (useOffsets) data.highlight_spans_utf16 = [[preceding.length, preceding.length + exact.length]];
    }
    await route.fulfill({response, json:data});
  };
  await page.route('**/api/studio', linked);
  for (useOffsets of [false, true]) {
    await page.locator('.point-action').first().click();
    await page.locator('.source-card').first().click();
    await page.locator('.page-text').waitFor({state:'visible'});
    const anchor = await page.locator('.page-text').evaluate(node => {
      const mark = node.querySelector('mark');
      if (!mark) return -1;
      const range = document.createRange();
      range.setStart(node, 0);
      range.setEndBefore(mark);
      return range.toString().length;
    });
    check(anchor >= preceding.length, 'Highlight the cited occurrence, with explicit offsets = ' + useOffsets);
  }
  await page.unroute('**/api/studio', linked);

  await page.setViewportSize({width: 390, height: 844});
  if (!(await page.locator('#closeReader').isVisible())) await page.locator('#toggleReader').click();
  await page.locator('#readerBody').waitFor({state: 'visible'});
  await page.locator('#closeReader').click();
  await page.locator('#menu').click();
  assert(await page.locator('#language').isVisible(), 'Mobile language selector');
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'No horizontal layout overflow');
  const reachable = async locator => locator.evaluate(el => {
    el.scrollIntoView({block:'nearest'});
    const b = el.getBoundingClientRect();
    return b.height > 0 && b.top >= 0 && b.bottom <= innerHeight &&
      el.contains(document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2));
  });
  await page.keyboard.press('Alt+r');
  check(await reachable(page.locator('#closeReader')), 'Alt+R closes the navigation overlay');
  await page.keyboard.press('Escape');
  if (await page.locator('#closeReader').isVisible()) await page.locator('#closeReader').click();
  await page.locator('#menu').click();
  await page.keyboard.press('Alt+q');
  check(await page.locator('#navShade').isHidden() && await questionBox.evaluate(el => el === document.activeElement),
    'Alt+Q returns to a usable composer');
  if (await page.locator('#navShade').isVisible()) await page.keyboard.press('Escape');
  await page.setViewportSize({width:844, height:390});
  await page.locator('#menu').click();
  const language = page.locator('#language');
  const session = page.locator('#sessions .session').first();
  const canSwitch = await reachable(language);
  const canReturn = await reachable(session);
  check(canSwitch, 'Language selector is reachable in a short window');
  check(canReturn, 'History is reachable in a short window');
  if (!canSwitch || !canReturn) {
    for (const [label, control] of [['language', language], ['session', session]]) {
      await reachable(control);
      console.log(label, await control.evaluate(el => {
        const b = el.getBoundingClientRect(), box = el.closest('.sidebar');
        return [b.left, b.top, b.bottom, b.width, box.scrollTop, box.clientHeight, box.scrollHeight,
          document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2)?.tagName];
      }));
    }
  }
  if (canSwitch && canReturn) {
    await session.click({timeout:3000});
    await page.locator('#navShade').waitFor({state:'hidden'});
    await page.locator('#menu').click();
    await language.selectOption('zh');
    await page.waitForFunction(() => document.documentElement.lang === 'zh-CN' && !document.querySelector('#language').disabled);
    await page.locator('#menu').click();
    check(await reachable(language) && await reachable(session), 'Short Chinese navigation');
    await language.selectOption('en');
    await page.waitForFunction(() => document.documentElement.lang === 'en' && !document.querySelector('#language').disabled);
  }
  await page.route('**/api/studio', route => route.abort('failed'));
  await page.reload();
  await page.locator('.reader-empty').waitFor({state:'attached'});
  const tip = await page.locator('#readerBody').textContent();
  check(!/\.bat\b/i.test(tip) && /ExamSage\.exe/.test(tip) && /\.command/.test(tip),
    'Explain both student launchers if startup fails');
  assert(!problems.length, problems.join(' | '));
}
