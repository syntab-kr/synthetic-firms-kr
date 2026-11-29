// KOSIS 공개 API로 집계표를 받아 kosis_raw/ 에 저장한다.
// 인증키: KOSIS(kosis.kr) → 공유서비스(Open API)에서 각자 발급받아 파일 첫 줄에 적어 두고,
//         그 파일의 경로를 환경 변수 KOSIS_KEY_FILE 에 넣는다. 키를 명령줄에 쓰지 않는다. 이 스크립트는 키를 어디에도 찍지 않는다.
// 쓰는 법:
//   node kosis_fetch.mjs list <목록ID|ROOT> [보기코드]       통계목록 한 단계
//   node kosis_fetch.mjs meta <기관> <표ID>                  분류·항목 요약
//   node kosis_fetch.mjs data <기관> <표ID> <시점> <저장이름> <분류1> [분류2 …] [itm=항목ID] [prd=Y|Q|M]
// 한도: 1분에 200번쯤. 가린 칸은 * 나 X 로 온다.
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const RAW = path.join(HERE, 'kosis_raw');
let key = null;
try { key = (await readFile(process.env.KOSIS_KEY_FILE ?? '', 'utf8')).split(/\r?\n/)[0].trim() || null; } catch { /* 아래에서 안내 */ }
if (!key) { console.log('키 파일이 없습니다. 환경 변수 KOSIS_KEY_FILE 에 키 파일 경로를 넣으세요.'); process.exit(2); }

async function get(url, params) {
  const res = await fetch(`${url}?${new URLSearchParams({...params, apiKey: key, format: 'json', jsonVD: 'Y'})}`,
    {signal: AbortSignal.timeout(90000), headers: {accept: 'application/json'}});
  const text = await res.text();
  let data;
  try { data = JSON.parse(text); } catch { throw Error(`응답을 읽지 못했습니다(HTTP ${res.status})`); }
  if (!Array.isArray(data)) throw Error(`KOSIS 오류 ${data?.err ?? ''}: ${String(data?.errMsg ?? '').slice(0, 120)}`); // 키는 오류 문구에 넣지 않음
  return data;
}

const [cmd, ...a] = process.argv.slice(2);
try {
  if (cmd === 'list') {
    const rows = await get('https://kosis.kr/openapi/statisticsList.do',
      {method: 'getList', vwCd: a[1] ?? 'MT_ZTITLE', parentListId: a[0] === 'ROOT' ? '' : a[0]});
    for (const r of rows) console.log(r.TBL_ID ? `표 ${r.ORG_ID} ${r.TBL_ID} | ${r.TBL_NM}` : `목록 ${r.LIST_ID} | ${r.LIST_NM}`);
  } else if (cmd === 'meta') {
    const rows = await get('https://kosis.kr/openapi/statisticsData.do', {method: 'getMeta', type: 'ITM', orgId: a[0], tblId: a[1]});
    // 저장 꼴 {objs:[{id,name,items:[{id,name,up}]}], items:[항목]} — make_firms6.py 등이 이 꼴로 읽음
    const objs = new Map(), items = [];
    for (const r of rows) {
      const oid = String(r.OBJ_ID ?? ''), nm = String(r.OBJ_NM ?? '');
      const it = {id: String(r.ITM_ID ?? ''), name: String(r.ITM_NM ?? '').trim(), up: String(r.UP_ITM_ID ?? '').trim()};
      if (/^ITEM$|^T$/i.test(oid) || nm === '항목') { items.push(it); continue; }
      if (!objs.has(oid)) objs.set(oid, {id: oid, name: nm, items: []});
      objs.get(oid).items.push(it);
    }
    for (const o of objs.values()) console.log(`${o.id} ${o.name}: ${o.items.length}개 | ${o.items.slice(0, 14).map(i => `${i.id}=${i.name}${i.up ? '<' + i.up : ''}`).join(', ').slice(0, 520)}`);
    await mkdir(RAW, {recursive: true});
    await writeFile(path.join(RAW, `meta_${a[1]}.json`), JSON.stringify({objs: [...objs.values()], items}));
  } else if (cmd === 'data') {
    const [org, tbl, period, name, ...rest] = a;
    const opt = Object.fromEntries(rest.filter(x => /^(itm|prd)=/.test(x)).map(x => x.split('=')));
    const objs = rest.filter(x => !/^(itm|prd)=/.test(x));
    const p = {method: 'getList', orgId: org, tblId: tbl, itmId: opt.itm ?? 'ALL', prdSe: opt.prd ?? 'Y', startPrdDe: period.split('~')[0], endPrdDe: period.split('~').pop()};   // 시점은 2024 또는 202401~202412
    objs.forEach((v, i) => { p[`objL${i + 1}`] = v; });
    const rows = await get('https://kosis.kr/openapi/Param/statisticsParameterData.do', p);
    await mkdir(RAW, {recursive: true});
    await writeFile(path.join(RAW, `${name}.json`), JSON.stringify(rows));
    const r0 = rows[0] ?? {};
    console.log(`${rows.length}행 저장: ${name}.json | ${r0.TBL_NM ?? ''} | 시점 ${r0.PRD_DE ?? ''} | 갱신 ${r0.LST_CHN_DE ?? ''} | 단위 ${[...new Set(rows.map(r => r.UNIT_NM))].join('/')}`);
  } else console.log('list | meta | data');
} catch (e) { console.log('실패:', e.message); process.exit(1); }
