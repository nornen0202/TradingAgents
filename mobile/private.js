
(() => {
  'use strict';
  let serial = 0;
  const rendered = new WeakMap();
  const node = (tag, text) => { const el = document.createElement(tag); if (text != null) el.textContent = text; return el; };
  function inline(parent, text) {
    const pattern = /(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\(https?:\/\/[^\s)]+\))/g;
    let start = 0;
    for (const match of String(text).matchAll(pattern)) {
      parent.append(document.createTextNode(text.slice(start, match.index)));
      const value = match[0];
      if (value.startsWith('`')) parent.append(node('code', value.slice(1, -1)));
      else if (value.startsWith('**')) parent.append(node('strong', value.slice(2, -2)));
      else {
        const link = value.match(/^\[([^\]]+)\]\((.+)\)$/);
        const a = node('a', link[1]); a.href = link[2]; a.rel = 'noopener noreferrer'; parent.append(a);
      }
      start = match.index + value.length;
    }
    parent.append(document.createTextNode(text.slice(start)));
  }
  const cells = line => line.trim().replace(/^\|/, '').replace(/\|$/, '').split(/(?<!\\)\|/).map(v => v.trim().replace(/\\\|/g, '|'));
  function markdown(source) {
    const article = node('article'); article.className = 'reader-prose';
    const lines = source.split(/\r?\n/); let list = null;
    for (let i = 0; i < lines.length; i += 1) {
      const line = lines[i], value = line.trim();
      if (!value) { list = null; continue; }
      if (/^```/.test(value)) {
        const code = []; i += 1;
        while (i < lines.length && !/^```/.test(lines[i].trim())) code.push(lines[i++]);
        const pre = node('pre'); pre.append(node('code', code.join('\n'))); article.append(pre); list = null; continue;
      }
      if (i + 1 < lines.length && value.includes('|') && cells(lines[i + 1]).every(v => /^:?-{3,}:?$/.test(v))) {
        const table = node('table'), head = node('thead'), body = node('tbody');
        const row = (values, tag) => { const tr = node('tr'); values.forEach(v => { const cell = node(tag); if (tag === 'th') cell.scope = 'col'; inline(cell, v); tr.append(cell); }); return tr; };
        head.append(row(cells(line), 'th')); i += 2;
        while (i < lines.length && lines[i].trim() && lines[i].includes('|')) body.append(row(cells(lines[i++]), 'td'));
        i -= 1; table.append(head, body); article.append(table); list = null; continue;
      }
      const heading = value.match(/^(#{1,6})\s+(.+)$/);
      if (heading) { const h = node('h' + Math.min(4, heading[1].length + 1)); inline(h, heading[2]); article.append(h); list = null; continue; }
      const bullet = value.match(/^(?:[-*+] |\d+\. )(.+)$/);
      if (bullet) {
        const tag = /^\d/.test(value) ? 'ol' : 'ul';
        if (!list || list.tagName.toLowerCase() !== tag) { list = node(tag); if (tag === 'ol') list.start = parseInt(value, 10); article.append(list); }
        const li = node('li'); inline(li, bullet[1]); list.append(li); continue;
      }
      list = null;
      if (/^(---+|\*\*\*+)$/.test(value)) { article.append(node('hr')); continue; }
      const p = node(value.startsWith('> ') ? 'blockquote' : 'p'); inline(p, value.startsWith('> ') ? value.slice(2) : line); article.append(p);
    }
    return article;
  }
  function contents(root) {
    root.querySelectorAll(':scope > .reader-contents').forEach(el => el.remove());
    const headings = [...root.querySelectorAll('h2,h3,h4')].filter(h => !h.closest('.card,.run-card,.reader-contents,[data-reader-source],[hidden]'));
    if (headings.length < 2) return;
    const details = node('details'); details.className = 'reader-contents';
    details.append(node('summary', '이 리포트 목차 · ' + headings.length + '개 항목'));
    const nav = node('nav'); nav.setAttribute('aria-label', '리포트 목차');
    headings.forEach(h => {
      if (!h.id) h.id = 'reader-section-' + (++serial);
      h.dataset.readerHeading = ''; h.tabIndex = -1;
      const a = node('a', h.textContent); a.href = '#' + h.id;
      if (h.tagName !== 'H2') a.className = 'reader-subsection';
      a.addEventListener('click', event => {
        event.preventDefault();
        for (let ancestor = h.parentElement; ancestor; ancestor = ancestor.parentElement) if (ancestor.tagName === 'DETAILS') ancestor.open = true;
        h.scrollIntoView({block: 'start'}); h.focus({preventScroll: true});
      }); nav.append(a);
    });
    details.append(nav); root.prepend(details);
  }
  function enhance(root) {
    if (!root) return;
    root.querySelectorAll('pre[data-report-markdown]').forEach(pre => {
      const previous = rendered.get(pre);
      if (previous && previous.source === pre.textContent) return;
      const article = markdown(pre.textContent);
      if (previous) previous.article.replaceWith(article);
      else {
        const details = node('details'); details.dataset.readerSource = '';
        details.append(node('summary', 'Markdown 원문 보기'));
        pre.before(article, details); details.append(pre);
      }
      rendered.set(pre, {source: pre.textContent, article});
    });
    root.querySelectorAll('table').forEach(table => {
      if (table.closest('.reader-table,.account-table-wrap,.summary-scroll')) return;
      const wrap = node('div'); wrap.className = 'reader-table'; wrap.tabIndex = 0;
      wrap.setAttribute('role', 'region'); wrap.setAttribute('aria-label', '리포트 표 · 가로로 스크롤하여 전체 보기');
      table.before(wrap); wrap.append(table);
    });
    root.querySelectorAll('.grid').forEach(grid => {
      const cards = [...grid.querySelectorAll(':scope > a.card')];
      if (cards.length < 2 || grid.dataset.readerSearch) return;
      grid.dataset.readerSearch = 'true';
      const box = node('div'); box.className = 'reader-search';
      const input = node('input'); input.type = 'search'; input.placeholder = '제목 · 종목 · 채널 · 키워드'; input.id = 'report-search-' + (++serial);
      const label = node('label', '리포트 찾기'); label.htmlFor = input.id;
      const status = node('p'); status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite');
      const update = () => {
        const terms = input.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean); let count = 0;
        cards.forEach(card => { card.hidden = !terms.every(t => card.textContent.toLocaleLowerCase().includes(t)); if (!card.hidden) count += 1; });
        status.textContent = cards.length + '개 중 ' + count + '개 표시' + (count ? '' : ' · 검색어를 지우거나 다른 키워드를 입력하세요.');
      };
      input.addEventListener('input', update); box.append(label, input, status); grid.before(box); update();
    });
    contents(root);
  }
  window.TradingAgentsReader = {enhance};
  const main = document.querySelector('main');
  if (main && !main.hasAttribute('data-reader-dynamic')) enhance(main);
  if (main) {
    const top = node('button', '↑ 맨 위'); top.type = 'button'; top.className = 'reader-back'; top.setAttribute('aria-label', '리포트 맨 위로 이동');
    top.addEventListener('click', () => { const target = document.querySelector('h1') || main; target.tabIndex = -1; target.scrollIntoView({block: 'start'}); target.focus({preventScroll: true}); });
    document.body.append(top);
  }
})();
(() => {
  'use strict';
  const status = document.getElementById('private-status');
  const root = document.getElementById('private-root');
  const tabs = document.getElementById('private-tabs');
  const pipelineExplainer = document.querySelector('.pipeline-explainer');
  if (pipelineExplainer && matchMedia('(max-width: 659px)').matches) pipelineExplainer.open = false;
  const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (ch) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const numeric = (value) => (typeof value === 'number' || (typeof value === 'string' && value.trim() !== '')) && Number.isFinite(Number(value)) ? Number(value) : NaN;
  const fmt = (value) => Number.isFinite(numeric(value)) ? Number(value).toLocaleString(undefined, {maximumFractionDigits: 2}) : '-';
  const dateTime = (value) => {
    const parsed = new Date(value || '');
    if (!Number.isFinite(parsed.getTime())) return '-';
    return new Intl.DateTimeFormat('ko-KR', {year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', timeZoneName: 'short'}).format(parsed);
  };
  const actionLabels = {
    NONE: '추가 행동 없음', NO_ACTION: '분석 결론 유지', HOLD: '보유 유지', WATCH: '관심 종목으로 관찰',
    WATCH_TRIGGER: '조건 충족 여부 관찰', WATCH_RISK: '위험 조건 관찰', WAIT: '조건 확인 전 대기', AVOID: '신규 매수 회피',
    BULLISH: '긍정적 관점', NEUTRAL: '중립적 관점', BEARISH: '보수적 관점',
    STARTER: '초기 분할매수', STARTER_NOW: '초기 분할매수 검토',
    STARTER_IF_TRIGGERED: '조건 충족 시 신규 분할매수',
    ADD: '분할 추가매수', ADD_NOW: '분할 추가매수 검토', BUY: '매수 검토', BUY_NOW: '매수 검토',
    ADD_IF_TRIGGERED: '조건 충족 시 추가 매수',
    REDUCE: '비중 축소', REDUCE_NOW: '비중 축소 검토', TRIM_NOW: '일부 축소 검토',
    TRIM_TO_FUND: '현금이 꼭 필요할 때 자금 마련 후보',
    REDUCE_RISK: '리스크 축소', REDUCE_IF_TRIGGERED: '조건 충족 시 비중 축소',
    TAKE_PROFIT: '이익 실현', TAKE_PROFIT_NOW: '이익 실현 검토', TAKE_PROFIT_IF_TRIGGERED: '조건 충족 시 이익 실현',
    STOP_LOSS: '손절 검토', STOP_LOSS_NOW: '손절 검토', STOP_LOSS_IF_TRIGGERED: '조건 충족 시 손절',
    EXIT: '청산 검토', EXIT_NOW: '청산 검토', EXIT_IF_TRIGGERED: '조건 충족 시 청산', SELL: '매도 검토',
    FULL_EXIT: '전량 정리', PARTIAL_20: '20% 분할 매도', PARTIAL_35: '35% 분할 매도',
    CUSTOM: '세부 실행 계획 확인'
  };
  const internalCode = (value) => /^[A-Z][A-Z0-9_]*$/.test(String(value || '').trim());
  const actionLabel = (value) => {
    const text = String(value || '').trim();
    if (!text) return '';
    return actionLabels[text.toUpperCase()] || (internalCode(text) ? '세부 실행 계획 확인' : text);
  };
  const actionKind = (value) => {
    const text = String(value || '').trim().toUpperCase();
    if (/SELL|EXIT|STOP_LOSS|청산|손절|매도/.test(text)) return 'sell';
    if (/REDUCE|TRIM|TAKE_PROFIT|축소|익절|이익 실현/.test(text)) return 'reduce';
    if (/AVOID|NO_ENTRY|회피|보류/.test(text)) return 'avoid';
    if (/BUY|ADD|STARTER|매수|진입/.test(text)) return 'buy';
    if (/HOLD|WAIT|WATCH|보유|관찰|대기/.test(text)) return 'hold';
    return 'research';
  };
  const isDirectional = (value) => actionKind(value) !== 'research';
  const won = (value) => {
    if (!Number.isFinite(numeric(value))) return '-';
    return new Intl.NumberFormat('ko-KR', {style: 'currency', currency: 'KRW', maximumFractionDigits: 0, signDisplay: 'always'}).format(Number(value));
  };
  const percent = (value) => Number.isFinite(numeric(value)) ? new Intl.NumberFormat('ko-KR', {style: 'percent', maximumFractionDigits: 1}).format(Number(value)) : '-';
  const sizingText = (delta, target) => combineDistinct(
    Number.isFinite(numeric(delta)) && Number(delta) !== 0 ? `조정 금액 ${won(delta)}` : '',
    Number.isFinite(numeric(target)) && Number(target) >= 0 && Number(target) <= 1 ? `목표 비중 ${percent(target)}` : '',
  );
  const query = new URLSearchParams(location.search);
  const requestedMarket = query.get('market') === 'us' ? 'us' : 'kr';
  const requestedRun = query.get('run') || '';
  let expiryTimer;

  function investorText(value) {
    let text = String(value == null ? '' : value);
    const replacements = [
      [/\blive recheck\b/gi, '실시간 재확인'],
      [/\bpacket\b/gi, '분석 자료'],
      [/패킷/g, '분석 자료'],
      [/파일럿/g, '시험 진입'],
      [/\bthesis\b/gi, '투자 논지'],
      [/\bconfidence\b/gi, '신뢰도'],
      [/\bsizing\b/gi, '비중 조절'],
      [/\bexecution\b/gi, '실행 판단'],
      [/\blive\b/gi, '실시간'],
      [/\bgate\b/gi, '확인 절차'],
      [/\bcurrent\b/gi, '최신'],
    ];
    for (const [source, target] of replacements) text = text.replace(source, target);
    text = text
      .replace(/새 최신/g, '새로운 최신')
      .replace(/분석 자료이(?=\s)/g, '분석 자료가')
      .replace(/분석 자료과/g, '분석 자료와');
    return text;
  }
  function valueText(value) {
    if (value == null || value === '') return '';
    if (Array.isArray(value)) return value.map(valueText).filter(Boolean).join(' · ');
    if (typeof value === 'object') {
      for (const field of ['text', 'label', 'summary', 'condition', 'action', 'description', 'stance']) {
        if (value[field]) return valueText(value[field]);
      }
      return '';
    }
    return investorText(value);
  }
  function combineDistinct(...values) {
    const parts = values.map(valueText).map((value) => value.trim()).filter(Boolean);
    return [...new Set(parts)].join(' · ');
  }
  function conditionItems(value) {
    if (value == null || value === '') return [];
    if (Array.isArray(value)) return value.flatMap(conditionItems);
    if (typeof value === 'object') {
      for (const field of ['condition', 'text', 'label', 'summary', 'description']) {
        if (value[field]) return conditionItems(value[field]);
      }
      return [];
    }
    const text = investorText(value).trim();
    if (!text || /^(?:none|n\/a|custom|unknown|-+)$/i.test(text)) return [];
    return text.split(/\s+(?:\/|\||·)\s+|\n+/).map((item) => item.trim()).filter(Boolean);
  }
  function distinctConditions(...values) {
    const seen = new Set();
    const result = [];
    values.flatMap(conditionItems).forEach((item) => {
      const key = item.replace(/\s+/g, ' ').trim().toLocaleLowerCase();
      if (!seen.has(key)) { seen.add(key); result.push(item); }
    });
    return result;
  }
  function fullConditions(...values) { return distinctConditions(...values).join(' · '); }
  function humanPlan(value) {
    if (value == null || value === '') return '';
    if (typeof value === 'string') {
      const text = value.trim();
      if (!text || /^CUSTOM$/i.test(text)) return '';
      return internalCode(text) ? actionLabel(text) : investorText(text);
    }
    if (Array.isArray(value)) return combineDistinct(...value.map(humanPlan));
    if (typeof value === 'object') {
      for (const field of ['text', 'summary', 'plan', 'description', 'action', 'label']) {
        if (value[field]) return humanPlan(value[field]);
      }
      if (value.enabled === false) return '';
      const stages = [1, 2, 3].map((stage) => {
        const fraction = value[`stage_${stage}_fraction`];
        return Number.isFinite(Number(fraction)) ? `${stage}차 ${percent(fraction)}` : '';
      }).filter(Boolean);
      return stages.length ? `단계 실행 비중 ${stages.join(' · ')}` : '';
    }
    return '';
  }
  function tickerKeys(value) {
    const ticker = String(value || '').trim().toUpperCase();
    const result = ticker ? [ticker] : [];
    if (ticker.endsWith('.KS') || ticker.endsWith('.KQ')) result.push(ticker.slice(0, -3));
    return result;
  }
  const strategyIndexes = new WeakMap();
  function workStrategy(item, ticker) {
    if (((item.integrated_report || {}).lineage || {}).current_action_cards_enriched === false) return {};
    if (!strategyIndexes.has(item)) {
      const index = new Map();
      for (const field of ['integrated_report']) {
        const structured = ((item[field] || {}).structured_report || {});
        for (const strategy of structured.strategies || []) {
          for (const key of tickerKeys(strategy.ticker)) if (!index.has(key)) index.set(key, strategy);
        }
      }
      strategyIndexes.set(item, index);
    }
    const index = strategyIndexes.get(item);
    return tickerKeys(ticker).map((key) => index.get(key)).find(Boolean) || {};
  }
  function normalizeRole(value, held) {
    if (held) return 'HOLDING';
    const role = String(value || '').toUpperCase();
    if (role.includes('HOLD') || role.includes('OWN') || role.includes('보유')) return 'HOLDING';
    if (role.includes('NEW') || role.includes('SCANNER') || role.includes('DISCOVERY') || role.includes('신규')) return 'NEW_CANDIDATE';
    return 'WATCHLIST';
  }
  const roleLabel = (role) => ({HOLDING: '보유', WATCHLIST: '관심', NEW_CANDIDATE: '신규 후보'}[role] || '관심');

  function immediateContractComplete(market) {
    const coverage = (market || {}).universe_coverage || {};
    const provenance = (market || {}).provenance || {};
    const source = (market || {}).source || {};
    const quality = (market || {}).quality || {};
    const guardrails = (market || {}).guardrails || {};
    const expected = numeric(coverage.expected_analysis_count);
    const total = numeric(coverage.analysis_total_count);
    const successful = numeric(coverage.analysis_successful_count);
    const zeroCounts = [
      coverage.missing_holding_count,
      coverage.missing_watchlist_count,
      coverage.missing_analysis_count,
      coverage.analysis_failed_count,
    ].every((value) => Number.isInteger(numeric(value)) && numeric(value) === 0);
    const runId = String((market || {}).run_id || '');
    const universeMode = String(coverage.ticker_universe_mode || '').toLowerCase();
    const accountReady = !['config_plus_account', 'account_only'].includes(universeMode)
      || String(coverage.account_snapshot_status || '').toLowerCase() === 'loaded';
    const boundRunIds = [
      provenance.surface_run_id,
      provenance.manifest_run_id,
      provenance.universe_source_run_id,
      provenance.decision_bundle_run_id,
    ].map((value) => String(value || ''));
    return coverage.status === 'COMPLETE'
      && coverage.complete === true
      && Number.isInteger(expected) && expected > 0
      && Number.isInteger(total) && total === expected
      && Number.isInteger(successful) && successful === expected
      && zeroCounts
      && accountReady
      && String((market || {}).manifest_status || '').toLowerCase() === 'success'
      && String(source.status || '').toLowerCase() === 'success'
      && (market || {}).decision_ready === true
      && quality.decision_ready === true
      && guardrails.decision_ready === true
      && runId !== ''
      && boundRunIds.every((value) => value === runId);
  }
  function sourceTime(value) {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(value)) return NaN;
    const day = new Date(value.slice(0, 10) + 'T00:00:00Z');
    return Number.isFinite(day.getTime()) && day.toISOString().startsWith(value.slice(0, 10)) ? Date.parse(value) : NaN;
  }
  function marketDataDeadline(item) {
    const receipt = item.freshness_receipt || {};
    const oldest = sourceTime(receipt.market_data_oldest_at);
    const latest = sourceTime(receipt.market_data_latest_at);
    const maxAge = receipt.execution_max_age_seconds;
    if (receipt.market_data_status !== 'FRESH' || !(oldest <= latest && latest <= Date.now())
        || !Number.isFinite(maxAge) || maxAge <= 0) return NaN;
    return Math.min(sourceTime((item.guardrails || {}).valid_until), oldest + Math.min(maxAge, 600) * 1000);
  }
  function analysisVerified(item) {
    const attempt = item.latest_attempt || {};
    const complete = item.latest_completed_analysis || {};
    const started = sourceTime(attempt.started_at);
    const finished = sourceTime(complete.finished_at);
    return Boolean(attempt.run_id && attempt.run_id === complete.run_id
      && complete.run_id === (item.freshness_receipt || {}).analysis_run_id
      && String(attempt.status).toUpperCase() === 'SUCCESS'
      && String(complete.status).toUpperCase() === 'SUCCESS'
      && started <= finished && finished <= Date.now());
  }
  function marketExecutionBlocked(item) {
    return !analysisVerified(item) || item.source_health !== 'OK'
      || (item.universe_coverage || {}).complete !== true
      || (item.guardrails || {}).expired_at_build === true || !(marketDataDeadline(item) > Date.now());
  }
  function planAccountDeadline(item) {
    const plan = item.trade_plan || {};
    const receipt = item.freshness_receipt || {};
    const account = sourceTime(plan.account_asof);
    return plan.account_fresh === true && receipt.account_snapshot_health === 'VALID'
      && account === sourceTime(receipt.account_as_of) && account <= Date.now()
      ? account + 86400000 : NaN;
  }
  function planBlocked(item) {
    return marketExecutionBlocked(item) || !(planAccountDeadline(item) > Date.now());
  }
  function baseLiveReadiness(row, market) {
    const quality = row.quality || {};
    if (marketExecutionBlocked(market)) {
      return {code: 'RECHECK', label: '장중 적용 보류', note: '최신 전체 분석과 시세가 확인되면 장중 조건을 다시 평가합니다.'};
    }
    const valid = sourceTime(quality.row_valid_until);
    if (quality.expired_at_build === true || !Number.isFinite(valid) || valid <= Date.now()) {
      return {code: 'RECHECK', label: '주문 전 실시간 확인', note: '이 종목의 실시간 조건을 다시 확인하세요.'};
    }
    const declared = String(quality.investor_state || 'UNAVAILABLE').toUpperCase();
    if (declared === 'READY' && (
      !immediateContractComplete(market)
      || quality.execution_ready !== true
      || quality.generated_in_current_run !== true
    )) return {code: 'RECHECK', label: '주문 전 실시간 확인', note: '분석 커버리지와 주문 조건을 한 번 더 확인하세요.'};
    if (declared === 'READY') return {code: 'READY', label: '실시간 조건 확인됨', note: '표시된 조건과 주문 수량을 최종 확인하세요.'};
    if (declared === 'CONDITIONAL') return {code: 'CONDITIONAL', label: '조건 확인 후 실행', note: '아래 진입·축소 조건이 실제로 충족됐는지 확인하세요.'};
    if (declared === 'RECHECK') return {code: 'RECHECK', label: '주문 전 실시간 확인', note: '분석 시점 이후 가격과 주문 조건을 다시 확인하세요.'};
    return {code: 'RESEARCH', label: '분석 시점 참고', note: '실시간 데이터 확인 후 전략을 적용하세요.'};
  }
  const workReadinessPolicy = {
    READY_NOW: {code: 'READY', label: '실시간 조건 확인됨', note: 'Work 분석은 현재 실행 가능으로 분류했습니다. 표시된 조건과 주문 수량을 최종 확인하세요.'},
    WAIT_FOR_TRIGGER: {code: 'CONDITIONAL', label: '조건 확인 후 실행', note: 'Work 분석의 진입·축소 조건이 실제로 충족되기 전에는 실행하지 마세요.'},
    NEEDS_LIVE_RECHECK: {code: 'RECHECK', label: '주문 전 실시간 확인', note: '분석 결론은 유지하되 현재가·거래량·호가를 다시 확인하세요.'},
    MARKET_CLOSED: {code: 'RECHECK', label: '개장 후 다시 확인', note: '시장 폐장 중 생성된 판단입니다. 개장 후 가격과 주문 가능 상태를 다시 확인하세요.'},
    DATA_OUTAGE: {code: 'RECHECK', label: '데이터 복구 후 확인', note: '필수 데이터가 중단됐습니다. 데이터 복구와 최신 시세를 확인하기 전에는 실행하지 마세요.'},
    RESEARCH_ONLY: {code: 'RESEARCH', label: '분석 참고 전용', note: '리서치 전용 판단이며 현재 주문 행동으로 사용하지 마세요.'},
  };
  const readinessSeverity = (code) => ({READY: 0, CONDITIONAL: 1, RECHECK: 2, RESEARCH: 3}[code] ?? 3);
  function liveReadiness(row, market, strategy) {
    const base = baseLiveReadiness(row, market);
    const workExecution = strategy.execution || {};
    const declared = String(workExecution.readiness || '').trim().toUpperCase();
    if (!declared) return base;
    const configured = workReadinessPolicy[declared];
    const workGate = configured
      ? {...configured}
      : {code: 'RECHECK', label: 'Work 상태 재확인', note: `알 수 없는 Work 준비 상태(${declared})입니다. 주문 전에 원본 분석을 다시 확인하세요.`};
    const explicitRechecks = valueText(workExecution.required_rechecks);
    if (explicitRechecks && workGate.code !== 'READY') workGate.note = explicitRechecks;
    return readinessSeverity(workGate.code) >= readinessSeverity(base.code) ? workGate : base;
  }
  function sourceChips(value) {
    const entries = Array.isArray(value)
      ? value
      : value && typeof value === 'object'
        ? Object.entries(value).map(([source, detail]) => ({source, detail}))
        : [];
    return entries.map((item) => {
      const source = valueText(item.source || item.name || item.label || item.channel || '출처');
      const detail = valueText(item.detail || item.summary || item.contribution || item.weight || item.confidence || '반영');
      return `<span class="source-chip">${esc(source)} · ${esc(detail)}</span>`;
    }).join('');
  }
  function companyName(row, strategy) {
    const ticker = String(row.ticker || strategy.ticker || '').trim();
    const identities = new Set(tickerKeys(ticker));
    for (const candidate of [row.display_name, strategy.display_name]) {
      const text = String(candidate || '').trim();
      if (text && !identities.has(text.toUpperCase())) return text;
    }
    return ticker || '종목명 확인 필요';
  }
  function evidenceItems(thesis, strategy) {
    const result = [];
    const add = (value, impact = 'mixed', meta = '') => {
      const text = valueText(value).trim();
      if (!text || result.some((item) => item.text === text)) return;
      result.push({text, impact: String(impact || 'mixed').toLowerCase(), meta});
    };
    for (const item of thesis.major_news_issues || []) {
      if (typeof item === 'string') add(item);
      else if (item && typeof item === 'object') add(
        combineDistinct(item.title, item.reason, item.investor_implication),
        item.impact,
        combineDistinct(item.source, item.occurred_at ? dateTime(item.occurred_at) : ''),
      );
    }
    for (const item of thesis.bullish_drivers || thesis.strength_drivers || []) add(item, 'bullish');
    for (const item of thesis.bearish_drivers || thesis.weakness_drivers || []) add(item, 'bearish');
    for (const item of strategy.source_contributions || []) {
      if (!item || typeof item !== 'object') continue;
      add(
        combineDistinct(item.reason, item.summary, item.contribution),
        item.direction || item.impact,
        combineDistinct(item.source, item.event_key),
      );
    }
    if (!result.length) for (const item of thesis.rationale || []) add(item, 'mixed');
    return result.slice(0, 8);
  }
  function evidenceList(thesis, strategy) {
    const items = evidenceItems(thesis, strategy);
    if (!items.length) return '';
    return `<div class="card-rationale"><strong>주요 뉴스·이슈와 강약 이유</strong><ul class="evidence-list">${items.map((item) => `<li class="${['bullish','bearish'].includes(item.impact) ? item.impact : 'mixed'}">${esc(item.text)}${item.meta ? `<small>${esc(item.meta)}</small>` : ''}</li>`).join('')}</ul></div>`;
  }
  function signalStrip(row, confidence) {
    const numericConfidence = numeric(confidence);
    const confidenceWidth = Number.isFinite(numericConfidence) ? Math.max(0, Math.min(100, numericConfidence * 100)) : 0;
    const change = numeric(row.price_change_pct);
    const changeText = Number.isFinite(change) ? `${change > 0 ? '+' : ''}${change.toFixed(2)}%` : '-';
    return `<div class="signal-strip" aria-label="핵심 신호 요약">
      <div class="signal"><span>분석 신뢰도</span><strong>${Number.isFinite(numericConfidence) ? percent(numericConfidence) : '-'}</strong><meter class="confidence-track" min="0" max="100" value="${confidenceWidth}" aria-label="분석 신뢰도">${confidenceWidth}%</meter></div>
      <div class="signal"><span>당일 등락</span><strong>${esc(changeText)}</strong></div>
      <div class="signal"><span>상대 거래량</span><strong>${fmt(row.relative_volume)}배</strong></div>
    </div>`;
  }
  function rowPriority(row, strategy) {
    const action = row.portfolio_action || {};
    const code = `${action.action_now || ''} ${action.action_if_triggered || ''} ${(strategy.execution || {}).action_now || ''} ${(strategy.thesis || {}).stance || ''}`.toUpperCase();
    let score = /EXIT|STOP|SELL|REDUCE|TRIM|TAKE_PROFIT/.test(code) ? 100 : /BUY|ADD|STARTER/.test(code) ? 80 : row.is_held ? 50 : 20;
    const rank = Number(strategy.rank ?? row.portfolio_priority ?? row.table_priority ?? row.display_priority);
    if (Number.isFinite(rank)) score += Math.max(0, 20 - rank);
    return score;
  }
  function analysisDirection(row, strategy) {
    const plan = row.research_plan;
    if (plan && plan.status === 'DATED_PLAN') {
      const thesis = plan.thesis || {};
      const entry = [thesis.conditional_entry_action, thesis.entry_action].some((value) => ['STARTER', 'ADD'].includes(value));
      return {text: plan.headline, kind: entry ? 'buy' : actionKind(thesis.stance)};
    }
    const thesis = strategy.thesis || row.thesis || {};
    const workExecution = strategy.execution || {};
    const action = row.portfolio_action || {};
    const workCandidates = [
      thesis.stance,
      workExecution.action_now,
    ];
    const workSelected = workCandidates.find(isDirectional);
    if (workSelected) {
      if (actionKind(workSelected) === 'buy' && (thesis.stance_basis || (row.thesis || {}).stance_basis) === 'CONDITIONAL_ENTRY') {
        return {text: row.is_held ? '조건 확인 후 추가매수 검토' : '조건 확인 후 분할매수 검토', kind: 'buy'};
      }
      return {text: actionLabel(workSelected), kind: actionKind(workSelected)};
    }
    const rowCandidates = [
      row.strategy_code,
      row.strategy_ko,
    ];
    const rowSelected = rowCandidates.find(isDirectional);
    const weakRowConclusion = /^(DATA_CHECK|RESEARCH|RESEARCH_ONLY|ANALYSIS_ONLY|CUSTOM)$/.test(String(row.strategy_code || '').trim().toUpperCase())
      || /분석 참고|데이터 확인|추가 분석/.test(String(row.strategy_ko || ''));
    const fallbackCandidates = [
      action.action_now,
      action.portfolio_relative_action,
    ];
    const conditional = [
      workExecution.action_if_triggered,
      action.action_if_triggered,
    ].find((value) => {
      const kind = actionKind(value);
      return isDirectional(value) && ['buy', 'reduce', 'sell', 'avoid'].includes(kind);
    });
    if ((!rowSelected || weakRowConclusion) && conditional) {
      const conditionalKind = actionKind(conditional);
      const conditionalText = {
        buy: row.is_held === true ? '조건 확인 후 추가매수 검토' : '조건 확인 후 분할매수 검토',
        reduce: '조건 확인 후 일부 축소 검토',
        sell: '조건 확인 후 매도·청산 검토',
        avoid: '신규 매수 보류',
      }[conditionalKind];
      return {text: conditionalText, kind: conditionalKind};
    }
    const selected = rowSelected || fallbackCandidates.find(isDirectional);
    const selectedKind = actionKind(selected);
    return {
      text: selected ? actionLabel(selected) : '추가 분석 후 방향 결정',
      kind: selectedKind,
    };
  }
  function currentExecutionAction(row, action) {
    const delta = Number(action.delta_krw_now);
    const code = String(action.action_now || '').trim().toUpperCase();
    if (Number.isFinite(delta) && delta < 0) {
      return combineDistinct(actionLabel(code || 'REDUCE'), won(delta));
    }
    if (Number.isFinite(delta) && delta > 0) {
      return combineDistinct(actionLabel(code || 'BUY'), won(delta));
    }
    if (row.is_held === true) return '현재 주문 없음 · 기존 보유 유지';
    return '현재 주문 없음';
  }
  function accountGuidance(row, action) {
    const relative = String(action.portfolio_relative_action || '').trim().toUpperCase();
    const reasonCodes = new Set((action.relative_action_reason_codes || []).map((value) => String(value || '').trim().toUpperCase()));
    if (relative === 'TRIM_TO_FUND') {
      if (reasonCodes.has('CONCENTRATION')) {
        return '계좌 내 비중이 높아 추가 매수는 제한합니다. 현재 매도 지시가 아니며, 현금이 꼭 필요한 경우에만 자금 마련 후보로 검토합니다.';
      }
      if (reasonCodes.has('OPPORTUNITY_COST')) {
        return '현재 매도 지시가 아닙니다. 더 우선순위가 높은 조건부 후보가 실제 발동하고 현금이 부족할 때만 축소 후보로 재검토합니다.';
      }
      if (reasonCodes.has('NO_COVERAGE')) {
        return '현재 매도 지시가 아닙니다. 최신 종목 분석이 확보되지 않은 상태이므로 추가 매수는 멈추고, 현금이 필요할 때만 보수적으로 축소를 재검토합니다.';
      }
      return '현재 매도 지시가 아닙니다. 다른 종목의 발동 조건과 계좌 현금을 함께 확인한 뒤에만 자금 마련 후보로 재검토합니다.';
    }
    if (['REDUCE_RISK', 'TAKE_PROFIT', 'STOP_LOSS', 'EXIT'].includes(relative)) {
      const delta = Number(action.delta_krw_now);
      if (!Number.isFinite(delta) || delta >= 0) {
        return combineDistinct(
          '현재 매도 지시가 아닙니다.',
          `${actionLabel(relative)} 조건이 실시간으로 확인될 때만 축소·매도를 재검토합니다.`,
          action.relative_action_reason,
        );
      }
      return combineDistinct(actionLabel(relative), action.relative_action_reason);
    }
    return '';
  }
  function strategyActivationAction(thesis, workExecution, action, hasWork) {
    const workTriggered = workExecution.action_if_triggered
      ? actionLabel(workExecution.action_if_triggered)
      : '';
    const sizing = humanPlan(thesis.position_sizing);
    if (hasWork && workTriggered) return combineDistinct(workTriggered, sizing);
    if (hasWork && sizing) {
      const stanceKind = actionKind(thesis.stance);
      const label = {
        buy: '조건 충족 시 신규·추가 매수 검토',
        hold: '관찰 조건 충족 시 투자 논지 재평가',
        reduce: '조건 충족 시 비중 축소',
        sell: '조건 충족 시 매도·청산',
        avoid: '신규 매수 보류 유지',
        research: /신규|시험|매수|진입|비중/.test(sizing)
          ? '조건 충족 시 신규·추가 매수 재검토'
          : '조건 확인 후 전략 방향 재분석',
      }[stanceKind];
      return combineDistinct(label, sizing);
    }
    return combineDistinct(
      action.action_if_triggered ? actionLabel(action.action_if_triggered) : '',
      sizingText(action.delta_krw_if_triggered, action.target_weight_if_triggered),
      humanPlan(action.sell_size_plan),
    ) || '조건 확인 후 전략 방향 재분석';
  }
  const researchStatus = {MET: '가격 조건 충족', NOT_MET: '가격 조건 미충족', BOUNDARY: '가격 경계값', EVIDENCE_NEEDED: '증빙 필요'};
  const researchStage = {intraday: '장중', close: '정규장 종가', next_day: '다음 거래일', two_bar: '연속 두 봉'};
  const zeroPlanReasons = {NO_TRADE_INTENT:'관망·추가 매매 없음', ZERO_ALLOCATION:'추가 배정 없음', CASH_BUFFER_SHORTFALL:'현금 보유 기준 부족', NO_BUYING_POWER:'주문가능금액 없음', ALLOCATION_BELOW_ONE_SHARE:'목표 수량 1주 미만', NO_SELLABLE_WHOLE_SHARE:'매도가능 정수 수량 없음', REMAINING_CASH_BELOW_ONE_SHARE:'잔여 예산 부족'};
  function researchPrice(value, currency) {
    return currency === 'USD' && Number.isFinite(numeric(value))
      ? '$' + Number(value).toLocaleString('ko-KR', {minimumFractionDigits: 2, maximumFractionDigits: 4})
      : planMoney(value, currency);
  }
  function researchLevel(level) {
    const format = (value) => level.currency === 'USD' ? researchPrice(value, level.currency) : fmt(value);
    const range = level.low != null && level.high != null ? `${format(level.low)}~${format(level.high)}` : format(level.price);
    return `${level.label || '원분석 가격선'} ${range}${level.currency && level.currency !== 'USD' ? ' ' + level.currency : ''}`;
  }
  function kisUsDaily(quote) {
    return quote?.kind === 'KIS_DAILY_CLOSE' || (quote?.kind === 'REGULAR_CLOSE' && quote.source === 'KIS' && quote.currency === 'USD');
  }
  function kisKrDaily(quote) {
    return quote?.kind === 'KIS_KR_DAILY_CLOSE'
      || (quote?.kind === 'REGULAR_CLOSE' && quote.source === 'KIS' && quote.currency === 'KRW');
  }
  function confirmedKrClose(quote) {
    return quote.kind === 'REGULAR_CLOSE' && quote.verification === 'MATCHED' && quote.official_close?.source === 'KRX_OPEN_API';
  }
  function researchQuote(quote) {
    if (!quote) return '';
    const received = (item) => `수신 ${dateTime(item.observed_at)}${item.provider_response_at ? ' · HTTP 응답 ' + dateTime(item.provider_response_at) : ''}`;
    if (kisKrDaily(quote)) {
      const price = (value) => researchPrice(value, quote.currency);
      const official = quote.official_close;
      const status = confirmedKrClose(quote) ? 'KRX 정규장 확정 종가'
        : quote.verification === 'CONFLICT' ? '종가 후보 불일치' : 'KRX 공식 종가 미확인';
      const requested = quote.requested_market === 'J' ? 'KRX 요청 J' : '저장 관측';
      const primary = `KIS 비수정 일봉 ${price(quote.price)} (${requested} · ${received(quote)})`;
      const independent = official ? ` · KRX ${official.board} 공표 종가 ${price(official.price)} (${received(official)})` : '';
      const previous = (quote.previous_observations || []).map((item) =>
        `${item.source === 'KRX_OPEN_API' ? '이전 KRX 공표' : '이전 KIS 관측'} ${price(item.price)} (${received(item)})`);
      const [low, high] = quote.price_range || [];
      const range = low < high ? ` · 가격 후보 범위 ${price(low)}~${price(high)}` : '';
      return `${quote.session} · ${status} · 정규장 달력 마감 ${dateTime(quote.event_at)} · ${primary}${independent}${previous.length ? ' · ' + previous.join(' · ') : ''}${range}`;
    }
    if (kisUsDaily(quote)) {
      const reread = quote.recheck;
      const received = (item) => `조회 ${dateTime(item.observed_at)}${item.provider_response_at ? ' · HTTP 응답 ' + dateTime(item.provider_response_at) : ''}`;
      const initial = `${quote.session} KIS ${quote.exchange || ''} 비수정 일봉 ${researchPrice(quote.price, quote.currency)} (${received(quote)})`;
      const comparison = reread ? ` · 재조회 ${researchPrice(reread.price, quote.currency)} (${received(reread)})${reread.price !== quote.price ? ' · 값 차이' : ' · 값 일치'}` : ' · 재조회 근거 없음';
      const earlier = (quote.previous_range || []).map((item) => `${researchPrice(item.price, quote.currency)} (${received(item)})`).join(', ');
      return `${initial}${comparison}${earlier ? ' · 이전 생성본 ' + earlier : ''} · 거래소 공식 종가 확인 필요`;
    }
    const label = {REGULAR_CLOSE: '정규장 확정 종가', REGULAR_QUOTE: '정규장 관측', DELAYED_REGULAR_QUOTE: '정규장 지연 관측', HISTORICAL_REGULAR_QUOTE: '이전 정규장 관측'}[quote.kind];
    const delay = quote.kind === 'DELAYED_REGULAR_QUOTE' ? ` · ${Math.floor(quote.age_seconds / 60)}분 지연` : '';
    return `${label || '관측 가격'} ${planMoney(quote.price, quote.currency)} · ${dateTime(quote.event_at)} · ${quote.source} ${quote.exchange || ''} · ${quote.currency} 비수정${delay}`;
  }
  function researchDetails(plan) {
    if (!plan) return '';
    const missing = (plan.missing || []).map((line) => `<li>${esc(line)}</li>`).join('');
    if (plan.status !== 'DATED_PLAN') return `<section class="research-plan"><h4>${esc(plan.headline)}</h4><ul>${missing}</ul></section>`;
    const thesis = plan.thesis;
    const lineage = plan.lineage || {};
    const origin = {FULL: '정규 신규 분석', REUSED_FULL: '정규 분석 재사용', DATED_ARCHIVE_REFERENCE: '날짜가 있는 아카이브 판단'}[lineage.status];
    const line = (label, value) => value ? `<p><strong>${esc(label)}</strong><br>${esc(value)}</p>` : '';
    const rules = (plan.ordered_rules || []).map((rule) => `<li><strong>${esc(rule.label)}</strong><br>${esc(rule.text)}</li>`).join('');
    const checks = (plan.price_checks || []).map((check) => {
      const level = check.level || {};
      const observation = check.observation;
      const researchOnly = kisUsDaily(observation) || (kisKrDaily(observation) && !confirmedKrClose(observation));
      return `<li><strong>${esc(researchLevel(level))}</strong>`
        + ` · ${esc(researchStage[level.confirmation] || '확인 방식 확인')}${check.group ? ' · 그룹 ' + esc(check.group) : ''}<br>`
        + `<span class="research-result">${researchOnly && check.status !== 'EVIDENCE_NEEDED' ? (kisUsDaily(observation) ? 'KIS 관측 기준 · ' : '종가 후보 기준 · ') : ''}${esc(researchStatus[check.status])}</span> ${esc(researchQuote(observation))}`
        + (check.intraday_reference ? `<br>${esc(researchQuote(check.intraday_reference.observation))} · 장중 가격만 대조 · ${esc(researchStatus[check.intraday_reference.status])}` : '')
        + (check.needed ? `<br>${esc(check.needed_session ? check.needed_session + ' · ' : '')}${esc(check.needed)}` : '')
        + (check.preceding_observation ? `<br>선행 가격 대조 · ${esc(researchQuote(check.preceding_observation))}` : '')
        + (check.preceding_price_session ? `<br>선행 가격 대조일 ${esc(check.preceding_price_session)} · ${check.preceding_close_source ? 'KIS 일봉 기준 · 거래소 공식 종가와 ' : ''}원문의 선행 조건 확인` : '')
        + (level.source_text ? `<br>${esc(level.source_text)}` : '') + (level.volume_rule ? `<br>거래량 조건 ${esc(level.volume_rule)}` : '') + '</li>';
    }).join('');
    const quote = researchQuote(plan.observation || plan.last_observation);
    const close = researchQuote(plan.completed_close);
    return `<section class="research-plan" aria-label="수일에서 수주 투자 계획"><h4>수일~수주 투자 계획</h4>
      <p class="research-lineage">${esc(origin)} · 원등급 ${esc(thesis.rating)} · 판단 ${esc(dateTime(thesis.analysis_asof))} · 가격 기준일 ${esc(thesis.price_reference_date || '-')}</p>
      ${line(plan.observation ? '보고서 비교 시세' : '마지막 관측', quote)}${close && close !== quote ? line('직전 완료 세션', close) : ''}
      ${line('신규 편입', plan.headline)}${line('보유자 위험관리', plan.holder_summary)}
      ${line('원분석 편입 근거', fullConditions(thesis.rationale))}${line('원분석 보유 판단 근거', thesis.risk_action_reason)}
      ${line('촉매와 관찰 항목', fullConditions(thesis.catalysts, thesis.observation_conditions))}
      ${line('감축·철회', fullConditions(thesis.invalidation_conditions, thesis.invalidation_action))}
      <p>편집상 검토일 ${esc(dateTime(plan.review_by))}${plan.review_due ? ' · 검토 기한 도래' : ''}${plan.source_valid_until ? ` · 원 신호 만료 ${esc(dateTime(plan.source_valid_until))}${plan.source_expired ? ' · 만료됨' : ''}${Number.isInteger(plan.remaining_trading_days) ? ' · 남은 정규장 종가 ' + esc(plan.remaining_trading_days) + '회' : ''}` : ''}</p>
      ${rules ? `<details><summary>원분석 확인 순서·조건</summary><ol>${rules}</ol></details>` : ''}
      ${checks ? `<details><summary>가격선별 관측 대조 · ${esc(plan.compared_price_count)}건 판정</summary><ol>${checks}</ol></details>` : ''}
      ${missing ? `<details><summary>추가로 확인할 자료</summary><ul>${missing}</ul></details>` : ''}
    </section>`;
  }
  function orderCardBadges(order) {
    const badges = (Array.isArray(order?.badges) ? order.badges : []).filter((badge) => badge && typeof badge === 'object' && !Array.isArray(badge));
    if (!badges.length) return '';
    return `<div class="oc-badges" role="list" aria-label="매수 금지·주의 배지">${badges.map((badge) => `<span class="oc-badge oc-${esc(badge.severity === 'warn' ? 'warn' : 'info')}" role="listitem" data-badge="${esc(badge.code)}">${esc(badge.label_ko)}</span>`).join('')}</div>`;
  }
  const orderBlockedText = '현재 주문 없음 · 장중 조건 재확인';
  function orderCardBlock(order, blocked) {
    if (!order || typeof order !== 'object') return '';
    // The page's own gate (or the build-time gate) wins: no status, quantity or limit example.
    const gate = blocked === true || order.execution_blocked === true;
    const currency = order.currency === 'USD' ? 'USD' : 'KRW';
    const sizing = order.sizing && typeof order.sizing === 'object' ? order.sizing : {};
    const money = (value) => planMoney(value, currency);
    const checklist = (Array.isArray(order.entry_checklist) ? order.entry_checklist : []).filter((item) => item && typeof item === 'object' && !Array.isArray(item));
    const reasons = (Array.isArray(order.reasons) ? order.reasons : []).filter((reason) => typeof reason === 'string' && reason.trim());
    const metCount = checklist.filter((item) => item.met === true).length;
    const mark = (met) => met === true ? '충족' : met === false ? '미충족' : '미확인';
    const items = checklist.map((item) => `<li class="oc-check oc-${item.met === true ? 'met' : item.met === false ? 'unmet' : 'unknown'}"><strong>${esc(mark(item.met))}</strong> ${esc(item.label)}<br><small>${esc(item.evidence)}</small></li>`).join('');
    const performance = order.past_performance || {};
    const stopRaise = order.stop_raise;
    const target = order.target;
    const rows = gate ? `
      <div><dt>권장 수량</dt><dd>표시 보류<br><small>${esc(orderBlockedText)} · 최신 분석·시세·계좌가 확인되면 다시 계산됩니다</small></dd></div>` : sizing.computed ? `
      <div><dt>권장 수량</dt><dd>${esc(sizing.quantity_label)}</dd></div>
      <div><dt>진입가(범위 상단)</dt><dd>${esc(money(sizing.entry))}</dd></div>
      <div><dt>손절가</dt><dd>${esc(money(sizing.stop))}<br><small>${esc(sizing.stop_source === 'ATR' ? 'ATR 기준' : '분석 지지·무효화선')} · 거리 ${esc(fmt(sizing.stop_distance_pct))}%</small></dd></div>
      <div><dt>위험 금액</dt><dd>${esc(money(sizing.risk_amount))}<br><small>위성 자본의 ${esc(fmt(sizing.risk_pct_of_capital))}% · 1주 ${esc(money(sizing.one_share_risk))} (갭 여유 ${esc(fmt(sizing.gap_buffer_pct))}% 반영)</small></dd></div>
      <div><dt>거래대금</dt><dd>${esc(money(sizing.notional))}<br><small>제한 요인 ${esc(sizing.binding_bound || '-')}</small></dd></div>` : `
      <div><dt>권장 수량</dt><dd>${esc(sizing.quantity_label || '산출 보류')}${sizing.reason ? `<br><small>${esc(sizing.reason)}</small>` : ''}</dd></div>`;
    return `<section class="order-card" data-status="${gate ? 'BLOCKED' : esc(order.status_code || '')}" aria-label="주문 카드 · 참고용">
      <div class="oc-head"><strong>주문 카드</strong><span class="oc-status oc-status-${gate ? 'blocked' : esc(String(order.status_code || '').toLowerCase())}">${esc(gate ? orderBlockedText : (order.status || '-'))}</span></div>
      <p class="oc-today"><strong>오늘 할 일</strong> ${esc(gate ? orderBlockedText : (order.today_action || '없음'))}</p>
      <dl class="oc-grid">${rows}
        <div><dt>ATR14</dt><dd>${esc(sizing.atr_status || '미확인')}${Number.isFinite(numeric(sizing.atr14)) ? ' · ' + esc(money(sizing.atr14)) : ''}</dd></div>
        ${gate ? '' : `<div><dt>신규 매수 예산</dt><dd>${esc(sizing.budget_basis || (sizing.cash_status === '확인' ? '계좌 기준 확인' : '미확인 · 현금 한도 미적용'))}${sizing.budget_capped ? '<br><small>앞선 후보가 예산을 먼저 사용해 수량 제한</small>' : ''}</dd></div>`}
      </dl>
      ${stopRaise && !gate ? `<p class="oc-note"><strong>손절 상향 검토</strong> 기존 ${esc(money(stopRaise.existing_stop))} → 새 ${esc(money(stopRaise.proposed_stop))}</p>` : ''}
      ${target ? `<p class="oc-note"><strong>목표</strong> ${target.status === '확인' ? esc(money(target.price)) + ' · 진입 대비 ' + esc(fmt(target.upside_pct)) + '%' : '목표가 미확인'}</p>` : ''}
      <details class="oc-checklist"><summary>진입 체크리스트 ${esc(metCount)}/${esc(checklist.length)} 충족</summary>${items ? `<ul>${items}</ul>` : '<p>구조화된 진입 조건이 없습니다.</p>'}</details>
      <p class="oc-note"><strong>이 유형 신호의 과거 성적</strong> ${esc(performance.status || '검증 전')} · 표본 ${esc(performance.samples ?? 0)}/${esc(performance.min_samples ?? '-')}</p>
      ${reasons.length ? `<p class="oc-note">${esc(fullConditions(reasons))}</p>` : ''}
      <p class="oc-disclaimer">참고용 정보이며 주문 승인이나 주문 가능 상태가 아닙니다.</p>
    </section>`;
  }
  const orderUnavailableLabels = {
    RECENT_STOP_OUT_24H: '최근 손절 이력 미확인',
    EARNINGS_DATE: '실적 발표일 미확인',
    MARKET_REGIME: '시장 레짐 미확인',
    ATR14: 'ATR14 미확인',
    TRACK_RECORD: '이 유형 신호의 과거 성적 검증 전',
  };
  function orderCardSummary(summary, blocked) {
    if (!summary || typeof summary !== 'object') return '';
    const status = String(summary.settings_status || '');
    const notes = (Array.isArray(summary.notes) ? summary.notes : []).filter((note) => typeof note === 'string' && note.trim());
    const noteList = notes.length ? `<ul class="oc-summary-notes">${notes.map((note) => `<li>${esc(note)}</li>`).join('')}</ul>` : '';
    if (status === '카드 계산 실패') {
      return `<section class="oc-summary oc-summary-alert" role="status" aria-label="주문 카드 요약"><strong>카드 계산 실패</strong> · 이번 빌드에서는 주문 카드를 표시하지 않습니다. 전략 정보는 그대로 확인할 수 있습니다.${noteList}</section>`;
    }
    if (status === '설정 미확인') {
      return `<section class="oc-summary oc-summary-alert" role="status" aria-label="주문 카드 요약"><strong>설정 미확인</strong> · 주문 카드 설정을 확인할 수 없어 수량을 계산하지 않았습니다. 기본값을 추정하지 않습니다.${noteList}</section>`;
    }
    const count = (value) => Number.isFinite(numeric(value)) ? Number(value) : 0;
    const gateBlocked = blocked === true || Boolean(summary.execution_gate && summary.execution_gate.blocked === true);
    const unavailable = (Array.isArray(summary.unavailable_checks) ? summary.unavailable_checks : []).filter((code) => typeof code === 'string');
    const unavailableList = unavailable.length ? `<p><strong>확인하지 못한 항목</strong></p><ul class="oc-summary-unavailable">${unavailable.map((code) => `<li>${esc(orderUnavailableLabels[code] || code)}</li>`).join('')}</ul>` : '';
    const budget = Number.isFinite(numeric(summary.budget_krw))
      ? `신규 매수 예산 ${esc(planMoney(summary.budget_krw, 'KRW'))} · 주문 가능 후보 배분 ${esc(planMoney(summary.budget_allocated_krw || 0, 'KRW'))} · 잔여 ${esc(planMoney(summary.budget_remaining_krw || 0, 'KRW'))}`
      : '신규 매수 예산 미확인 · 현금 한도 미적용';
    const fx = summary.fx_status && summary.fx_status !== '확인' ? ` · ${esc(summary.fx_status)}` : '';
    if (gateBlocked) {
      return `<section class="oc-summary oc-summary-alert" role="status" aria-label="주문 카드 요약"><p><strong>${esc(orderBlockedText)}</strong> 후보 판정과 수량·예산 표시를 보류합니다. 최신 분석·시세·계좌가 확인되면 다시 계산됩니다.</p>${unavailableList}<p class="oc-disclaimer">주문 승인이 아니며 주문 가능 상태가 아닙니다.</p></section>`;
    }
    return `<section class="oc-summary" role="status" aria-label="주문 카드 요약"><p><strong>주문 카드 요약 · 참고용</strong> 주문 가능 후보 ${esc(count(summary.ready_count))} · 매수 보류 권고 ${esc(count(summary.held_back_count))} · 권장 제외 ${esc(count(summary.excluded_count))} · 대기 ${esc(count(summary.wait_count))}</p><p>${budget}${fx}</p>${unavailableList}${noteList}</section>`;
  }
  function card(row, market, topTickers, marketId) {
    const strategy = workStrategy(market, row.ticker);
    const hasWork = Object.keys(strategy).length > 0;
    const hasThesis = hasWork || Boolean(row.thesis);
    const thesis = strategy.thesis || row.thesis || {};
    const workExecution = strategy.execution || {};
    const readiness = liveReadiness(row, market, strategy);
    const action = row.portfolio_action || {};
    const role = normalizeRole(row.universe_role || row.portfolio_role, row.is_held === true);
    const baseConclusion = valueText(row.strategy_ko) || (action.action_now ? actionLabel(action.action_now) : '');
    const direction = analysisDirection(row, strategy);
    const hasDatedPlan = (row.research_plan || {}).status === 'DATED_PLAN';
    const orderCard = row.order_card && typeof row.order_card === 'object' ? row.order_card : null;
    const sizingBlocked = planBlocked(market) || readinessSeverity(readiness.code) >= readinessSeverity('RECHECK');
    const executionAction = sizingBlocked ? '현재 주문 없음 · 장중 조건 재확인' : currentExecutionAction(row, action);
    const guidance = accountGuidance(row, action);
    const workEntryConditions = fullConditions(thesis.entry_conditions);
    const riskDirected = ['SELL', 'REDUCE', 'AVOID'].includes(row.strategy_code);
    const baseEntryConditions = fullConditions(row.execution_condition_ko, riskDirected ? null : action.trigger_conditions);
    const entryCondition = (hasThesis ? workEntryConditions : baseEntryConditions) || '조건 정보 없음';
    const triggeredAction = sizingBlocked ? '최신 시세·계좌 확인 후 재산정' : strategyActivationAction(thesis, workExecution, action, hasThesis);
    const workInvalidation = fullConditions(thesis.invalidation_conditions);
    const baseInvalidation = fullConditions(row.risk_condition_ko, action.invalidation_condition, action.risk_condition);
    const invalidation = fullConditions(row.risk_condition_ko, hasThesis ? workInvalidation : baseInvalidation) || '무효화 조건 정보 없음';
    const baseRiskAction = combineDistinct(
      action.risk_action ? actionLabel(action.risk_action) : '',
      humanPlan(action.risk_action_level),
      humanPlan(action.profit_taking_plan),
    );
    const workRiskAction = humanPlan(thesis.invalidation_action || workExecution.risk_action);
    const riskAction = (hasThesis ? workRiskAction : baseRiskAction) || '무효화 시 행동 정보 없음';
    const confidence = hasThesis ? thesis.confidence : action.confidence;
    const confidenceText = Number.isFinite(numeric(confidence)) && Number(confidence) >= 0 && Number(confidence) <= 1 ? percent(confidence) : valueText(confidence);
    const displayName = companyName(row, strategy);
    const tickerIdentity = tickerKeys(row.ticker)[0];
    const fullWorkEntry = fullConditions(thesis.entry_conditions);
    const fullWorkInvalidation = fullConditions(thesis.invalidation_conditions);
    const fullBaseEntry = fullConditions(row.execution_condition_ko, riskDirected ? null : action.trigger_conditions);
    const fullBaseInvalidation = fullConditions(row.risk_condition_ko, action.invalidation_condition, action.risk_condition);
    const original = row.thesis || {};
    const axisLabels = {HOLD: '보유', WAIT: '관찰', NONE: '없음', BULLISH: '긍정', BEARISH: '부정', NEUTRAL: '중립', STARTER: '신규 분할 진입', ADD: '추가매수'};
    const axes = original.rating ? `<p class="readiness-note analysis-axes">원등급 ${esc(axisLabels[original.rating] || actionLabel(original.rating))} · 방향 관점 ${esc(axisLabels[original.portfolio_stance] || original.portfolio_stance || '-')} · 분석 당시 진입 ${esc(axisLabels[original.entry_action] || original.entry_action || '-')} · 조건부 계획 ${esc(axisLabels[original.conditional_entry_action] || original.conditional_entry_action || '-')} · 보유 위험 계획 ${esc(actionLabel(original.risk_action || 'NONE'))}<br>판단 기준 ${esc(original.decision_asof || '-')} · 일봉 가격 기준 ${esc(original.price_reference_date || '-')} · 조건부 계획 만료 ${esc(dateTime(original.conditional_entry_valid_until))}</p>` : '';
    const sourceCoverage = original.source_coverage || {};
    const sourceLabels = {get_disclosures: '공시', get_macro_indicators: '거시 지표', get_social_sentiment: '감성'};
    const coverageLabels = {OBSERVED: '수집 관측', UNAVAILABLE: '수집 불가', NOT_COLLECTED: '미수집', VERIFIED_ZERO: '조회 구간 0건 확인', UNMAPPED_INSTRUMENT: '종목 매핑·적용 대상 미확인', PARTIAL_WINDOW: '조회 기간 일부만 확인'};
    const sources = Object.entries(sourceCoverage).map(([key, value]) => `${sourceLabels[key] || key}: ${coverageLabels[value.status] || value.status}${value.missing_configuration ? ' (구성 누락)' : ''}${value.source_type === 'NEWS_DERIVED' ? ' (뉴스 기반 대체 자료)' : ''}`).join(' · ');
    const supportingDetail = `<details><summary>${hasWork ? '기본 분석·전체 조건 보기' : '전체 조건 보기'}</summary>
      ${hasWork ? `<p><strong>기본 분석 결론</strong><br>${esc(baseConclusion || '정보 없음')}</p>` : ''}
      ${fullWorkEntry ? `<p><strong>${hasWork ? 'Work' : '원분석'} 전체 진입·축소 조건</strong><br>${esc(fullWorkEntry)}</p>` : ''}
      ${fullConditions(original.observation_conditions) ? `<p><strong>원분석 관찰 목록 · 진입 신호와 구별</strong><br>${esc(fullConditions(original.observation_conditions))}</p>` : ''}
      ${fullWorkInvalidation ? `<p><strong>${hasWork ? 'Work' : '원분석'} 전체 무효화 조건</strong><br>${esc(fullWorkInvalidation)}</p>` : ''}
      ${fullBaseEntry ? `<p><strong>기본 분석 전체 조건</strong><br>${esc(fullBaseEntry)}</p>` : ''}
      ${fullBaseInvalidation ? `<p><strong>기본 분석 전체 무효화 조건</strong><br>${esc(fullBaseInvalidation)}</p>` : ''}
      ${action.rationale ? `<p><strong>기본 분석 근거</strong><br>${esc(valueText(action.rationale))}</p>` : ''}
    </details>`;
    return `<article class="action-card" id="strategy-${esc(marketId)}-${esc(encodeURIComponent(tickerIdentity))}" tabindex="-1" data-ticker="${esc(tickerIdentity)}" data-name="${esc(displayName)}" data-direction="${esc(direction.kind)}" data-search="${esc(`${displayName} ${row.ticker || ''} ${row.sector || ''}`.toLocaleLowerCase())}" data-change="${numeric(row.price_change_pct)}" data-readiness="${esc(readiness.code)}" data-group="${esc(role)}" data-top="${topTickers.has(tickerIdentity) ? 'true' : 'false'}">
      <button type="button" class="back-to-overview">↑ 전략 요약표로</button>
      <div class="card-title"><div><strong>${esc(displayName)} <span class="role-badge">${esc(roleLabel(role))}</span></strong><span class="ticker-code">${esc(row.ticker || '-')}</span></div><span class="row-mode mode-${esc(readiness.code.toLowerCase())}">${esc(readiness.label)}</span></div>
      ${row.candidate_research_omitted === true ? '<p class="readiness-note">원분석 누락 · 매수 후보 제외</p>' : ''}
      ${orderCardBadges(orderCard)}
      <div class="price-line"><strong>${fmt(row.last_price)}</strong><span>${hasDatedPlan ? '주문 상태의 입력 시세' : '입력 시세'} ${esc(dateTime(row.market_data_asof))}${sizingBlocked ? ' · 분석 참고' : ''}</span></div>
      <div class="private-action" data-direction="${esc(direction.kind)}"><strong>분석 시점 전략 방향</strong><span class="strategy-direction">${esc(direction.text)}</span></div>
      ${researchDetails(row.research_plan)}
      ${axes}
      <div class="execution-status"><div><strong>현재 실행 상태·행동</strong><span class="row-mode mode-${esc(readiness.code.toLowerCase())}">${esc(readiness.label)}</span></div><span class="execution-action">${esc(executionAction)}</span><p class="readiness-note">${esc(readiness.note)}</p></div>
      ${guidance ? `<div class="account-guidance"><strong>계좌 운용 참고 · 현재 매도 지시와 별개</strong><p>${esc(guidance)}</p></div>` : ''}
      ${orderCardBlock(orderCard, sizingBlocked)}
      ${signalStrip(row, confidence)}
      ${hasDatedPlan ? '' : `<div class="condition-grid">
        <div class="condition-block"><strong>전략 발동 조건</strong><p>${esc(entryCondition)}</p></div>
        <div class="condition-block"><strong>발동 조건 충족 시 행동</strong><p>${esc(triggeredAction)}</p></div>
        <div class="condition-block risk"><strong>위험 대응·무효화 조건</strong><p>${esc(invalidation)}</p></div>
        <div class="condition-block risk"><strong>위험 대응 조건 충족 시 행동</strong><p>${esc(riskAction)}</p></div>
      </div>`}
      <dl>
        <div><dt>VWAP</dt><dd>${esc(row.vwap_position_ko || '-')}</dd></div>
        <div><dt>상대 거래량</dt><dd>${fmt(row.relative_volume)}배</dd></div>
        <div><dt>분석 신뢰도</dt><dd>${esc(confidenceText || '-')}</dd></div>
      </dl>
      ${evidenceList(thesis, strategy)}
      ${(hasThesis ? thesis.rationale : action.rationale) ? `<p class="card-rationale"><strong>종합 판단 근거</strong><br>${esc(valueText(hasThesis ? thesis.rationale : action.rationale))}</p>` : ''}
      ${supportingDetail}
      <details><summary>금액·비중·출처 세부 보기</summary><dl>
        <div><dt>근거 수집 상태</dt><dd>${esc(sources || '미확인')}</dd></div>
        <div><dt>시세 공급자 제한</dt><dd>${esc(valueText((row.quality || {}).provider_limitations) || '제공 정보 없음')}</dd></div>
        ${sizingBlocked ? '' : `<div><dt>현재 증감</dt><dd>${esc(won(action.delta_krw_now))}</dd></div>
        <div><dt>조건부 증감</dt><dd>${esc(won(action.delta_krw_if_triggered))}</dd></div>
        <div><dt>목표 비중</dt><dd>${esc(percent(action.target_weight_now ?? action.target_weight_if_triggered))}</dd></div>`}
        <div><dt>이익 실현 계획</dt><dd>${esc(humanPlan(action.profit_taking_plan) || '-')}</dd></div>
      </dl><div class="source-chips">${sourceChips(strategy.source_contributions)}</div></details>
    </article>`;
  }
  function workTopAction(item) {
    if (typeof item === 'string') return `<div class="work-action"><strong>${esc(internalCode(item) ? actionLabel(item) : item)}</strong></div>`;
    const title = combineDistinct(item.ticker, item.display_name, item.title) || '핵심 액션';
    const detail = combineDistinct(
      item.action ? actionLabel(item.action) : '',
      item.action_now ? actionLabel(item.action_now) : '',
      item.action_if_triggered ? actionLabel(item.action_if_triggered) : '',
      item.summary,
      item.rationale,
      item.condition,
    );
    return `<div class="work-action"><strong>${esc(title)}</strong>${detail ? `<span>${esc(detail)}</span>` : ''}</div>`;
  }
  function marketOverview(rows, item) {
    const buckets = {BUY: 0, HOLD: 0, REDUCE: 0, SELL: 0, AVOID: 0, RESEARCH: 0};
    rows.forEach((row) => {
      const strategy = workStrategy(item, row.ticker);
      const kind = analysisDirection(row, strategy).kind.toUpperCase();
      buckets[Object.hasOwn(buckets, kind) ? kind : 'RESEARCH'] += 1;
    });
    const labels = {BUY: '매수·추가 검토', HOLD: '보유·관찰', REDUCE: '축소 검토', SELL: '매도·청산', AVOID: '신규 매수 보류', RESEARCH: '추가 조사'};
    return `<div class="overview-help"><span>분석 방향을 누르면 해당 종목만 표시합니다.</span><button type="button" class="clear-direction" data-direction-target="all">전체 방향</button></div><div class="market-overview" role="group" aria-label="전략 방향 필터">${Object.entries(buckets).map(([key, count]) => `<button type="button" class="overview-stat" data-direction="${key.toLowerCase()}" data-direction-target="${key.toLowerCase()}" aria-pressed="false" aria-label="${labels[key]} ${count}종목 보기"><strong>${count}</strong><span>${labels[key]}</span></button>`).join('')}</div>`;
  }
  function attemptStatus(item) {
    const attempt = item.latest_attempt || {};
    const labels = {SUCCESS: '완료', FAILED: '실패', FAILURE: '실패', INTERRUPTED: '연결 중단·심박 만료', RUNNING: '진행 중', PARTIAL_FAILURE: '일부 실패', UNVERIFIED: '확인 필요'};
    const complete = item.latest_completed_analysis || {};
    const status = String(attempt.status || 'UNVERIFIED').toUpperCase();
    return `<p class="analysis-attempt ${analysisVerified(item) ? 'readiness-note' : 'expiry-warning'}">최근 전체 분석 시도(사이트 생성 시점) · ${esc(labels[status] || '확인 필요')} · 시작 ${esc(dateTime(attempt.started_at))}<br>페이지가 참조하는 전체 분석 · ${esc(complete.run_id || '미확인')} · 완료 ${esc(dateTime(complete.finished_at))}</p>`;
  }
  function evidenceAudit(sourceSummary) {
    const receipt = ((sourceSummary || {}).external_evidence_receipt || {});
    const sources = receipt.sources || {};
    const rows = ['youtube', 'prism'].map((source) => {
      const payload = sources[source] || {};
      const coverage = payload.coverage || {};
      const transmitted = Number(coverage.transmitted_events ?? (payload.event_keys || []).length ?? 0);
      const windowEvents = Number(coverage.window_events ?? transmitted);
      const omitted = Number(coverage.omitted_events ?? Math.max(0, windowEvents - transmitted));
      const health = String(payload.source_health || 'MISSING').toUpperCase();
      return `<p><strong>${source === 'youtube' ? 'YouTube' : 'PRISM'} · ${esc(health)}</strong><span>전달 ${transmitted} / 검토창 ${windowEvents} · 미전달 ${omitted}</span></p>`;
    }).join('');
    if (!rows || !receipt.schema) return '';
    return `<details class="evidence-audit"><summary>외부 근거 포함·누락 영수증</summary><div class="report-audit-grid">${rows}</div><p class="readiness-note">관련 근거는 순위·신뢰도·위험 한도 안의 비중·조사 우선순위에 반영하되 주문 실행 gate는 우회하지 않습니다.</p></details>`;
  }
  function modelAudit(receipt) {
    if (!receipt || !receipt.schema) return '';
    const analysis = receipt.market_analysis || {};
    const work = receipt.work_synthesis || {};
    const observed = Object.keys(analysis.observed_models || {});
    const analysisModels = observed.length ? observed.join(', ') : Object.values(analysis.requested_models || {}).filter(Boolean).join(', ');
    const analysisStatus = analysis.verification_status === 'RUNTIME_USAGE_OBSERVED' ? '실행 사용량 관측' : '설정만 확인';
    const workStatus = work.verification_status === 'RUNTIME_VERIFIED' ? '런타임 검증' : '설정만 확인 · Chat/Pro 모드 미증명';
    return `<details class="model-audit"><summary>모델 실행 영수증</summary><div class="report-audit-grid">
      <p><strong>종목 분석 · ${esc(analysisStatus)}</strong><span>${esc(analysisModels || '-')} · 호출 ${Number(analysis.observed_calls || 0)}</span></p>
      <p><strong>Work 종합 · ${esc(workStatus)}</strong><span>${esc(work.requested_model || '-')} · reasoning ${esc(work.requested_reasoning_effort || '-')}</span></p>
    </div></details>`;
  }
  function integratedReport(item, field = 'integrated_report') {
    const report = item[field] || {};
    const isReference = field === 'reference_report';
    const analysisOnly = report.analysis_only === true;
    const structured = report.structured_report || {};
    if (!report.report_markdown && !Object.keys(structured).length) return '';
    const title = structured.title || `${item.market || ''} ChatGPT Work 통합 전략`;
    const summary = valueText(structured.summary);
    const topActions = Array.isArray(structured.top_actions) ? structured.top_actions : [];
    const contributions = sourceChips(structured.source_summary);
    return `<section class="integrated-report${isReference ? ' reference-report' : ''}">
      <p class="eyebrow">${isReference ? 'CHATGPT WORK · 분석 시점 참고 전략' : 'CHATGPT WORK · 통합 전략'}</p>
      <h3>${esc(title)}</h3>
      ${isReference ? '<p class="expiry-warning">이 Work 내용은 과거 분석 시점의 참고 보고서입니다. 현재 카드의 방향·순위·분류에는 적용하지 않습니다.</p>' : ''}
      ${isReference ? '' : '<p class="expiry-warning report-snapshot-warning" hidden>장중 적용 보류 중입니다. 이 보고서의 가격·수량은 분석 시점 참고값입니다.</p>'}
      ${analysisOnly ? '<p class="readiness-note">Work 종합 전략 전문과 투자 논지·순위·출처를 유지했습니다. 핵심 액션은 분석 시점 참고이며, 카드의 실행 행동과 준비 상태는 현재 장중 갱신 분석을 사용합니다.</p>' : ''}
      <div class="source-meta"><span>입력 시세 기준 ${esc(dateTime(structured.as_of))}</span><span>Work 게시 ${esc(dateTime(report.published_at || structured.generated_at))}</span></div>
      ${summary ? `<p class="summary">${esc(summary)}</p>` : ''}
      ${analysisOnly && topActions.length ? '<p class="readiness-note"><strong>분석 시점 핵심 액션 참고:</strong> 현재 주문 가능 여부가 아니라 Work 분석 당시 제안입니다.</p>' : ''}
      ${topActions.length ? `<div class="work-top-actions">${topActions.slice(0, 3).map(workTopAction).join('')}</div>` : ''}
      ${topActions.length > 3 ? `<details><summary>통합 핵심 액션 전체 보기</summary><div class="work-top-actions">${topActions.map(workTopAction).join('')}</div></details>` : ''}
      ${contributions ? `<details><summary>자료·출처 상세</summary><div class="source-chips">${contributions}</div></details>` : ''}
      ${evidenceAudit(structured.source_summary)}
      ${modelAudit(structured.model_receipt)}
      ${structured.next_checkpoint ? `<p class="readiness-note"><strong>다음 확인:</strong> ${esc(valueText(structured.next_checkpoint))}</p>` : ''}
      ${report.report_markdown ? `<details><summary>통합 리포트 전체 보기</summary><pre class="markdown-report" data-report-markdown>${esc(report.report_markdown)}</pre></details>` : ''}
    </section>`;
  }
  function marketHealth(item, rows) {
    const sourceHealth = String((item || {}).source_health || 'MISSING').toUpperCase();
    const sourceStatus = String(((item || {}).source || {}).status || (item || {}).manifest_status || '').toLowerCase();
    const coverage = (item || {}).universe_coverage || (item || {}).coverage || {};
    if (!rows.length) return {className: 'missing', label: '전략 행 없음', empty: '현재 확인 가능한 전략 행이 없습니다. 분석 커버리지가 복구된 뒤 다시 확인하세요.'};
    if (sourceHealth === 'MISSING' || sourceHealth === 'FAILED' || ['failed', 'error'].includes(sourceStatus)) {
      return {className: 'missing', label: '원천 분석 사용 불가', empty: '원천 분석을 사용할 수 없어 현재 전략을 실행 판단에 쓰지 마세요.'};
    }
    if (coverage.status !== 'COMPLETE' || coverage.complete !== true) {
      return {className: 'missing', label: '커버리지 불완전', empty: '필수 종목 분석이 불완전합니다. 누락 분석이 복구될 때까지 기다리세요.'};
    }
    if (planBlocked(item)) {
      return {className: 'degraded', label: '장중 적용 보류', empty: ''};
    }
    if (immediateContractComplete(item)) return {className: 'ok', label: '실행 데이터 확인됨', empty: ''};
    return {className: 'degraded', label: '전략 제공 · 주문 전 확인', empty: ''};
  }
const groups = ['TOP', 'HOLDING', 'WATCHLIST', 'NEW_CANDIDATE', 'ALL'];
  const directions = ['all', 'buy', 'hold', 'reduce', 'sell', 'avoid', 'research'];
  const directionLabels = {all: '전체 방향', buy: '매수·추가 검토', hold: '보유·관찰', reduce: '축소 검토', sell: '매도·청산', avoid: '신규 매수 보류', research: '추가 조사'};
  const sorts = ['priority', 'name', 'change'];
  let selectedMarket = requestedMarket;
  let currentPayload;
  let loading = false;
  const refreshButton = document.getElementById('strategy-refresh');
  const views = Object.fromEntries(['kr', 'us'].map((market) => [market, {
    group: market === requestedMarket && groups.includes(query.get('group')) ? query.get('group') : 'ALL',
    direction: market === requestedMarket && directions.includes(query.get('direction')) ? query.get('direction') : 'all',
    search: market === requestedMarket ? (query.get('q') || '').slice(0, 100) : '',
    sort: market === requestedMarket && sorts.includes(query.get('sort')) ? query.get('sort') : 'priority',
  }]));
  function syncUrl() {
    const url = new URL(location.href);
    const view = views[selectedMarket];
    url.searchParams.set('market', selectedMarket);
    for (const [key, value, fallback] of [['group', view.group, 'ALL'], ['direction', view.direction, 'all'], ['q', view.search, ''], ['sort', view.sort, 'priority']]) {
      if (value === fallback) url.searchParams.delete(key); else url.searchParams.set(key, value);
    }
    history.replaceState(null, '', url);
  }
  function tradePlans(item, ticker) {
    const keys = tickerKeys(ticker);
    const plans = ((item.trade_plan || {}).rows || []);
    if (!Array.isArray(plans)) return [];
    return plans.filter((plan) => plan && typeof plan === 'object' && tickerKeys(plan.ticker).some((key) => keys.includes(key)));
  }
  function planMoney(value, currency) {
    if (!Number.isFinite(numeric(value))) return '미확정';
    const number = Number(value).toLocaleString('ko-KR', {minimumFractionDigits: currency === 'USD' ? 2 : 0, maximumFractionDigits: currency === 'USD' ? 2 : 0});
    return currency === 'USD' ? '$' + number : number + '원';
  }
  function planPhase(plan) {
    if (plan.phase === 'OBSERVE') return '현재 주문 없음';
    return (plan.phase === 'CONDITIONAL' ? '조건 충족 시 ' : '검토 ') + (plan.action_label || actionLabel(plan.action) || '계획');
  }
  function planParts(plans, renderPart) {
    return plans.map((plan) => '<div class="plan-part"><span class="plan-phase">' + esc(planPhase(plan)) + '</span>' + renderPart(plan) + '</div>').join('');
  }
  function planPrice(plan) {
    if (plan.price_kind === 'NONE') return '해당 없음';
    const low = numeric(plan.price_low), high = numeric(plan.price_high);
    if (!Number.isFinite(low) || !Number.isFinite(high) || low <= 0 || high < low) return '범위 미확정';
    const band = planMoney(low, plan.currency) + (low === high ? '' : ' ~ ' + planMoney(high, plan.currency));
    const comparator = {'>=': ' 이상', '>': ' 초과', '<=': ' 이하', '<': ' 미만'}[plan.price_comparator] || '';
    return band + (plan.price_kind === 'TRIGGER' ? comparator : '');
  }
  function planOverview(plan) {
    if (!plan || !Array.isArray(plan.rows)) return '';
    const counts = plan.summary || {}, cash = plan.capital_context || {};
    const labels = {NO_TRADE_INTENT:'관망·추가 매매 없음', ZERO_ALLOCATION:'배정 없음', CASH_BUFFER_SHORTFALL:'현금 보유 기준 부족', NO_BUYING_POWER:'주문가능금액 없음', NO_SELLABLE_WHOLE_SHARE:'매도가능 정수 수량 없음', ALLOCATION_BELOW_ONE_SHARE:'목표 수량 1주 미만', REMAINING_CASH_BELOW_ONE_SHARE:'잔여 예산 1주 미만'};
    const reasons = Object.entries(counts.zero_reason_counts || {}).map(([key, count]) => (labels[key] || key) + ' ' + count + '종목').join(' · ');
    return '<div class="plan-overview"><p>수량 산정 ' + esc(counts.sized_count ?? 0) + '종목 · 0주 ' + esc(counts.zero_count ?? 0) + '종목 · 산출 보류 ' + esc(counts.unsized_count ?? 0) + '종목</p>'
      + (reasons ? '<p>' + esc(reasons) + '</p>' : '')
      + ('new_buy_budget_krw' in cash ? '<p>신규 매수 예산 ' + esc(planMoney(cash.new_buy_budget_krw, 'KRW')) + ' · 최소 보유 현금 ' + esc(planMoney(cash.min_cash_buffer_krw, 'KRW')) + ' · 주문가능금액 ' + esc(planMoney(cash.buying_power_krw, 'KRW')) + '</p>' : '')
      + ('available_cash_krw' in cash ? '<p>가용 현금 ' + esc(planMoney(cash.available_cash_krw, 'KRW')) + ' · 최소 현금 기준까지 부족 ' + esc(planMoney(cash.cash_buffer_shortfall_krw, 'KRW')) + '</p>' : '')
      + (plan.capital_policy ? '<p>균형 전략 · 현금 기준 순자산의 ' + esc(fmt(plan.capital_policy.cash_reserve_nav_ratio * 100)) + '% (최소 ' + esc(planMoney(plan.capital_policy.cash_reserve_floor_krw, 'KRW')) + ') · 순자산 ' + esc(planMoney(cash.account_value_krw, 'KRW')) + ' · 원분석 현금 기준 ' + esc(planMoney(cash.previous_cash_buffer_krw, 'KRW')) + '</p><p>위험 축소는 목표 감축량을 정수 단위로 올림합니다. 익절·자금 이동은 가까운 정수와 핵심 보유 기준을 적용합니다. 조건 확인 후 매도하고, 체결·정산 확인 후 매수 예산을 다시 계산합니다.</p><p>정책 적용 ' + esc(dateTime(plan.capital_policy.effective_at)) + ' · 자료 기준 계좌와 별도 · <a href="https://github.com/nornen0202/TradingAgents/blob/main/Docs/balanced_capital_policy_ko.md">현금·수량 검증 근거</a></p>' : '')
      + (plan.market === 'US' ? '<p>수량 환산 기준 USD/KRW ' + (Number.isFinite(numeric(plan.fx_krw_per_usd)) ? esc(fmt(plan.fx_krw_per_usd)) + ' · ' + esc(dateTime(plan.fx_asof)) : '확인 필요') + ' · 실제 환전 체결 호가와 구별</p>' : '') + '</div>';
  }
  function fsToken(value) { return String(value ?? '').toLowerCase().replace(/[^a-z0-9_-]/g, ''); }
  function firstScreenBlock(screen) {
    if (!screen || typeof screen !== 'object') return '';
    const cells = (Array.isArray(screen.cells) ? screen.cells : []).filter((cell) => cell && typeof cell === 'object');
    const notes = (Array.isArray(screen.notes_ko) ? screen.notes_ko : []).filter((note) => typeof note === 'string');
    const title = screen.title_ko || '이번 주 할 일';
    const settings = screen.settings_status && screen.settings_status !== '확인' ? `<p class="fs-note">${esc(screen.settings_status)} · 해당 칸은 수치를 표시하지 않습니다.</p>` : '';
    return `<section class="first-screen" aria-label="${esc(title)}"><h3>${esc(title)}</h3>
      <p class="fs-note">${esc(screen.disclaimer_ko || '참고용 정보이며 주문 승인이나 주문 가능 상태가 아닙니다.')}</p>${settings}
      <div class="fs-grid">${cells.map((cell) => {
        const details = (Array.isArray(cell.details_ko) ? cell.details_ko : []).filter((line) => typeof line === 'string');
        return `<article class="fs-cell fs-${esc(fsToken(cell.status))}"><h4>${esc(cell.title_ko || '-')}</h4>
          <p><strong class="fs-status">${esc(cell.status_ko || '미확인')}</strong></p><p>${esc(cell.summary_ko || '미확인')}</p>
          ${details.length ? `<ul>${details.map((line) => `<li>${esc(line)}</li>`).join('')}</ul>` : ''}</article>`;
      }).join('')}</div>${notes.map((note) => `<p class="fs-note">${esc(note)}</p>`).join('')}</section>`;
  }
  function journalPct(value) {
    const number = numeric(value);
    return Number.isFinite(number) ? (number * 100).toFixed(2) + '%' : '미확인';
  }
  function tradeJournalBlock(journal) {
    if (!journal || typeof journal !== 'object') return '';
    const returns = journal.returns && typeof journal.returns === 'object' ? journal.returns : {};
    const rows = (Array.isArray(returns.rows) ? returns.rows : []).filter((row) => row && typeof row === 'object');
    const lines = (Array.isArray(journal.journal) ? journal.journal : []).filter((line) => line && typeof line === 'object');
    const followedText = returns.followed_status === '확인' ? '' : esc(returns.followed_reason_ko || '산출 불가');
    const returnRows = rows.slice(-10).reverse().map((row) => `<tr><td>${esc(row.date)}</td><td>${esc(journalPct(row.actual_return))}</td><td>${row.followed_return == null ? '산출 불가' : esc(journalPct(row.followed_return))}</td><td>${esc(journalPct(row.benchmark_return))}</td><td>${esc(journalPct(row.gap_discretion))}</td><td>${esc(journalPct(row.gap_report))}</td></tr>`).join('');
    const returnTable = rows.length ? `<div class="tj-scroll" role="region" aria-label="세 수익률 비교 · 스크롤하여 전체 보기" tabindex="0"><table><thead><tr><th scope="col">날짜</th><th scope="col">① 실제 계좌</th><th scope="col">② 보고서 그대로</th><th scope="col">③ 지수 보유${returns.benchmark ? ' (' + esc(returns.benchmark) + ')' : ''}</th><th scope="col">①−② 내 재량</th><th scope="col">②−③ 보고서</th></tr></thead><tbody>${returnRows}</tbody></table></div><p class="fs-note">누적 수익률 · ${esc(returns.basis_ko || '미확인')}</p>${followedText ? `<p class="fs-note">② 산출 불가: ${followedText}</p>` : ''}` : `<p>${esc(returns.reason_ko || '수익률 시계열 미확인')}</p>`;
    const flag = (state) => state && typeof state === 'object' ? esc(state.text_ko || '미확인') : '미확인';
    const journalRows = lines.slice(-30).reverse().map((line) => {
      const report = line.report && typeof line.report === 'object' ? line.report : {};
      const adherence = line.adherence && typeof line.adherence === 'object' ? line.adherence : {};
      const price = (value) => Number.isFinite(numeric(value)) ? esc(fmt(value)) : '미확인';
      return `<tr><td>${esc(line.date)}</td><td>${esc(line.display_name || line.ticker)} (${esc(line.ticker)})</td><td>${esc(line.side === 'BUY' ? '매수' : line.side === 'SELL' ? '매도' : '미확인')}</td><td>${esc(report.action_ko || '미확인')} · ${esc(line.match_ko || '미확인')}<br><small>손절 ${price(report.stop_price)} · 목표 ${price(report.target_price)}</small></td><td>${flag(adherence.stop)}<br>${flag(adherence.profit_taking)}</td><td>${esc(line.rationale_ko || '미확인')}</td></tr>`;
    }).join('');
    const summary = journal.summary && typeof journal.summary === 'object' ? journal.summary : {};
    const journalTable = lines.length ? `<div class="tj-scroll" role="region" aria-label="매매 일지 · 스크롤하여 전체 보기" tabindex="0"><table><thead><tr><th scope="col">날짜</th><th scope="col">종목</th><th scope="col">구분</th><th scope="col">그날 보고서</th><th scope="col">계획 이행</th><th scope="col">보고서 근거</th></tr></thead><tbody>${journalRows}</tbody></table></div><p class="fs-note">체결 ${esc(summary.fill_count ?? 0)}건 · 손절 미준수 가능 ${esc(summary.stop_not_honoured ?? 0)}건 · 조기 익절 가능 ${esc(summary.early_profit_taking ?? 0)}건</p>` : `<p>${esc(journal.fills_reason_ko || (journal.fills_status === '체결 없음' ? '기간 내 체결 없음' : '체결 기록 미확인'))}</p>`;
    return `<section class="trade-journal" aria-label="${esc(journal.title_ko || '매매 일지와 세 수익률')}"><h3>${esc(journal.title_ko || '매매 일지와 세 수익률')}</h3>
      <p class="fs-note">${esc(journal.disclaimer_ko || '참고용 기록이며 주문 승인이나 주문 가능 상태가 아닙니다.')}</p>${returnTable}${journalTable}</section>`;
  }
  function fundedRebalance(item) {
    const plan = item.funded_rebalance;
    if (!plan || planBlocked(item)) return '';
    let body = '<p>' + esc(plan.reason || '동일 실행의 계좌와 가격을 확인합니다.') + '</p>';
    if (plan.cash_ledger) {
      const c = plan.cash_ledger;
      body += '<p class="readiness-note"><strong>현재 주문과 별도인 교체 검토안 · 매수 논지 재심사 필요</strong></p>'
        + '<p>기존 현금 ' + esc(planMoney(c.initial_cash_krw, 'KRW')) + ' → 매도·비용·세금 충당 후 ' + esc(planMoney(c.after_sales_cash_krw, 'KRW'))
        + ' → 매수 후 ' + esc(planMoney(c.after_buys_cash_krw, 'KRW')) + '</p>'
        + '<p>최소 현금 ' + esc(planMoney(c.reserve_krw, 'KRW')) + ' · 기준 초과 여유 ' + esc(planMoney(c.reserve_surplus_krw, 'KRW'))
        + ' · 총 ' + esc(c.order_count) + '건 · 회전율 ' + esc(fmt(c.turnover_ratio * 100)) + '%</p>'
        + '<p>매도 수수료·거래세 ' + esc(planMoney(c.sell_fees_and_levy_krw, 'KRW')) + ' · 양도세 충당금 ' + esc(planMoney(c.capital_tax_reserve_krw, 'KRW'))
        + ' · 매수 비용·체결 여유 포함 ' + esc(planMoney(c.buy_total_krw, 'KRW')) + ' · 환전 비용 0원(같은 통화 재사용)</p>'
        + (plan.market === 'US' ? '<p>양도세 충당금은 매도액 22%를 남기는 보수적 상한이며 예상 실제 세액이 아닙니다. 세무원가·공제 확인 후 재계산합니다.</p>' : '')
        + '<div class="funded-legs">'
        + [...(plan.sell_legs || []), ...(plan.buy_legs || [])].map((leg) => '<article class="funded-leg"><h4>'
          + esc(leg.side === 'SELL' ? '① 매도 재원' : '② 결제 확인 후 매수') + ' · ' + esc(leg.display_name) + ' (' + esc(leg.ticker) + ')</h4>'
          + '<p><strong>' + esc(leg.quantity) + '주' + (leg.full_exit ? ' · 전량' : '') + '</strong> · ' + esc(planMoney(leg.price_low, leg.currency)) + ' ~ ' + esc(planMoney(leg.price_high, leg.currency)) + '</p>'
          + '<p>' + esc(leg.side === 'SELL' ? '하단 지정가 체결 가정 · 비용·충당 후 확보 ' + planMoney(leg.net_funding_krw, 'KRW') : '상단 기준 비용 포함 필요 ' + planMoney(leg.cash_required_krw, 'KRW')) + '</p>'
          + '<p>' + esc(leg.reason || '지지 안정·투자 논지·비용 후 손익비 재확인') + '</p>'
          + (leg.conditions && leg.conditions.length ? '<details><summary>원분석 매수 조건·보류 사유</summary><p>' + esc(fullConditions(leg.conditions)) + '</p></details>' : '')
          + '</article>').join('') + '</div>';
    }
    return '<section class="funded-rebalance" id="funded-' + esc(String(plan.market).toLowerCase()) + '" aria-label="매도 후 매수 리밸런싱"><h3>매도 → 자금 확보 → 매수</h3>'
      + '<p>계좌 기준 ' + esc(dateTime(plan.account_asof)) + ' · 계산 ' + esc(dateTime(plan.calculated_at)) + '</p>'
      + body + '<details><summary>실행 순서·세금·검증 한계</summary><p>' + esc(fullConditions([...(plan.conditions || []), ...(plan.assumptions || [])])) + '</p>'
      + '<p><a href="https://github.com/nornen0202/TradingAgents/blob/main/Docs/funded_rebalance_ko.md">리밸런싱 비교 검증 보고서</a></p></details></section>';
  }
  function tradeSummaryRow(entry, item) {
    const ticker = entry.dataset.ticker;
    const direction = entry.querySelector('.strategy-direction').textContent;
    const readiness = entry.querySelector('.card-title .row-mode').textContent;
    const inputPrice = entry.querySelector('.price-line strong').textContent;
    const summaryRow = (item.rows || []).find((row) => tickerKeys(row.ticker)[0] === ticker);
    const research = summaryRow?.research_plan;
    const todayCard = summaryRow?.order_card;
    let plans = tradePlans(item, ticker);
    const hasPlan = plans.length > 0;
    if (!hasPlan) plans = [{phase: 'OBSERVE', action: 'WAIT', quantity: null, currency: panelCurrency(item), reasons: ['수량·가격 계획 자료를 다시 생성해야 합니다.'], conditions: []}];
    const sizingBlocked = planBlocked(item);
    const rowBlocked = sizingBlocked || ['RECHECK', 'RESEARCH'].includes(entry.dataset.readiness);
    const planRecheck = (plan) => hasPlan && (rowBlocked || (plan.phase !== 'OBSERVE' && (plan.status === 'RECHECK' || !(sourceTime(plan.valid_until) > Date.now()))));
    const withheld = '<strong class="plan-value">표시 보류</strong>';
    let quantities = planParts(plans, (plan) => {
      if (planRecheck(plan)) {
        const reason = research && zeroPlanReasons[plan.zero_reason_code];
        return withheld + (reason ? '<small>입력 계좌 기준 · ' + esc(reason) + '</small>' : '');
      }
      const qty = numeric(plan.quantity);
      const valid = Number.isInteger(qty) && qty >= 0;
      const lot = plan.minimum_lot_review;
      const revision = plan.quantity_revision;
      return '<strong class="plan-value">' + (valid ? esc(fmt(qty)) + '주' : '산출 보류') + '</strong><small>' + esc(valid && qty === 0 ? zeroPlanReasons[plan.zero_reason_code] || plan.status_label || '추가 거래 없음' : '입력 계좌 기준 검토 수량') + '</small>'
        + (revision && revision.revised_quantity > 0 ? '<small>원목표 ' + esc(Number(revision.target_shares).toFixed(3)) + '주 → ' + esc(fmt(revision.revised_quantity)) + '주 · 보유 ' + esc((revision.holding_fraction * 100).toFixed(1)) + '% 감축' + (revision.full_exit ? ' · 전량 매도' : '') + '</small><small>' + (revision.risk_reduction ? '위험 축소 최소 단위' : '익절·조정 정수 배분') + ' · 조건 확인 후 검토</small>' : '')
        + (lot ? '<details class="plan-lot-review"><summary>최소 단위 1주 비교</summary><small>보유량의 ' + esc((Number(lot.holding_fraction) * 100).toFixed(1)) + '% · 거래대금 ' + esc(planMoney(lot.gross_amount, lot.currency)) + '</small><small>배정액 초과 ' + esc(planMoney(lot.allocation_excess_krw, 'KRW')) + (lot.below_min_trade ? ' · 최소 거래금액 미달' : '') + '</small><small>별도 감축 결정 필요 · 주문 수량에 포함되지 않음</small></details>' : '');
    });
    const rotation = item.funded_rebalance || {};
    const rotationLeg = [...(rotation.sell_legs || []), ...(rotation.buy_legs || [])].find((leg) => tickerKeys(leg.ticker).some((key) => tickerKeys(ticker).includes(key)));
    if (rotationLeg && !sizingBlocked) quantities += '<small class="funded-quantity"><a href="#funded-' + esc(String(rotation.market).toLowerCase()) + '">별도 교체안 ' + esc(rotationLeg.side === 'SELL' ? '매도 ' : '매수 ') + esc(rotationLeg.quantity) + '주</a> · 위 계획과 합산 금지</small>';
    const observation = researchQuote(research?.observation || research?.last_observation);
    const prices = (observation ? '<small>투자 검토 · ' + esc(observation) + '</small>' : '') + planParts(plans, (plan) => planRecheck(plan) ? withheld : '<strong class="plan-value">' + esc(planPrice(plan)) + '</strong><small>' + esc(['TRIGGER', 'TRIGGER_RANGE', 'REFERENCE'].includes(plan.price_kind) ? '발동 기준 · 체결 범위 아님' : plan.price_kind === 'NONE' ? '추가 거래 계획 없음' : '분석의 가격 범위') + '</small>' + (plan.price_confirmation ? '<small>확인 방식: ' + esc(({close:'종가 확인', intraday:'장중 확인', two_bar:'2개 봉 확인'})[String(plan.price_confirmation).toLowerCase()] || plan.price_confirmation) + '</small>' : ''));
    const amounts = planParts(plans, (plan) => {
      if (planRecheck(plan)) return withheld;
      const amount = plan.estimated_net_cash ?? plan.estimated_gross_high;
      const fee = numeric(plan.estimated_fees);
      const costKnown = Number.isFinite(numeric(plan.estimated_net_cash));
      const label = !costKnown && Number.isFinite(numeric(amount)) ? '거래대금 · 비용 미확정' : plan.action === 'SELL' ? '상단 기준 예상 수령액' : plan.action === 'BUY' ? '상단 기준 예상 지출' : '추가 거래 금액';
      const funding = plan.one_share_funding;
      return '<strong class="plan-value">' + esc(planMoney(Number.isFinite(numeric(amount)) ? Math.abs(Number(amount)) : null, plan.currency)) + '</strong><small>' + esc(label) + (Number.isFinite(fee) ? ' · 수수료·거래세 ' + esc(planMoney(fee, plan.currency)) : '') + '</small>' + (funding && plan.quantity === 0 ? '<small>1주 필요자금 ' + esc(planMoney(funding.required_krw, 'KRW')) + '</small><small>매수 예산 부족 ' + esc(planMoney(funding.cash_shortfall_krw, 'KRW')) + ' · 배정 부족 ' + esc(planMoney(funding.allocation_shortfall_krw, 'KRW')) + '</small>' : '');
    });
    const checks = research?.price_checks || [];
    const thesis = research?.thesis || {};
    const wantsEntry = ['STARTER', 'ADD'].includes(thesis.conditional_entry_action);
    const focus = (wantsEntry ? checks.find((check) => check.level.level_type === 'BREAKOUT' && check.level.confirmation === 'close') :
      checks.find((check) => ['TRIM', 'STOP_LOSS', 'INVALIDATION'].includes(check.level.level_type) && check.observation))
      || checks.find((check) => check.observation) || checks[0];
    const conditions = (research && research.status === 'DATED_PLAN'
      ? `<small>${esc(research.holder_summary)}${focus ? '<br>' + esc(researchLevel(focus.level)) + ' · ' + esc(researchStatus[focus.status]) : ''}</small>` : '') + planParts(plans, (plan) => {
      const quantity = numeric(plan.quantity);
      const recheck = planRecheck(plan);
      const current = entry.dataset.readiness === 'READY' && plan.phase === 'NOW' && quantity > 0 && plan.status === 'CONDITIONAL' && !recheck;
      const state = current ? '검토 가능 · 주문 전 최종 확인' : plan.phase === 'OBSERVE' ? '현재 주문 없음' : recheck ? '현재 주문 없음 · 최신 자료 재확인' : !Number.isFinite(quantity) ? '현재 주문 없음 · 수량 산정 보류' : quantity === 0 ? '현재 주문 없음 · 수량·배정 재검토' : '조건 충족 전 주문 없음';
      const reasons = recheck ? '' : fullConditions(plan.reasons);
      const trigger = fullConditions(plan.condition, plan.trigger_conditions);
      const issue = !recheck && Array.isArray(plan.reasons) ? plan.reasons[0] : '';
      return '<span class="plan-status">' + esc(state) + '</span>' + (issue ? '<small>' + esc(issue) + '</small>' : '') + (trigger || reasons ? '<details class="plan-details" data-plan-id="' + esc(plan.id || ticker + ':' + plan.phase) + '"><summary>' + (recheck ? '분석 당시 발동 조건 참고' : '발동 조건·산출 근거 전체 보기') + '</summary>' + (trigger ? '<span class="plan-condition">' + esc(trigger) + '</span>' : '') + (reasons ? '<small>' + esc(reasons) + '</small>' : '') + (plan.valid_until ? '<small>기한 ' + esc(dateTime(plan.valid_until)) + '</small>' : '') + '</details>' : '');
    });
    return `<tr data-ticker="${esc(ticker)}"><td class="plan-symbol" data-label="종목"><button type="button" class="summary-detail" data-detail-target="${esc(entry.id)}" aria-label="${esc(entry.dataset.name)} 전략 조건·위험 상세 보기">${esc(entry.dataset.name)}</button><small>${esc(ticker)} · ${esc(roleLabel(entry.dataset.group))}</small><small>입력 시세 ${esc(inputPrice)}${panelCurrency(item) === 'USD' ? ' USD' : '원'}</small></td><td class="plan-action" data-label="전략"><span class="summary-direction" data-direction="${esc(entry.dataset.direction)}">${esc(direction)}</span><small>${esc(readiness)}</small>${todayCard ? `<small class="oc-today-line">${rowBlocked || todayCard.execution_blocked === true ? `오늘 할 일 · ${esc('현재 주문 없음 · 장중 조건 재확인')}` : `오늘 할 일 · ${esc(todayCard.today_action || '없음')} · ${esc(todayCard.status || '-')}`}</small>` : ''}</td><td class="plan-quantity" data-label="검토 수량">${quantities}</td><td class="plan-price" data-label="가격 범위·기준">${prices}</td><td class="plan-amount" data-label="예상 금액">${amounts}</td><td class="plan-check" data-label="발동 조건·현재 상태">${conditions}</td></tr>`;
  }
  function panelCurrency(item) { return String(item.market || '').toUpperCase() === 'US' ? 'USD' : 'KRW'; }
  function applyView(panel) {
    const view = views[panel.dataset.market];
    const entries = [...panel.querySelectorAll('.action-card')];
    const ordered = [...entries].sort((a, b) => {
      if (view.sort === 'name') return a.dataset.search.localeCompare(b.dataset.search, 'ko');
      if (view.sort === 'change') {
        const left = numeric(a.dataset.change), right = numeric(b.dataset.change);
        if (!Number.isFinite(left)) return Number.isFinite(right) ? 1 : 0;
        if (!Number.isFinite(right)) return -1;
        return right - left;
      }
      return Number(a.dataset.order) - Number(b.dataset.order);
    });
    const container = panel.querySelector('.cards');
    if (ordered.some((entry, index) => entry !== entries[index])) container.append(...ordered);
    const terms = view.search.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const entry of entries) {
      const inGroup = view.group === 'ALL' || (view.group === 'TOP' ? entry.dataset.top === 'true' : entry.dataset.group === view.group);
      entry.hidden = !inGroup || (view.direction !== 'all' && entry.dataset.direction !== view.direction) || !terms.every((term) => entry.dataset.search.includes(term));
      if (!entry.hidden) visible += 1;
    }
    panel.querySelectorAll('[data-group-target]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.groupTarget === view.group)));
    panel.querySelectorAll('[data-direction-target]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.directionTarget === view.direction)));
    panel.querySelector('.result-count').textContent = entries.length + '개 중 ' + visible + '개 표시 · ' + directionLabels[view.direction];
    panel.querySelector('.strategy-summary h3').textContent = view.direction === 'all' && view.group === 'ALL' && !view.search ? '전체 전략 한눈에' : directionLabels[view.direction] + ' · ' + visible + '종목';
    panel.querySelector('.filter-empty').hidden = visible > 0 || entries.length === 0;
    const scroll = panel.querySelector('.summary-scroll');
    const scrollTop = scroll.scrollTop;
    const openPlans = new Set([...scroll.querySelectorAll('.plan-details[open]')].map((detail) => detail.dataset.planId));
    const focusedPlan = document.activeElement?.closest('.plan-details')?.dataset.planId;
    panel.querySelector('.strategy-summary tbody').innerHTML = ordered.filter((entry) => !entry.hidden).map((entry) => tradeSummaryRow(entry, currentPayload.markets[panel.dataset.market] || {})).join('');
    panel.querySelectorAll('.plan-details').forEach((detail) => {
      detail.open = openPlans.has(detail.dataset.planId);
      if (detail.dataset.planId === focusedPlan) detail.querySelector('summary').focus({preventScroll: true});
    });
    scroll.scrollTop = scrollTop;
    scroll.hidden = visible === 0;
  }
  function updateCards(panel, item) {
    const rows = Array.isArray(item.rows) ? item.rows : [];
    const ranked = [...rows].sort((a, b) => rowPriority(b, workStrategy(item, b.ticker)) - rowPriority(a, workStrategy(item, a.ticker)));
    const topTickers = new Set(ranked.slice(0, Math.min(3, ranked.length)).map((row) => tickerKeys(row.ticker)[0]));
    const opened = new Set();
    panel.querySelectorAll('.action-card').forEach((entry) => entry.querySelectorAll('details').forEach((detail, index) => {
      if (detail.open) opened.add(entry.dataset.ticker + ':' + index);
    }));
    const active = document.activeElement;
    const focusedDirection = active && active.dataset.directionTarget;
    const focusedDetail = active && active.dataset.detailTarget;
    const focusedCard = active && active.closest('.action-card');
    const focusedIndex = focusedCard ? [...focusedCard.querySelectorAll('summary, a, button')].indexOf(active) : -1;
    const focusedTicker = focusedCard && focusedCard.dataset.ticker;
    const health = marketHealth(item, rows);
    panel.querySelector('.market-health').className = 'health market-health health-' + health.className;
    panel.querySelector('.market-health').textContent = health.label;
    const sizingBlocked = planBlocked(item);
    panel.querySelector('.execution-warning').hidden = !sizingBlocked;
    const reportWarning = panel.querySelector('.report-snapshot-warning');
    if (reportWarning) reportWarning.hidden = !sizingBlocked;
    panel.querySelector('.plan-method').hidden = sizingBlocked;
    panel.querySelector('.overview-container').innerHTML = marketOverview(rows, item);
    panel.querySelector('.first-screen-container').innerHTML = firstScreenBlock(item.account_first_screen);
    panel.querySelector('.journal-container').innerHTML = tradeJournalBlock(item.trade_journal);
    panel.querySelector('.funded-container').innerHTML = fundedRebalance(item);
    panel.querySelector('.order-summary-container').innerHTML = orderCardSummary(item.order_card_summary, sizingBlocked);
    panel.querySelector('.plan-overview-container').innerHTML = sizingBlocked ? '' : planOverview(item.trade_plan);
    panel.querySelector('.cards').innerHTML = ranked.map((row) => card(row, item, topTickers, panel.dataset.market)).join('') || '<p class="empty">' + esc(health.empty || '현재 표시할 전략 데이터가 없습니다.') + '</p>';
    const counts = {TOP: topTickers.size, ALL: rows.length};
    panel.querySelectorAll('.action-card').forEach((entry, index) => {
      entry.dataset.order = String(index);
      counts[entry.dataset.group] = (counts[entry.dataset.group] || 0) + 1;
      entry.querySelectorAll('details').forEach((detail, detailIndex) => { detail.open = opened.has(entry.dataset.ticker + ':' + detailIndex); });
    });
    panel.querySelectorAll('[data-group-target]').forEach((button) => {
      button.textContent = button.dataset.label + ' ' + (counts[button.dataset.groupTarget] || 0);
    });
    applyView(panel);
    if (focusedDirection) [...panel.querySelectorAll('[data-direction-target]')].find((node) => node.dataset.directionTarget === focusedDirection)?.focus({preventScroll: true});
    if (focusedDetail) [...panel.querySelectorAll('[data-detail-target]')].find((node) => node.dataset.detailTarget === focusedDetail)?.focus({preventScroll: true});
    if (focusedTicker && focusedIndex >= 0) {
      const entry = [...panel.querySelectorAll('.action-card')].find((node) => node.dataset.ticker === focusedTicker);
      if (entry && !entry.hidden) entry.querySelectorAll('summary, a, button')[focusedIndex]?.focus({preventScroll: true});
    }
  }
  function mountMarket(panel) {
    if (panel.dataset.mounted) return;
    const market = panel.dataset.market;
    const item = currentPayload.markets[market] || {};
    const view = views[market];
    const sourceLabel = item.integrated_report
      ? item.integrated_report.analysis_only === true ? 'Work 분석 결합 · 현재 실행 우선' : '현재 Work 종합 완료'
      : item.reference_report ? '기본 전략 · 분석 시점 Work 참고' : '기본 전략';
    const receipt = item.freshness_receipt || {};
    panel.innerHTML = '<div class="market-head"><div><p class="eyebrow">' + market.toUpperCase() + ' STRATEGY</p><h2>' + market.toUpperCase() + ' 투자 액션</h2></div><div><span class="health health-neutral">' + sourceLabel + '</span><span class="health market-health"></span></div></div>'
      + '<div class="first-screen-container"></div>'
      + '<p class="snapshot-clock">입력 시세 기준 ' + esc(dateTime(receipt.market_data_oldest_at)) + ' · 입력 계좌 기준 ' + esc(dateTime(receipt.account_as_of)) + '</p>'
      + attemptStatus(item)
      + '<p class="expiry-warning execution-warning" role="status" hidden><strong>장중 적용 보류</strong> · 최신 전체 분석, 시세, 계좌가 확인될 때까지 매매 가격·수량·예상 금액 표시를 보류합니다. 아래 전략과 발동 조건은 분석 당시 참고 자료입니다.</p>'
      + '<details class="source-disclosure"><summary>분석 기준일·갱신 실행 상세</summary>'
      + '<div class="source-meta"><span>일봉 가격 기준일 ' + esc(receipt.analysis_trade_date_oldest || '미확인') + '</span><span>자료 갱신 실행 ' + esc(dateTime(item.started_at)) + '</span><span>실행 ID ' + esc(item.run_id || '-') + '</span></div></details><div class="overview-container"></div>'
      + '<div class="strategy-toolbar"><label for="search-' + market + '">종목 검색<input id="search-' + market + '" type="search" maxlength="100" placeholder="종목명 · 티커 · 업종" value="' + esc(view.search) + '" autocomplete="off" aria-controls="cards-' + market + '"></label>'
      + '<label for="sort-' + market + '">정렬<select id="sort-' + market + '"><option value="priority">우선순위</option><option value="name">종목명순</option><option value="change">등락률순 ↓</option></select></label></div>'
      + '<nav class="strategy-filters" aria-label="종목 유형">' + groups.map((group, index) => '<button type="button" data-group-target="' + group + '" data-label="' + ['핵심','보유','관심','신규','전체'][index] + '" aria-pressed="false"></button>').join('') + '</nav>'
      + '<p class="result-count" role="status" aria-live="polite" aria-atomic="true"></p>'
      + '<div class="funded-container"></div>'
      + '<div class="order-summary-container"></div>'
      + '<section class="strategy-summary" id="summary-' + market + '" tabindex="-1"><h3>전체 전략 한눈에</h3><p class="readiness-note">종목명을 누르면 상세 근거가 열립니다.</p><p class="plan-source-note">' + esc((item.trade_plan || {}).account_asof ? '수량 기준 계좌 ' + dateTime(item.trade_plan.account_asof) : '수량 기준 계좌 확인 불가') + ' · KR 원화 / US 달러</p><div class="plan-overview-container"></div><details class="plan-method"><summary>수량·비용 계산 기준</summary><p>' + esc(fullConditions((item.trade_plan || {}).assumptions) || '정수 수량과 수수료를 반영한 검토안입니다.') + '</p><p>조건부 계획은 현재 주문과 구분합니다. 여러 계획은 동시에 실행하는 주문 묶음이 아닙니다. 매도 예정 대금을 미리 매수 예산으로 쓰지 않으며, 종목별 상세 근거와 현재 상태를 함께 확인하세요.</p></details><div class="filter-empty" hidden><p>검색 조건에 맞는 종목이 없습니다.</p><button type="button" class="reset-filters">검색·필터 초기화</button></div><div class="summary-scroll" role="region" aria-label="종목별 매매 전략표 · 스크롤하여 전체 보기" tabindex="0"><table><thead><tr><th scope="col">종목</th><th scope="col">전략</th><th scope="col">검토 수량</th><th scope="col">가격 범위·기준</th><th scope="col">예상 금액</th><th scope="col">발동 조건·현재 상태</th></tr></thead><tbody></tbody></table></div></section>'
      + '<div class="cards" id="cards-' + market + '"></div><div class="journal-container"></div>' + integratedReport(item) + integratedReport(item, 'reference_report');
    const search = panel.querySelector('input');
    const sort = panel.querySelector('select');
    sort.value = view.sort;
    const update = () => { applyView(panel); syncUrl(); };
    panel.addEventListener('click', (event) => {
      const direction = event.target.closest('[data-direction-target]');
      if (direction) {
        view.direction = direction.dataset.directionTarget === view.direction ? 'all' : direction.dataset.directionTarget;
        view.group = 'ALL'; view.search = ''; search.value = ''; update();
        const summary = panel.querySelector('.strategy-summary');
        summary.scrollIntoView({block: 'start'}); summary.focus({preventScroll: true});
      }
      const detail = event.target.closest('[data-detail-target]');
      if (detail) {
        const card = document.getElementById(detail.dataset.detailTarget);
        if (card && !card.hidden) { card.scrollIntoView({block: 'start'}); card.focus({preventScroll: true}); }
      }
      if (event.target.closest('.back-to-overview')) {
        const summary = panel.querySelector('.strategy-summary');
        summary.scrollIntoView({block: 'start'}); summary.focus({preventScroll: true});
      }
    });
    search.addEventListener('input', () => {
      view.search = search.value;
      if (view.search.trim() && view.group === 'TOP') view.group = 'ALL';
      update();
    });
    sort.addEventListener('change', () => { view.sort = sort.value; update(); });
    panel.querySelectorAll('[data-group-target]').forEach((button) => button.addEventListener('click', () => { view.group = button.dataset.groupTarget; update(); }));
    panel.querySelector('.reset-filters').addEventListener('click', () => {
      view.group = 'ALL'; view.direction = 'all'; view.search = ''; view.sort = 'priority'; search.value = ''; sort.value = 'priority'; update(); search.focus();
    });
    if (view.search.trim() && view.group === 'TOP') view.group = 'ALL';
    panel.dataset.mounted = 'true';
    updateCards(panel, item);
    panel.querySelectorAll('.integrated-report').forEach(report => window.TradingAgentsReader?.enhance(report));
  }
  function selectMarket(market) {
    selectedMarket = market;
    tabs.querySelectorAll('button').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.target === market)));
    root.querySelectorAll('[data-market]').forEach((panel) => {
      panel.hidden = panel.dataset.market !== market;
      if (!panel.hidden) mountMarket(panel);
    });
    syncUrl();
  }
  function scheduleExpiry() {
    clearTimeout(expiryTimer);
    const now = Date.now();
    const deadlines = Object.values(currentPayload.markets).flatMap((item) => [
      marketDataDeadline(item),
      planAccountDeadline(item),
      ...(item.rows || []).map((row) => sourceTime((row.quality || {}).row_valid_until)),
      ...(Array.isArray(item.trade_plan?.rows) ? item.trade_plan.rows : []).map((plan) => sourceTime(plan?.valid_until)),
    ]).filter((deadline) => Number.isFinite(deadline) && deadline > now);
    if (deadlines.length) expiryTimer = setTimeout(refreshExpiry, Math.min(2147483647, Math.max(50, Math.min(...deadlines) - now + 50)));
  }
  function refreshExpiry() {
    if (!currentPayload) return;
    root.querySelectorAll('[data-mounted]').forEach((panel) => updateCards(panel, currentPayload.markets[panel.dataset.market] || {}));
    scheduleExpiry();
  }
  function render(payload) {
    if (requestedRun && String((payload.markets[requestedMarket] || {}).run_id || '') !== requestedRun) {
      throw new Error('Telegram 링크의 분석 실행 ID와 현재 투자 대시보드 실행 ID가 일치하지 않습니다. 최신 알림을 사용하세요.');
    }
    currentPayload = payload;
    tabs.hidden = false;
    tabs.innerHTML = ['kr', 'us'].map((market) => '<button type="button" data-target="' + market + '" aria-pressed="false">' + market.toUpperCase() + '</button>').join('');
    root.innerHTML = ['kr', 'us'].map((market) => '<section class="market-panel" data-market="' + market + '" hidden></section>').join('');
    tabs.querySelectorAll('button').forEach((button) => button.addEventListener('click', () => selectMarket(button.dataset.target)));
    selectMarket(selectedMarket);
    status.textContent = '페이지 생성 ' + dateTime(payload.generated_at) + ' · 게시 시각은 원분석·시세·계좌의 갱신 시각이 아닙니다.';
    scheduleExpiry();
  }
  async function start() {
    if (loading) return;
    loading = true;
    refreshButton.disabled = true;
    root.setAttribute('aria-busy', 'true');
    status.classList.remove('error');
    status.textContent = '최신 전략 데이터를 확인하고 있습니다.';
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch(document.body.dataset.strategyUrl || 'strategy.json', {cache: 'no-store', credentials: 'omit', signal: controller.signal});
      if (!response.ok) throw new Error('통합 투자 전략이 아직 게시되지 않았습니다.');
      const payload = await response.json();
      if (payload.schema !== 'tradingagents.mobile-strategy/v1' || !payload.markets || typeof payload.markets !== 'object' || Array.isArray(payload.markets)
          || Object.values(payload.markets).some((item) => !item || typeof item !== 'object' || Array.isArray(item)
            || (item.rows != null && (!Array.isArray(item.rows) || item.rows.some((row) => !row || typeof row !== 'object' || Array.isArray(row)))))) {
        throw new Error('통합 전략 데이터 형식이 올바르지 않습니다.');
      }
      const previousPayload = currentPayload;
      try {
        render(payload);
      } catch (error) {
        // Keep the last known snapshot if nested report data cannot render.
        if (previousPayload) render(previousPayload);
        else { currentPayload = undefined; tabs.hidden = true; root.replaceChildren(); }
        throw error;
      }
    } catch (error) {
      status.classList.add('error');
      status.textContent = (error.name === 'AbortError' ? '데이터 연결 시간이 초과되었습니다.' : error.message || '통합 투자 전략을 열 수 없습니다.')
        + (currentPayload ? ' 이전에 받은 데이터를 표시 중입니다.' : '') + ' 새로고침으로 다시 시도하세요.';
    } finally {
      clearTimeout(timeout);
      loading = false;
      refreshButton.disabled = false;
      root.setAttribute('aria-busy', 'false');
    }
  }
  refreshButton.addEventListener('click', start);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshExpiry(); });
  window.addEventListener('pageshow', refreshExpiry);
  start();
})();