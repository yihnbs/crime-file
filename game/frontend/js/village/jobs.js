// 마을은 사람이 아홉이라, 대사창 이름 옆에 하는 일을 작게 붙인다. 이름이 바뀔 때마다 따라 바뀐다.
import { tr } from '../i18n.js';
import { store } from '../api.js';

const JOBS = ['hyesuk', 'chunho', 'eunchan', 'tak', 'boksun', 'jeongsik', 'gapsu', 'suncheol', 'malsuk'];
const el = document.querySelector('#dialog .name');
new MutationObserver(() => {
  const id = store.state?.case === 'village' && JOBS.find((v) => store.state.people?.[v]?.name === el.textContent);
  if (id) el.dataset.job = tr(`village.job.${id}`); else delete el.dataset.job;
}).observe(el, { childList: true });
