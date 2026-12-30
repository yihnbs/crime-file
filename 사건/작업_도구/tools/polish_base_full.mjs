// 원래 대본 그대로 틀어서 404 가 무엇인지 찾는다
import { launch, toOffice, URL } from './polish_lib.mjs';
const { browser, page, errors } = await launch();
page.on('requestfailed', (r) => errors.push(`failed ${r.url()} ${r.failure()?.errorText}`));
try {
  const t0 = Date.now();
  await toOffice(page, URL, { full: true });
  console.log(JSON.stringify({ secs: (Date.now() - t0) / 1000, errors }, null, 1));
} catch (e) { console.log('ERR', e.message, errors); } finally { await browser.close(); }
