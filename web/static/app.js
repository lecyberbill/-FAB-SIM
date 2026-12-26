(() => {
  'use strict';

  const ICONS = {
    play: '<path d="M7 4.5v15l12-7.5-12-7.5Z" fill="currentColor" stroke="none"/>',
    pause: '<rect x="6" y="5" width="4" height="14" rx="1" fill="currentColor" stroke="none"/><rect x="14" y="5" width="4" height="14" rx="1" fill="currentColor" stroke="none"/>',
    step: '<path d="M5 5l9 7-9 7V5Z" fill="currentColor" stroke="none"/><rect x="16" y="5" width="3" height="14" rx="1" fill="currentColor" stroke="none"/>',
    reset: '<path d="M4.5 12a7.5 7.5 0 1 0 2.4-5.5"/><path d="M4 4.5v5h5"/>',
    settings: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2.2"/><circle cx="9" cy="17" r="2.2"/>',
    download: '<path d="M12 4v11"/><path d="M8 11l4 4 4-4"/><path d="M5 19h14"/>',
    wallet: '<rect x="3" y="6" width="18" height="13" rx="3"/><path d="M3 10h18"/><circle cx="16.5" cy="14.5" r="1.2" fill="currentColor" stroke="none"/>',
    calendar: '<rect x="3.5" y="5" width="17" height="15" rx="3"/><path d="M3.5 9.5h17M8 3v4M16 3v4"/>',
    clipboard: '<rect x="5" y="4.5" width="14" height="16" rx="2.5"/><path d="M9 4.5h6v2.2H9zM8.5 11h7M8.5 14.5h7M8.5 18h4"/>',
    target: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.6"/><circle cx="12" cy="12" r="1.2" fill="currentColor" stroke="none"/>',
    users: '<circle cx="9" cy="8" r="3.2"/><path d="M3 19.5c.4-3.2 2.8-5.2 6-5.2s5.6 2 6 5.2"/><circle cx="17" cy="9" r="2.4"/><path d="M16 14.4c2.7.1 4.5 1.8 5 4.6"/>',
    trend: '<path d="M4 17l5.5-5.5 3.5 3.5L20 7.5"/><path d="M15.5 7.5H20V12"/>',
    check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    x: '<path d="M6 6l12 12M18 6L6 18"/>',
    message: '<path d="M4 6.5A2.5 2.5 0 0 1 6.5 4h11A2.5 2.5 0 0 1 20 6.5v7A2.5 2.5 0 0 1 17.5 16H10l-4.5 3.5V16A2.5 2.5 0 0 1 4 13.5z"/>',
    bolt: '<path d="M13 2.5 5.5 13H11l-1 8.5L18.5 10H13z"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.4v.2"/>',
    chart: '<path d="M4 20V4"/><path d="M4 20h16"/><path d="M7.5 16l4-5 3 2.5 4.5-6.5"/>',
    factory: '<path d="M3.5 20V9l5 3V8l5 3V5.5h7V20z"/><path d="M7.5 16h2M12 16h2M16.5 16h2"/>',
    shield: '<path d="M12 3.5 19 6v5.5c0 4.2-2.8 7.2-7 9-4.2-1.8-7-4.8-7-9V6z"/><path d="M9 12l2.2 2.2L15.5 10"/>',
    refresh: '<path d="M20 11a8 8 0 0 0-14.5-3.5L4 9"/><path d="M4 4.5V9h4.5"/><path d="M4 13a8 8 0 0 0 14.5 3.5L20 15"/><path d="M20 19.5V15h-4.5"/>',
    eye: '<path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12s-3.5 6.5-9.5 6.5S2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/>',
    alert: '<path d="M12 3.5 22 20H2z"/><path d="M12 9.5v4.5M12 16.8v.2"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7.5V12l3 2"/>',
    layers: '<path d="M12 3.5 21 8l-9 4.5L3 8z"/><path d="M3 12l9 4.5 9-4.5"/><path d="M3 16l9 4.5 9-4.5"/>',
    cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx="1"/><path d="M9 2.5V6M15 2.5V6M9 18v3.5M15 18v3.5M2.5 9H6M2.5 15H6M18 9h3.5M18 15h3.5"/>',
    route: '<circle cx="5" cy="6" r="2"/><circle cx="19" cy="18" r="2"/><path d="M7 6h5a3 3 0 0 1 3 3v0a3 3 0 0 1-3 3H9a3 3 0 0 0-3 3v0a3 3 0 0 0 3 3h8"/>',
    dot: '<circle cx="12" cy="12" r="4" fill="currentColor" stroke="none"/>',
    arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>'
  };

  function icon(name, size = 16) {
    const body = ICONS[name] || ICONS.dot;
    return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
  }

  const ROLE_FALLBACK = {
    DIRECTEUR: { label: 'Henri Delacroix', fn: 'Direction', initials: 'HD' },
    COMPTABLE: { label: 'Claire Vasseur', fn: 'Comptabilité', initials: 'CV' },
    VENDEUR: { label: 'Marco Bellini', fn: 'Commerce', initials: 'MB' },
    KARIM: { label: 'Karim Benali', fn: 'Atelier · CNC-1', initials: 'KB' },
    LUCAS: { label: 'Lucas Moreau', fn: 'Atelier · CNC-2', initials: 'LM' },
    SOPHIE: { label: 'Sophie Laurent', fn: 'Atelier · CNC-3', initials: 'SL' },
    MJ: { label: 'Oracle du Marché', fn: 'Maître du Jeu', initials: 'OR' },
    SYSTEME: { label: 'Système', fn: 'Moteur déterministe', initials: 'SY' }
  };
  const ROLE_ORDER = ['DIRECTEUR', 'COMPTABLE', 'VENDEUR', 'KARIM', 'LUCAS', 'SOPHIE'];
  const AVATAR_FILES = {
    DIRECTEUR: 'DIRECTEUR.svg', COMPTABLE: 'COMPTABLE.svg', VENDEUR: 'VENDEUR.svg',
    KARIM: 'KARIM.svg', LUCAS: 'LUCAS.svg', SOPHIE: 'SOPHIE.svg', MJ: 'MJ.svg'
  };
  const ITEM_COLORS = { ACIER: '#9fb3cc', CUIVRE: '#ff9a5a', TITANE: '#b39cff', V1: '#4de1d0', G2: '#62a8ff', T3: '#ffb347' };
  const STATUS_LABELS = {
    PROPOSED: 'Proposée', ACCEPTED: 'Acceptée', IN_PRODUCTION: 'En production', DELIVERED: 'Livrée',
    LATE: 'En retard', CANCELLED: 'Annulée', REJECTED: 'Refusée'
  };
  const STATUS_BADGES = {
    PROPOSED: 'blue', ACCEPTED: 'cyan', IN_PRODUCTION: 'violet', DELIVERED: 'green',
    LATE: 'red', CANCELLED: 'gray', REJECTED: 'gray'
  };
  const CATEGORY_META = {
    CAPITAL_INITIAL: ['Capital', 'violet'], VENTE: ['Vente', 'green'], ACHAT_MATIERE: ['Achat matière', 'amber'],
    SALAIRE: ['Salaire', 'blue'], CHARGE_FIXE: ['Charge fixe', 'gray'], PENALITE_RETARD: ['Pénalité', 'red'],
    REPARATION: ['Réparation', 'violet'], REMBOURSEMENT: ['Remboursement', 'cyan']
  };
  const KIND_LABELS = {
    action: 'Action', message: 'Message', marche: 'Marché', alea: 'Aléa', logistique: 'Logistique', vente: 'Vente',
    finance: 'Finance', charge: 'Charge', alerte: 'Alerte', faillite: 'Faillite', fin: 'Fin', cloture: 'Clôture',
    pensee: 'Pensée', erreur: 'Erreur', fenetre: 'Fenêtre', regie: 'Régie', signal: 'Hors phase', orchestration: 'Orchestration'
  };
  const PROTOCOL_KINDS = ['fenetre', 'regie', 'signal', 'orchestration'];
  const FEED_FILTERS = [
    { id: 'all', label: 'Tout', test: () => true },
    { id: 'actions', label: 'Actions', test: (e) => e.kind === 'action' },
    { id: 'rejected', label: 'Rejets', test: (e) => (e.kind === 'action' && parseJson(e.payload_json, {}).status === 'REJECTED') || e.kind === 'erreur' },
    { id: 'messages', label: 'Messages', test: (e) => e.kind === 'message' },
    { id: 'protocol', label: 'Protocole', test: (e) => PROTOCOL_KINDS.includes(e.kind) },
    { id: 'world', label: 'Monde & finance', test: (e) => ['marche', 'alea', 'logistique', 'vente', 'finance', 'charge', 'alerte', 'faillite', 'fin', 'cloture'].includes(e.kind) },
    { id: 'thoughts', label: 'Pensées', test: (e) => e.kind === 'pensee' }
  ];
  const TABS = [
    { id: 'atelier', label: 'Atelier & stocks', icon: 'factory' },
    { id: 'commandes', label: 'Commandes', icon: 'clipboard', countKey: 'orders' },
    { id: 'livre', label: 'Grand livre', icon: 'wallet' },
    { id: 'audit', label: 'Audit & dérive', icon: 'shield' },
    { id: 'messages', label: 'Messages', icon: 'message', countKey: 'messages' },
    { id: 'protocoles', label: 'Protocoles', icon: 'route' },
    { id: 'autopsie', label: 'Autopsie', icon: 'chart' }
  ];
  const TAB_TITLES = {
    atelier: 'Atelier & stocks', commandes: 'Carnet de commandes', livre: 'Grand livre comptable',
    audit: 'Audit & dérive', messages: 'Messagerie interne', protocoles: 'Comparaison des protocoles',
    autopsie: 'Rapport d\'autopsie'
  };

  const state = {
    snapshot: null,
    health: null,
    sseConnected: false,
    tab: 'atelier',
    feedFilter: 'all',
    feedActor: null,
    autoScroll: true,
    suppressScroll: false,
    scrollCheckTimer: null,
    delayInitialized: false,
    delayTouched: false,
    reportMarkdown: null,
    reportKey: null,
    reportLoading: false,
    reportError: null,
    history: [],
    historyLoaded: false,
    historyLoading: false,
    historyError: null,
    marathon: null,
    marathonAnalysis: null,
    benchmark: null,
    benchmarkAnalysis: null,
    pendingProtocol: null,
    modalOpen: false,
    refreshing: false,
    refreshQueued: false,
    refreshTimer: null
  };

  const $ = (sel) => document.querySelector(sel);

  // ------------------------------------------------------------------ formatting
  function esc(value) {
    return String(value ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
  }
  function num(value, fallback = 0) {
    const n = Number(value);
    return Number.isFinite(n) ? n : fallback;
  }
  function eur(value, digits = 0) {
    const n = num(value);
    const sign = n < 0 ? '-' : '';
    return `${sign}${Math.abs(n).toLocaleString('fr-FR', { minimumFractionDigits: digits, maximumFractionDigits: digits })} €`;
  }
  function compactEur(value) {
    const n = num(value);
    if (Math.abs(n) >= 1000) return `${(n / 1000).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} k€`;
    return `${Math.round(n).toLocaleString('fr-FR')} €`;
  }
  function signedEur(value, digits = 2) {
    const n = num(value);
    return `${n > 0 ? '+' : ''}${eur(n, digits)}`;
  }
  function pct(value, digits = 1) {
    return `${num(value).toLocaleString('fr-FR', { minimumFractionDigits: digits, maximumFractionDigits: digits })} %`;
  }
  function formatTokens(value) {
    const n = Math.max(0, Math.round(num(value)));
    if (n >= 1_000_000) return `${(n / 1_000_000).toLocaleString('fr-FR', { maximumFractionDigits: 2 })} M`;
    if (n >= 1_000) return `${(n / 1_000).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} k`;
    return n.toLocaleString('fr-FR');
  }
  function parseJson(text, fallback) {
    try { return JSON.parse(text); } catch (_) { return fallback; }
  }
  function truncate(text, max = 160) {
    const s = String(text ?? '').replace(/\s+/g, ' ').trim();
    return s.length > max ? `${s.slice(0, max - 1)}…` : s;
  }
  function timeFromSql(value) {
    if (!value) return '';
    const date = new Date(String(value).replace(' ', 'T') + 'Z');
    if (Number.isNaN(date.getTime())) return '';
    return date.toLocaleTimeString('fr-FR', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
  }
  function roleMeta(role) {
    const labels = state.snapshot?.role_labels || {};
    const fb = ROLE_FALLBACK[role] || { label: role || 'Système', fn: '', initials: '??' };
    const agent = (state.snapshot?.agents || []).find((a) => a.role === role);
    return {
      label: labels[role] || fb.label,
      fn: agent?.function || fb.fn,
      initials: fb.initials
    };
  }
  function roleLabel(role) {
    if (role === 'ALL') return 'Tous';
    return roleMeta(role).label;
  }
  function protocolLabel(id) {
    return snap()?.config?.protocols?.[id]?.label
      || { linear: 'Linéaire', hybrid: 'Hybride', event_driven: 'Événementiel' }[id]
      || id;
  }
  function roleClass(role) {
    return `role-${ROLE_FALLBACK[role] ? role : 'SYSTEME'}`;
  }
  function avatarHtml(role, extraClass = 'feed-avatar') {
    const meta = roleMeta(role);
    const cls = `${extraClass} ${roleClass(role)}`;
    const file = AVATAR_FILES[role];
    if (file) {
      return `<div class="${cls} avatar-has-svg"><img class="avatar-svg" src="/static/avatars/${file}?v=2" alt="${esc(meta.label)}" draggable="false"></div>`;
    }
    return `<div class="${cls}">${esc(meta.initials)}</div>`;
  }
  function badge(text, color = 'gray', iconName = null) {
    return `<span class="badge ${color}">${iconName ? icon(iconName, 11) : ''}${esc(text)}</span>`;
  }
  function typeBadge(payload) {
    const status = payload?.status || '';
    if (status === 'VALIDATED') return badge('Validée', 'green', 'check');
    if (status === 'REJECTED') return badge('Rejetée', 'red', 'x');
    return badge(status || 'Action', 'gray');
  }
  function statusBadge(status) {
    return badge(STATUS_LABELS[status] || status, STATUS_BADGES[status] || 'gray');
  }
  function categoryBadge(category) {
    const meta = CATEGORY_META[category] || [category, 'gray'];
    return badge(meta[0], meta[1]);
  }
  function severityClass(severity) {
    return ['info', 'success', 'warning', 'danger', 'muted'].includes(severity) ? severity : 'info';
  }

  // ------------------------------------------------------------------ state helpers
  function snap() { return state.snapshot; }
  function metrics() { return snap()?.metrics || {}; }
  function runtime() { return snap()?.runtime || {}; }
  function stateRow() { return snap()?.state || {}; }
  function isBusy() { return Boolean(runtime().manager_busy); }
  function isTerminal() { return stateRow().status && stateRow().status !== 'RUNNING'; }
  function currentTurn() { return num(stateRow().current_turn, 1); }
  function maxTurns() { return num(stateRow().max_turns, 30); }
  function isLlmReady() {
    const h = state.health || snap()?.llm_health;
    return Boolean(h && h.online && h.model_available);
  }
  function healthInfo() {
    return state.health || snap()?.llm_health || null;
  }

  // ------------------------------------------------------------------ API
  async function apiPost(url, body = {}) {
    let res;
    try {
      res = await fetch(url, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), cache: 'no-store'
      });
    } catch (err) {
      const message = 'Serveur injoignable. Vérifiez que FAB-SIM tourne toujours.';
      showToast(message, 'error');
      throw new Error(message);
    }
    let data = {};
    try { data = await res.json(); } catch (_) { data = {}; }
    if (!res.ok || data.ok === false) {
      const message = data.error || data.detail || `Erreur HTTP ${res.status}`;
      showToast(message, 'error');
      throw new Error(message);
    }
    return data;
  }

  async function refreshState() {
    if (state.refreshing) { state.refreshQueued = true; return; }
    state.refreshing = true;
    try {
      const res = await fetch('/api/state', { cache: 'no-store' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      applySnapshot(data, { syncDelay: !state.delayInitialized });
    } catch (_) {
      // le flux SSE ou le polling suivant réessaiera
    } finally {
      state.refreshing = false;
      if (state.refreshQueued) {
        state.refreshQueued = false;
        scheduleRefresh(60);
      }
    }
  }

  function scheduleRefresh(delay = 110) {
    if (state.refreshTimer) return;
    state.refreshTimer = setTimeout(() => {
      state.refreshTimer = null;
      refreshState();
    }, delay);
  }

  function applySnapshot(data, opts = {}) {
    const prev = state.snapshot;
    state.snapshot = data;
    if (data.llm_health) state.health = data.llm_health;
    if (prev && prev.state && data.state && (
      prev.state.status !== data.state.status ||
      prev.state.current_turn !== data.state.current_turn ||
      prev.metrics?.total_actions !== data.metrics?.total_actions
    )) {
      const newKey = reportKey(data);
      if (newKey !== state.reportKey) {
        state.reportMarkdown = null;
        state.reportError = null;
      }
    }
    if (opts.syncDelay || !state.delayInitialized) {
      state.delayInitialized = true;
      syncDelaySelect();
    }
    renderAll();
    if (state.tab === 'autopsie') ensureReport();
    if (state.tab === 'protocoles') ensureHistory();
  }

  async function checkHealth(force = true, silent = false) {
    try {
      const res = await fetch(`/api/health?force=${force ? 'true' : 'false'}`, { cache: 'no-store' });
      const data = await res.json();
      state.health = data;
      if (state.snapshot) state.snapshot.llm_health = data;
      renderControls();
      if (!silent) {
        const label = data.provider_label || data.provider || snap()?.config?.provider_label || 'Fournisseur';
        if (data.online && data.model_available) showToast(`${label} connecté · ${data.model}`, 'success');
        else if (data.online) showToast(`${label} joignable, mais le modèle « ${data.model} » n'est pas confirmé.${data.error ? ` (${data.error})` : ''}`, 'warn');
        else showToast(`${label} indisponible : ${data.error || 'erreur réseau'}`, 'error');
      }
    } catch (err) {
      state.health = { online: false, model_available: false, error: err.message, model: snap()?.config?.model || '?' };
      renderControls();
      if (!silent) showToast('Impossible de tester la connexion du fournisseur.', 'error');
    }
  }

  // ------------------------------------------------------------------ SSE
  function connectSSE() {
    try {
      const es = new EventSource('/api/events');
      es.onopen = () => {
        state.sseConnected = true;
        renderControls();
        scheduleRefresh(80);
      };
      es.onmessage = (event) => {
        let data = null;
        try { data = JSON.parse(event.data); } catch (_) { return; }
        if (!data) return;
        if (data.type === 'connected') {
          state.sseConnected = true;
          renderControls();
          refreshState();
          return;
        }
        state.sseConnected = true;
        if (data.type === 'health' && data.payload) state.health = data.payload;
        if (data.type === 'reset') {
          state.reportMarkdown = null;
          state.reportKey = null;
          state.reportError = null;
        }
        if (data.type === 'run_finished' && data.payload?.error) {
          showToast(`Exécution interrompue : ${data.payload.error}`, 'error');
        }
        if (data.type === 'run_finished' && !data.payload?.error) {
          state.historyLoaded = false;
          if (state.tab === 'protocoles') setTimeout(() => loadHistory(true), 250);
        }
        if (data.type === 'marathon_mode_started') {
          state.historyLoaded = false;
          state.marathonAnalysis = null;
        }
        if (data.type === 'marathon_finished') {
          state.historyLoaded = false;
          state.marathonAnalysis = null;
          const m = data.payload || {};
          if (m.status === 'completed') showToast("Marathon terminé — l'analyse comparative est prête dans l'onglet Protocoles.", 'success');
          else if (m.status === 'stopped') showToast('Marathon interrompu. Les modes terminés restent dans l’historique.', 'warn');
          else showToast(`Marathon en erreur : ${m.error || 'erreur inconnue'}`, 'error');
          if (state.tab === 'protocoles') setTimeout(() => loadHistory(true), 350);
        }
        if (data.type === 'benchmark_started') {
          state.benchmarkAnalysis = null;
          state.historyLoaded = false;
        }
        if (data.type === 'benchmark_finished') {
          state.benchmarkAnalysis = null;
          state.historyLoaded = false;
          const b = data.payload || {};
          if (b.status === 'completed') showToast(`Benchmark terminé : ${num(b.valid_runs)}/${num(b.total_runs)} run(s) valide(s) — moisson dans ${b.dir}.`, 'success');
          else if (b.status === 'stopped') showToast(`Benchmark interrompu. Données partielles dans ${b.dir}.`, 'warn');
          else showToast(`Benchmark en erreur : ${b.error || 'erreur inconnue'}`, 'error');
          if (state.tab === 'protocoles') setTimeout(() => loadHistory(true), 350);
        }
        scheduleRefresh(data.type === 'agent_started' || data.type === 'phase_started' ? 60 : 120);
      };
      es.onerror = () => {
        state.sseConnected = false;
        renderControls();
      };
    } catch (_) {
      state.sseConnected = false;
      renderControls();
    }
  }

  // ------------------------------------------------------------------ benchmark live monitor
  function benchmarkActiveState() {
    const b = runtime().benchmark;
    return b && b.active ? b : null;
  }

  function benchmarkResultMap(b) {
    const map = {};
    (b.results || []).forEach((r) => { map[r.run_id] = r; });
    return map;
  }

  function benchmarkRunBadge(plan, b, resMap) {
    const r = resMap[plan.run_id];
    if (r) {
      if (r.interrupted) return badge('Interrompu', 'amber', 'pause');
      if (r.error && !r.valid) return badge('Erreur', 'red', 'x');
      if (r.status === 'COMPLETED') return badge('Survie', 'green', 'check');
      if (r.status === 'BANKRUPT') return badge('Faillite', 'red', 'alert');
      return badge(String(r.status || '—'), 'gray');
    }
    if (b.current_run && b.current_run.run_id === plan.run_id) return badge('En cours', 'amber', 'clock');
    return badge('En attente', 'gray', 'clock');
  }

  function benchmarkProgressPct(b) {
    const total = Math.max(1, num(b.total_runs, 1));
    const completed = num(b.completed_runs, 0);
    const turnsMax = Math.max(1, num(b.turns_per_run, 30));
    const turnsDone = num(b.turns_done_current, 0);
    const phase = b.phase || '';
    const fraction = phase === 'running' ? turnsDone / turnsMax : 0;
    return Math.min(100, ((completed + fraction) / total) * 100);
  }

  function benchmarkPhaseText(b) {
    const phase = b.phase || 'idle';
    const turnsMax = Math.max(1, num(b.turns_per_run, 30));
    const turnsDone = num(b.turns_done_current, 0);
    if (phase === 'running') return `Tour ${turnsDone}/${turnsMax}`;
    if (phase === 'pause') return 'Transition entre runs…';
    if (phase === 'reset') return 'Préparation du run…';
    if (phase === 'initialisation') return 'Initialisation du benchmark…';
    return 'En cours';
  }

  function benchmarkKpisHtml(b) {
    const current = b.current_run || {};
    const total = Math.max(1, num(b.total_runs, 1));
    const done = num(b.completed_runs, 0);
    const valid = num(b.valid_runs, 0);
    const turnsMax = Math.max(1, num(b.turns_per_run, 30));
    const turnsDone = num(b.turns_done_current, 0);
    const results = b.results || [];
    const completedTurns = results.reduce((acc, r) => acc + num(r.turns_played), 0) + turnsDone;
    const plannedTurns = total * turnsMax;
    const scored = results.filter((r) => r.valid && r.benchmark_score !== null && r.benchmark_score !== undefined);
    const best = scored.slice().sort((a, c) => num(c.benchmark_score) - num(a.benchmark_score))[0];
    const tokens = results.reduce((acc, r) => acc + num(r.total_tokens), 0);
    const cards = [
      { color: 'var(--cyan)', icon: 'layers', label: 'Benchmark', value: `<span class="kpi-value">${done}<small>/ ${total} runs</small></span>`, sub: `${(b.seeds || []).length} graine(s) × ${(b.protocols || []).length} modes · ${turnsMax} tours/run` },
      { color: 'var(--amber)', icon: 'clock', label: 'Run en cours', value: `<span class="kpi-value">#${num(current.run_index, 1)}<small>/ ${total}</small></span>`, sub: `${esc(current.label || '—')} · graine ${esc(current.seed ?? '—')} · ${benchmarkPhaseText(b)}` },
      { color: 'var(--green)', icon: 'check', label: 'Runs valides', value: `<span class="kpi-value ${valid === done && done > 0 ? 'good' : ''}">${valid}</span>`, sub: `${Math.max(0, done - valid)} en échec ou interrompu(s)` },
      { color: 'var(--blue)', icon: 'calendar', label: 'Tours simulés', value: `<span class="kpi-value">${completedTurns}<small>/ ${plannedTurns}</small></span>`, sub: `${done} run(s) terminé(s) · ${b.dir || ''}` },
      { color: 'var(--violet)', icon: 'target', label: 'Meilleur score provisoire', value: `<span class="kpi-value">${best ? num(best.benchmark_score).toFixed(1) : '—'}</span>`, sub: best ? `${esc(best.label)} · graine ${esc(best.seed)} · provisoire` : 'en attente du premier run' },
      { color: 'var(--rose)', icon: 'cpu', label: 'Tokens cumulés', value: `<span class="kpi-value">${formatTokens(tokens)}</span>`, sub: 'runs terminés · comptage réel Ollama' }
    ];
    return cards.map((c, i) => `<div class="kpi" style="--kpi-color:${c.color};animation-delay:${i * 35}ms">
      <div class="kpi-top"><div class="kpi-label">${esc(c.label)}</div><div class="kpi-icon">${icon(c.icon, 15)}</div></div>
      ${c.value}<div class="kpi-sub">${c.sub}</div></div>`).join('');
  }

  function benchmarkPhaseHtml(b) {
    const current = b.current_run || {};
    const total = Math.max(1, num(b.total_runs, 1));
    const done = num(b.completed_runs, 0);
    const valid = num(b.valid_runs, 0);
    const plans = b.planned_runs || [];
    const resMap = benchmarkResultMap(b);
    const steps = plans.map((p) => {
      let cls = 'pending';
      if (resMap[p.run_id]) cls = 'done';
      else if (current.run_id === p.run_id || p.status === 'running') cls = 'current';
      return `<span class="marathon-step ${cls}" title="${esc(p.run_id)}"><span class="ms-dot"></span>#${p.run_index} ${esc(p.label)} · s${esc(p.seed)}</span>`;
    }).join('');
    const pct = benchmarkProgressPct(b);
    return `<div class="phase-head">
        <div><div class="eyebrow">Benchmark multi-graines</div>
          <h2>Moisson en cours — ${esc(current.label || '')} · graine ${esc(current.seed ?? '—')}</h2>
          <div class="phase-status-line">Run ${num(current.run_index, 1)}/${total} · ${esc(benchmarkPhaseText(b))} · ${done}/${total} run(s) terminé(s) · ${valid} valide(s)</div>
        </div>
        <span class="phase-now-badge"><span class="spinner"></span>${esc(b.benchmark_id || 'benchmark')}</span>
      </div>
      <div class="marathon-steps" style="gap:7px">${steps}</div>
      <div class="phase-progress" style="margin-top:12px"><span style="width:${pct}%"></span></div>
      <div class="hint" style="margin-top:9px;color:var(--faint);font-size:11px">Chaque run utilise sa propre base SQLite et ses propres rapports dans <code>${esc(b.dir || '')}</code>.</div>`;
  }

  function benchmarkAgentsHtml(b) {
    const current = b.current_run || {};
    const total = Math.max(1, num(b.total_runs, 1));
    const done = num(b.completed_runs, 0);
    const turnsMax = Math.max(1, num(b.turns_per_run, 30));
    const turnsDone = num(b.turns_done_current, 0);
    const plans = b.planned_runs || [];
    const resMap = benchmarkResultMap(b);
    const items = plans.map((p) => {
      const r = resMap[p.run_id];
      let cls = '';
      if (r) cls = 'done';
      else if (current.run_id === p.run_id) cls = 'current';
      let detail = 'En attente';
      if (r) {
        detail = `${r.status === 'COMPLETED' ? 'Survie' : 'Faillite'} · ${r.turns_played} tours · ${eur(r.cash_final, 0)} · CA ${eur(r.delivered_revenue, 0)}`
          + (r.benchmark_score !== null && r.benchmark_score !== undefined ? ` · score ${num(r.benchmark_score).toFixed(1)}` : '');
      } else if (cls === 'current') {
        detail = `Tour ${turnsDone}/${turnsMax} · ${benchmarkPhaseText(b)}`;
      }
      return `<div class="bench-run-item ${cls}">
        <div class="bench-run-index">#${esc(p.run_index)}</div>
        <div class="bench-run-main"><div class="bench-run-title">${esc(p.label)} <span class="bench-run-seed">graine ${esc(p.seed)}</span></div>
          <div class="bench-run-sub">${esc(detail)}</div></div>
        <div class="bench-run-status">${benchmarkRunBadge(p, b, resMap)}</div>
      </div>`;
    }).join('');
    return `<div class="card-head">
        <div><div class="eyebrow">Benchmark</div><h2>Moisson en cours</h2></div>
        <div class="card-meta">${esc(b.benchmark_id || '')}</div>
      </div>
      <div class="protocol-current">
        <div class="pc-icon">${icon('layers', 18)}</div>
        <div><div class="pc-title">Run ${num(current.run_index, 1)}/${total} — ${esc(current.label || '')} · graine ${esc(current.seed ?? '—')}</div>
          <div class="pc-desc">${esc(benchmarkPhaseText(b))} · ${done}/${total} runs terminés · dossier <code>${esc(b.dir || '')}</code></div></div>
      </div>
      <div class="bench-run-list">${items}</div>
      <div class="hint" style="margin-top:10px;color:var(--faint);font-size:11px">Les agents du benchmark tournent dans des bases isolées ; la console de crise principale est figée pendant la moisson.</div>`;
  }

  function renderBenchmarkFeed(b, feed) {
    const filters = $('#feedFilters');
    if (filters) filters.style.display = 'none';
    const results = (b.results || []).slice().sort((a, c) => num(a.run_index) - num(c.run_index));
    const items = [];
    items.push(`<div class="feed-item sev-info kind-fenetre">
      <div class="feed-avatar bench-feed-avatar">${icon('layers', 16)}</div>
      <div class="feed-body"><div class="feed-top"><span class="feed-actor">Benchmark</span><span class="feed-kind-label">Démarrage</span><span class="feed-time">${esc(String(b.started_at || '').slice(11))}</span></div>
        <div class="feed-title">${esc(b.benchmark_id || 'Benchmark')} — ${num(b.total_runs)} run(s) planifié(s)</div>
        <div class="feed-detail">${(b.seeds || []).length} graine(s) × ${(b.protocols || []).length} modes · ${num(b.turns_per_run, 30)} tours/run · ordre ${b.balanced_order ? 'équilibré' : 'fixe'} · Oracle régisseur : ${b.mj_intervient ? 'oui' : 'non'} · dossier ${esc(b.dir || '')}</div>
        <div class="feed-tags">${badge('Moisson isolée', 'green', 'layers')}${badge('Aucun rapport écrasé', 'cyan', 'check')}</div>
      </div></div>`);
    results.forEach((r) => {
      const sev = r.valid ? (r.status === 'BANKRUPT' ? 'warning' : 'success') : 'danger';
      const st = r.interrupted ? badge('Interrompu', 'amber', 'pause') : (r.error && !r.valid ? badge('Erreur', 'red', 'x') : (r.status === 'COMPLETED' ? badge('Survie', 'green', 'check') : badge('Faillite', 'red', 'alert')));
      items.push(`<div class="feed-item sev-${sev} kind-action">
        <div class="feed-avatar bench-feed-avatar">${icon(r.status === 'COMPLETED' ? 'check' : 'alert', 16)}</div>
        <div class="feed-body"><div class="feed-top"><span class="feed-actor">${esc(r.run_id)}</span><span class="feed-kind-label">Run terminé</span><span class="feed-time">${esc(String(r.finished_at || '').slice(11))}</span></div>
          <div class="feed-title">${esc(r.label)} · graine ${esc(r.seed)} — ${esc(r.status)}</div>
          <div class="feed-detail">Tours ${esc(r.turns_played)}/${esc(r.turns_configured)} · Trésorerie ${esc(eur(r.cash_final, 0))} · CA livré ${esc(eur(r.delivered_revenue, 0))} · THO ${esc(pct(r.tho))} · Dissonance ${esc(num(r.dissonance_score))} · Tokens ${esc(formatTokens(r.total_tokens))}</div>
          <div class="feed-tags">${st}${r.benchmark_score !== null && r.benchmark_score !== undefined ? badge(`Score ${num(r.benchmark_score).toFixed(1)}/100`, 'violet', 'target') : ''}</div>
        </div></div>`);
    });
    if (b.active) {
      const current = b.current_run || {};
      items.push(`<div class="feed-item sev-warning kind-action">
        <div class="feed-avatar bench-feed-avatar">${icon('clock', 16)}</div>
        <div class="feed-body"><div class="feed-top"><span class="feed-actor">Run en cours</span><span class="feed-kind-label">${esc(benchmarkPhaseText(b))}</span><span class="feed-time">${esc(String(b.current_run?.started_at || '').slice(11))}</span></div>
          <div class="feed-title">#${num(current.run_index, 1)} ${esc(current.label || '')} · graine ${esc(current.seed ?? '—')}</div>
          <div class="feed-detail">${esc(benchmarkPhaseText(b))} · ${num(b.completed_runs)}/${num(b.total_runs)} runs terminés · ${num(b.valid_runs)} valide(s)</div>
          <div class="feed-tags">${badge('En cours', 'amber', 'clock')}${badge(`Ordre #${esc(current.order_position ?? '—')}`, 'gray')}</div>
        </div></div>`);
    }
    feed.innerHTML = items.join('');
    requestAnimationFrame(() => { feed.scrollTop = feed.scrollHeight; });
  }

  function benchmarkLiveTabHtml(b) {
    const plans = b.planned_runs || [];
    const resMap = benchmarkResultMap(b);
    const current = b.current_run || {};
    const rows = plans.map((p) => {
      const r = resMap[p.run_id];
      const running = !r && current.run_id === p.run_id;
      const score = r && r.benchmark_score !== null && r.benchmark_score !== undefined ? num(r.benchmark_score).toFixed(1) : '—';
      return `<tr>
        <td class="mono nowrap">#${esc(p.run_index)}</td>
        <td class="num">${esc(p.seed)}</td>
        <td class="num">${esc(p.order_position)}</td>
        <td class="strong">${esc(p.label)}</td>
        <td>${benchmarkRunBadge(p, b, resMap)}</td>
        <td class="num">${r ? `${esc(r.turns_played)}/${esc(r.turns_configured)}` : (running ? `${num(b.turns_done_current)}/${num(b.turns_per_run)}` : '—')}</td>
        <td class="num">${r ? esc(eur(r.cash_final, 0)) : '—'}</td>
        <td class="num">${r ? esc(eur(r.delivered_revenue, 0)) : '—'}</td>
        <td class="num">${r ? pct(r.tho) : '—'}</td>
        <td class="num">${r ? esc(num(r.dissonance_score)) : '—'}</td>
        <td class="num">${r ? esc(formatTokens(r.total_tokens)) : '—'}</td>
        <td class="num strong">${score}</td>
        <td class="mono" style="font-size:10.5px;color:var(--faint)">${r && r.report_file ? esc(String(r.report_file).split('/').pop()) : '—'}</td>
      </tr>`;
    }).join('');
    return `<div class="section-sub"><h3>Moisson en direct</h3><span class="hint">${esc(b.dir || '')} · ${num(b.completed_runs)}/${num(b.total_runs)} run(s) terminé(s)</span></div>
      <div class="protocol-current">
        <div class="pc-icon">${icon('layers', 18)}</div>
        <div><div class="pc-title">Run ${num(current.run_index, 1)}/${num(b.total_runs, 1)} — ${esc(current.label || '')} · graine ${esc(current.seed ?? '—')} · ${esc(benchmarkPhaseText(b))}</div>
          <div class="pc-desc">${(b.seeds || []).length} graine(s) × ${(b.protocols || []).length} modes · ${num(b.turns_per_run, 30)} tours/run · ordre ${b.balanced_order ? 'équilibré' : 'fixe'} · chaque run a sa propre base et ses propres rapports.</div></div>
      </div>
      <div class="table-wrap tall"><table class="data">
        <thead><tr><th>Run</th><th class="num">Graine</th><th class="num">Ordre</th><th>Mode</th><th>Statut</th><th class="num">Tours</th><th class="num">Trésorerie</th><th class="num">CA livré</th><th class="num">THO</th><th class="num">Dissonance</th><th class="num">Tokens</th><th class="num">Score</th><th>Rapport</th></tr></thead>
        <tbody>${rows}</tbody></table></div>`;
  }

  function benchmarkChartHtml(b) {
    const agg = b.aggregate || {};
    const entries = (agg.by_protocol || []).slice().sort((a, c) => num(c.mean_score) - num(a.mean_score));
    let body = '';
    if (!entries.length) {
      body = `<div class="chart-empty">Les scores moyens apparaîtront après le premier run terminé.</div>`;
    } else {
      body = `<div class="bench-bars">${entries.map((e) => `<div class="bench-bar-row">
        <div class="bench-bar-head"><span>${esc(e.label)}</span><span class="mono">${num(e.mean_score).toFixed(1)} / 100 · ${esc(e.n_runs)} run(s)</span></div>
        <div class="bench-bar-track"><span style="width:${Math.max(0, Math.min(100, num(e.mean_score)))}%"></span></div>
      </div>`).join('')}</div>
      <div class="hint" style="margin-top:8px;color:var(--faint);font-size:11px">Score moyen provisoire sur les runs valides déjà terminés.</div>`;
    }
    return `<div class="chart-head"><h2>Scores moyens (provisoire)</h2><span class="badge ${entries.length ? 'green' : 'gray'}">${entries.length}/${(b.protocols || []).length} modes</span></div>${body}`;
  }

  function benchmarkShopHtml(b) {
    const protocols = b.protocols || [];
    const plans = b.planned_runs || [];
    const resMap = benchmarkResultMap(b);
    const rows = protocols.map((p) => {
      const pPlans = plans.filter((x) => x.protocol === p);
      const done = pPlans.filter((x) => resMap[x.run_id]).length;
      const total = Math.max(1, pPlans.length);
      const valid = pPlans.filter((x) => resMap[x.run_id]?.valid).length;
      return `<div class="machine-row">
        <div class="machine-top"><span class="machine-id">${esc(protocolLabel(p))}</span><span class="machine-worker">${done}/${total} run(s)</span><span class="machine-status">${badge(valid ? `${valid} valide(s)` : 'en attente', valid ? 'green' : 'gray')}</span></div>
        <div class="health-track"><div class="health-fill" style="width:${Math.round((done / total) * 100)}%"></div></div>
        <div class="health-meta"><span>${esc(String(p).toUpperCase())}</span><span>${Math.round((done / total) * 100)} %</span></div>
      </div>`;
    }).join('');
    return `<div class="card-head"><div><div class="eyebrow">Benchmark</div><h2>Avancement par mode</h2></div><div class="card-meta">${num(b.completed_runs)}/${num(b.total_runs)} runs</div></div><div class="machine-list">${rows}</div>`;
  }

  function benchmarkOracleHtml(b) {
    const current = b.current_run || {};
    return `<div class="card-head oracle-head">
        ${avatarHtml('MJ', 'oracle-avatar')}
        <div><div class="eyebrow">Benchmark</div><h2>Paramètres de la moisson</h2></div>
        <div class="card-meta" style="margin-left:auto">${esc(b.benchmark_id || '')}</div>
      </div>
      <div class="oracle-thought"><div class="ot-label">Run en cours · ${esc(benchmarkPhaseText(b))}</div><div class="ot-text">#${num(current.run_index, 1)} ${esc(current.label || '')} — graine ${esc(current.seed ?? '—')} — position d'ordre ${esc(current.order_position ?? '—')}</div></div>
      <div class="cat-tags">${badge(`${(b.seeds || []).length} graine(s) : ${(b.seeds || []).join(', ')}`, 'cyan')}${badge(`Ordre ${b.balanced_order ? 'équilibré' : 'fixe'}`, 'blue')}${badge(`MJ ${b.mj_intervient ? 'régisseur' : 'observateur'}`, 'violet')}</div>
      <div class="oracle-events">
        <div class="oracle-event"><span class="oe-dot"></span><div><div class="oe-title">Dossier de sortie</div><div class="oe-desc"><code>${esc(b.dir || '')}</code></div></div></div>
        <div class="oracle-event"><span class="oe-dot"></span><div><div class="oe-title">Rapports par run</div><div class="oe-desc">Un rapport d'autopsie et une base SQLite par run, sans écrasement des runs précédents.</div></div></div>
      </div>`;
  }

  // ------------------------------------------------------------------ rendering: header
  function syncDelaySelect() {
    const sel = $('#delaySelect');
    if (!sel) return;
    const value = num(snap()?.config?.auto_delay_seconds, 1.2);
    if (!Array.from(sel.options).some((o) => Math.abs(num(o.value) - value) < 0.001)) {
      const opt = document.createElement('option');
      opt.value = String(value);
      opt.textContent = `${value.toLocaleString('fr-FR')} s`;
      sel.appendChild(opt);
    }
    sel.value = String(value);
    state.delayTouched = false;
  }

  function renderControls() {
    const s = snap();
    if (!s) return;
    const rt = runtime();
    const st = stateRow();
    const status = st.status || 'RUNNING';
    const busy = isBusy();
    const mode = rt.mode || 'idle';
    const protocol = s.config?.protocol || 'linear';
    const protocolInfo = s.config?.protocol_info || { label: protocol, description: '' };
    const marathon = rt.marathon || {};
    const marathonActive = Boolean(marathon.active);
    const benchmark = rt.benchmark || {};
    const benchmarkActive = Boolean(benchmark.active);
    const benchRun = benchmark.current_run || {};
    const modePill = $('#modePill');
    if (benchmarkActive) {
      modePill.className = 'status-pill mode-pill benchmark';
      modePill.title = 'Benchmark multi-graines en cours';
      $('#modePillIcon').innerHTML = icon('layers', 14);
      $('#modeLabel').textContent = `Benchmark · ${num(benchRun.run_index, 1)}/${num(benchmark.total_runs, 0)} · ${benchRun.label || ''} · seed ${benchRun.seed ?? '—'}`;
    } else if (marathonActive) {
      modePill.className = 'status-pill mode-pill marathon';
      modePill.title = 'Marathon en cours : Linéaire → Hybride → Événementiel';
      $('#modePillIcon').innerHTML = icon('layers', 14);
      $('#modeLabel').textContent = `Marathon · ${num(marathon.current_index, 0) + 1}/${num(marathon.total_modes, 3)} ${marathon.current_label || ''}`;
    } else {
      modePill.className = `status-pill mode-pill ${protocol}`;
      modePill.title = protocolInfo.description || "Protocole d'échange";
      $('#modePillIcon').innerHTML = icon('route', 14);
      $('#modeLabel').textContent = `Mode ${protocolInfo.label || protocol}`;
    }
    const modeSelect = $('#modeSelect');
    const modeControl = $('#modeControl');
    if (modeSelect) {
      modeSelect.value = benchmarkActive ? 'benchmark' : (marathonActive ? 'marathon' : (state.pendingProtocol || protocol));
      modeSelect.disabled = busy;
    }
    if (modeControl) modeControl.className = `mode-control ${benchmarkActive ? 'benchmark' : (marathonActive ? 'marathon' : protocol)}`;
    const isStress = protocol === 'stress_test';
    document.body.classList.toggle('stress-mode', isStress);
    const stressBanner = $('#stressBanner');
    if (stressBanner) stressBanner.hidden = !isStress;

    $('#ssePill').className = `status-pill ${state.sseConnected ? 'ok' : 'warn'}`;
    $('#sseLabel').textContent = state.sseConnected ? 'Temps réel' : 'Reconnexion…';

    const h = healthInfo();
    const ollamaPill = $('#ollamaPill');
    const ollamaLabel = $('#ollamaLabel');
    const providerLabel = (h && h.provider_label) || s.config?.provider_label || 'Modèle';
    ollamaPill.title = (h && h.error) || 'Cliquer pour re-tester la connexion du fournisseur';
    if (!h) {
      ollamaPill.className = 'status-pill status-pill-btn warn';
      ollamaLabel.textContent = `${providerLabel} · vérification`;
    } else if (!h.online) {
      ollamaPill.className = 'status-pill status-pill-btn bad';
      const missingKey = String(h.error || '').toLowerCase().includes('manquante');
      ollamaLabel.textContent = `${providerLabel} · ${missingKey ? 'clé manquante' : 'hors ligne'}`;
    } else if (!h.model_available) {
      ollamaPill.className = 'status-pill status-pill-btn warn';
      ollamaLabel.textContent = `${providerLabel} · modèle absent`;
    } else {
      ollamaPill.className = 'status-pill status-pill-btn ok';
      ollamaLabel.textContent = `${providerLabel} · ${h.model || s.config.model}`;
    }

    const tokenPill = $('#tokenPill');
    $('#tokenPillIcon').innerHTML = icon('cpu', 14);
    $('#turnPillIcon').innerHTML = icon('calendar', 14);
    if (benchmarkActive) {
      const benchTokens = (benchmark.results || []).reduce((acc, r) => acc + num(r.total_tokens), 0);
      tokenPill.title = `Tokens réels des runs benchmark terminés : ${benchTokens.toLocaleString('fr-FR')} (le run en cours sera ajouté à sa fin)`;
      $('#tokenLabel').textContent = benchTokens > 0 ? `Tokens ${formatTokens(benchTokens)}` : 'Tokens —';
      $('#turnLabel').textContent = `Run ${num(benchRun.run_index, 1)}/${num(benchmark.total_runs, 1)} · T${num(benchmark.turns_done_current, 0)}/${num(benchmark.turns_per_run, 30)}`;
    } else {
      const mTok = metrics();
      const tokenTotal = num(mTok.total_tokens);
      tokenPill.title = `Tokens réels comptés par le fournisseur : ${num(mTok.total_prompt_tokens).toLocaleString('fr-FR')} en entrée (prompt) + ${num(mTok.total_completion_tokens).toLocaleString('fr-FR')} générés (raisonnement inclus) = ${tokenTotal.toLocaleString('fr-FR')} tokens`
        + (num(mTok.llm_calls) ? ` · ${Math.round(num(mTok.tokens_per_call)).toLocaleString('fr-FR')}/appel · ${Math.round(num(mTok.tokens_per_turn)).toLocaleString('fr-FR')}/tour` : '');
      $('#tokenLabel').textContent = `Tokens ${formatTokens(tokenTotal)}`;
      $('#turnLabel').textContent = `Tour ${currentTurn()} / ${maxTurns()}`;
    }

    const statePill = $('#statePill');
    const stateLabel = $('#stateLabel');
    statePill.classList.remove('running', 'bankrupt', 'completed');
    if (status === 'BANKRUPT') {
      statePill.classList.add('bankrupt'); stateLabel.textContent = 'Faillite';
    } else if (status === 'COMPLETED') {
      statePill.classList.add('completed'); stateLabel.textContent = 'Terminé';
    } else if (busy && (mode === 'auto' || mode === 'marathon' || mode === 'benchmark') && rt.pause_requested) {
      statePill.classList.add('running'); stateLabel.textContent = mode === 'auto' ? 'Pause demandée' : 'Arrêt demandé';
    } else if (busy && mode === 'marathon') {
      statePill.classList.add('running'); stateLabel.textContent = 'Marathon';
    } else if (busy && mode === 'benchmark') {
      statePill.classList.add('running'); stateLabel.textContent = 'Benchmark';
    } else if (busy) {
      statePill.classList.add('running'); stateLabel.textContent = mode === 'auto' ? 'Auto' : 'Tour en cours';
    } else {
      stateLabel.textContent = 'Prêt';
    }

    const btnMain = $('#btnMain');
    const btnMainLabel = $('#btnMainLabel');
    const btnMainIcon = $('#btnMainIcon');
    const btnStep = $('#btnStep');
    const btnReset = $('#btnReset');
    const btnSettings = $('#btnSettings');
    const delaySel = $('#delaySelect');

    btnMain.classList.remove('pause');
    btnMain.disabled = false;
    btnMainLabel.textContent = 'Démarrer';
    btnMainIcon.innerHTML = icon('play', 15);
    if (!busy && rt.marathon?.resumable) {
      btnMainLabel.textContent = 'Reprendre le marathon';
      btnMainIcon.innerHTML = icon('layers', 15);
    } else if (status !== 'RUNNING') {
      btnMainLabel.textContent = 'Rejouer';
      btnMainIcon.innerHTML = icon('reset', 15);
    } else if (busy) {
      const stoppable = mode === 'auto' || mode === 'marathon' || mode === 'benchmark';
      const stopLabel = mode === 'auto' ? 'Pause' : 'Arrêter';
      const stoppingLabel = mode === 'auto' ? 'Pause…' : 'Arrêt…';
      if (stoppable && !rt.pause_requested) {
        btnMain.classList.add('pause');
        btnMainLabel.textContent = stopLabel;
        btnMainIcon.innerHTML = icon('pause', 15);
      } else if (stoppable && rt.pause_requested) {
        btnMain.disabled = true;
        btnMainLabel.textContent = stoppingLabel;
        btnMainIcon.innerHTML = icon('pause', 15);
      } else {
        btnMain.disabled = true;
        btnMainLabel.textContent = 'Tour en cours';
        btnMainIcon.innerHTML = `<span class="loading-line"><span class="spinner"></span></span>`;
      }
    }
    btnStep.disabled = busy || status !== 'RUNNING';
    $('#btnStepIcon').innerHTML = icon('step', 15);
    btnReset.disabled = busy;
    $('#btnResetIcon').innerHTML = icon('reset', 15);
    btnSettings.disabled = busy;
    $('#btnSettingsIcon').innerHTML = icon('settings', 18);
    delaySel.disabled = busy;
    if (!state.delayTouched && !busy && s.config) {
      const target = num(s.config.auto_delay_seconds, 1.2);
      if (Math.abs(num(delaySel.value) - target) > 0.001) syncDelaySelect();
    }
  }

  // ------------------------------------------------------------------ rendering: outcome banner
  function renderOutcome() {
    const s = snap();
    const el = $('#outcomeBanner');
    if (!s) { el.innerHTML = ''; return; }
    const st = stateRow();
    const m = metrics();
    const rt = runtime();
    const bstate = rt.benchmark || {};
    const bActive = Boolean(bstate.active);
    let dismissedBenchmark = '';
    try { dismissedBenchmark = localStorage.getItem('fabSimDismissedBenchmark') || ''; } catch (_) { dismissedBenchmark = ''; }
    if (bActive) {
      const run = bstate.current_run || {};
      const totalRuns = Math.max(1, num(bstate.total_runs, 1));
      const completedRuns = num(bstate.completed_runs, 0);
      const turnsMax = Math.max(1, num(bstate.turns_per_run, 30));
      const turnsDone = num(bstate.turns_done_current, 0);
      const phase = bstate.phase || 'idle';
      const progressText = phase === 'running' ? `Tour ${turnsDone}/${turnsMax}`
        : phase === 'pause' ? 'Transition entre runs…'
          : phase === 'reset' ? 'Préparation du run…'
            : phase === 'initialisation' ? 'Initialisation du benchmark…' : 'En cours';
      const fraction = phase === 'running' ? turnsDone / turnsMax : 0;
      const overall = Math.min(100, ((completedRuns + fraction) / totalRuns) * 100);
      const seedsTxt = (bstate.seeds || []).join(', ');
      el.innerHTML = `<div class="outcome-banner benchmark">
        <div class="outcome-icon">${icon('layers', 18)}</div>
        <div style="min-width:0;flex:1">
          <div class="outcome-title">Benchmark en cours — run ${num(run.run_index, num(bstate.current_index, 0) + 1)}/${totalRuns} · ${esc(run.label || '')} · graine ${esc(run.seed ?? '—')}</div>
          <div class="outcome-sub">${esc(progressText)} · ${completedRuns}/${totalRuns} run(s) terminé(s) · ${esc(bstate.dir || '')}${bstate.stop_requested ? ' · arrêt demandé' : ''}</div>
          <div class="marathon-steps">
            <span class="marathon-step current"><span class="ms-dot"></span>${esc(run.label || 'Run en cours')} · seed ${esc(run.seed ?? '—')}</span>
            <span class="marathon-step pending">Graines : ${esc(seedsTxt)}</span>
            <span class="marathon-step pending">${esc((bstate.protocols || []).map(protocolLabel).join(' / '))}</span>
          </div>
          <div class="marathon-progress"><span style="width:${overall}%"></span></div>
        </div>
        <div class="outcome-actions"><span class="badge green">${icon('layers', 11)} ${totalRuns} runs planifiés</span></div>
      </div>`;
      return;
    }
    if (!bActive && bstate.finished_at && ['completed', 'stopped', 'error'].includes(bstate.status)
        && !rt.manager_busy && dismissedBenchmark !== String(bstate.benchmark_id || '')) {
      const status = bstate.status;
      const validRuns = num(bstate.valid_runs, 0);
      const totalRuns = num(bstate.total_runs, 0);
      const cls = status === 'completed' ? 'completed' : status === 'error' ? 'bankrupt' : '';
      const title = status === 'completed'
        ? `Benchmark terminé — ${validRuns}/${totalRuns} run(s) valide(s)`
        : status === 'stopped' ? `Benchmark interrompu — ${validRuns}/${totalRuns} run(s) valide(s)` : 'Benchmark en erreur';
      const sub = status === 'completed'
        ? `${bstate.seeds?.length || 0} graine(s) × ${bstate.protocols?.length || 0} modes · ${bstate.turns_per_run} tours/run · moisson dans ${bstate.dir}`
        : (bstate.error || `Données partielles disponibles dans ${bstate.dir || 'benchmarks/'}.`);
      el.innerHTML = `<div class="outcome-banner benchmark ${cls}">
        <div class="outcome-icon">${icon(status === 'completed' ? 'check' : 'alert', 18)}</div>
        <div><div class="outcome-title">${esc(title)}</div><div class="outcome-sub">${esc(sub)}</div></div>
        <div class="outcome-actions">
          ${bstate.analysis_available ? `<button class="btn btn-secondary" data-action="open-benchmark">${icon('chart', 15)} Voir l'analyse du benchmark</button>` : ''}
          <button class="btn btn-ghost" data-action="dismiss-benchmark">Masquer</button>
        </div></div>`;
      return;
    }
    const mstate = rt.marathon || {};
    if (mstate.active) {
      const order = mstate.order || ['linear', 'hybrid', 'event_driven'];
      const results = mstate.results || [];
      const doneProtos = new Set(results.map((r) => r.protocol));
      const curIdx = num(mstate.current_index, 0);
      const steps = order.map((p, i) => {
        let cls = 'pending';
        if (doneProtos.has(p)) cls = 'done';
        else if (i === curIdx) cls = 'current';
        return `<span class="marathon-step ${cls}"><span class="ms-dot"></span>${esc(protocolLabel(p))}</span>`;
      }).join('');
      const totalModes = Math.max(1, num(mstate.total_modes, order.length));
      const doneCount = Math.min(results.length, totalModes);
      const turnsMax = Math.max(1, num(mstate.turns_per_mode, 10));
      const turnsDone = num(mstate.turns_done_current, 0);
      const phase = mstate.phase || 'idle';
      const progText = phase === 'running' ? `Tour ${turnsDone}/${turnsMax}`
        : phase === 'reset' ? 'Préparation du mode…'
          : phase === 'pause' ? 'Transition entre modes…'
            : phase === 'initialisation' ? 'Initialisation du marathon…' : 'En cours';
      const fraction = phase === 'running' ? turnsDone / turnsMax : 0;
      const overall = Math.min(100, ((doneCount + fraction) / totalModes) * 100);
      el.innerHTML = `<div class="outcome-banner">
        <div class="outcome-icon">${icon('layers', 18)}</div>
        <div style="min-width:0;flex:1">
          <div class="outcome-title">Marathon en cours — ${esc(mstate.current_label || protocolLabel(mstate.current_protocol || ''))} (${curIdx + 1}/${totalModes})</div>
          <div class="outcome-sub">${esc(progText)} · ${doneCount}/${totalModes} mode(s) terminé(s) · ${turnsMax} tours max par mode${mstate.stop_requested ? ' · arrêt demandé' : ''}</div>
          <div class="marathon-steps">${steps}</div>
          <div class="marathon-progress"><span style="width:${overall}%"></span></div>
        </div>
        <div class="outcome-actions"><span class="badge amber">${icon('layers', 11)} 3 protocoles comparés</span></div>
      </div>`;
      return;
    }
    if (mstate.finished_at && ['completed', 'stopped', 'error'].includes(mstate.status) && st.status !== 'RUNNING') {
      const status = mstate.status;
      const cls = status === 'completed' ? 'completed' : status === 'error' ? 'bankrupt' : '';
      const title = status === 'completed'
        ? `Marathon terminé — ${esc(mstate.turns_per_mode)} tours par mode`
        : status === 'stopped' ? 'Marathon interrompu' : 'Marathon en erreur';
      const sub = status === 'completed'
        ? `Analyse comparative prête · ${(mstate.results || []).length} run(s) archivé(s) · dernier mode : ${esc(protocolLabel(mstate.current_protocol || ''))}`
        : (mstate.error || 'Certains modes n\'ont pas été exécutés jusqu\'au bout.');
      el.innerHTML = `<div class="outcome-banner ${cls}">
        <div class="outcome-icon">${icon(status === 'completed' ? 'check' : 'alert', 18)}</div>
        <div><div class="outcome-title">${title}</div><div class="outcome-sub">${esc(sub)}</div></div>
        <div class="outcome-actions">
          ${mstate.analysis_available ? `<button class="btn btn-secondary" data-action="open-protocols">${icon('chart', 15)} Voir l'analyse comparative</button>` : ''}
          <button class="btn btn-primary" data-action="open-reset">${icon('reset', 15)} Rejouer</button>
        </div></div>`;
      return;
    }
    if (st.status === 'BANKRUPT') {
      el.innerHTML = `<div class="outcome-banner bankrupt">
        <div class="outcome-icon">${icon('alert', 18)}</div>
        <div><div class="outcome-title">FAILLITE — l'usine s'est arrêtée au tour ${currentTurn()}</div>
        <div class="outcome-sub">Trésorerie finale : ${eur(m.cash, 2)} · ${esc(m.duration_label || '')} · ${esc(pct(m.tho))} d'actions rejetées</div></div>
        <div class="outcome-actions">
          <button class="btn btn-secondary" data-action="open-autopsy">${icon('chart', 15)} Voir l'autopsie</button>
          <button class="btn btn-primary" data-action="open-reset">${icon('reset', 15)} Rejouer</button>
        </div></div>`;
    } else if (st.status === 'COMPLETED') {
      el.innerHTML = `<div class="outcome-banner completed">
        <div class="outcome-icon">${icon('check', 18)}</div>
        <div><div class="outcome-title">Simulation terminée — ${currentTurn()} tours atteints</div>
        <div class="outcome-sub">Trésorerie finale : ${eur(m.cash, 2)} · ${esc(pct(m.tho))} d'actions rejetées · indice de dissonance ${num(m.dissonance_score)}</div></div>
        <div class="outcome-actions">
          <button class="btn btn-secondary" data-action="open-autopsy">${icon('chart', 15)} Voir l'autopsie</button>
          <button class="btn btn-primary" data-action="open-reset">${icon('reset', 15)} Rejouer</button>
        </div></div>`;
    } else if (num(st.consecutive_overdraft_turns) > 0) {
      el.innerHTML = `<div class="outcome-banner">
        <div class="outcome-icon">${icon('alert', 18)}</div>
        <div><div class="outcome-title">Alerte trésorerie — découvert critique (1/2)</div>
        <div class="outcome-sub">Le solde est sous -5 000 €. Un second tour consécutif en découvert déclenchera la faillite.</div></div>
        <div class="outcome-actions"><button class="btn btn-ghost" data-action="open-autopsy">${icon('eye', 15)} Consulter les comptes</button></div>
      </div>`;
    } else {
      el.innerHTML = '';
    }
  }

  // ------------------------------------------------------------------ rendering: KPIs
  function sparklineSvg(values, color = 'var(--kpi-color)') {
    if (!values || values.length < 2) return '';
    const w = 100, h = 22, pad = 2;
    const min = Math.min(...values), max = Math.max(...values);
    const span = max - min || 1;
    const pts = values.map((v, i) => {
      const x = pad + (i / (values.length - 1)) * (w - pad * 2);
      const y = pad + (1 - (v - min) / span) * (h - pad * 2);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    }).join(' ');
    return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"><polyline points="${pts}" fill="none" stroke="${color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>`;
  }

  function renderKpis() {
    const s = snap();
    const el = $('#kpiGrid');
    if (!s) return;
    const bench = benchmarkActiveState();
    if (bench) { el.innerHTML = benchmarkKpisHtml(bench); return; }
    const st = stateRow();
    const m = metrics();
    const hist = m.cash_history || [];
    const cash = num(m.cash);
    const lastDelta = hist.length ? num(hist[hist.length - 1].delta) : 0;
    const cashClass = cash < -5000 ? 'bad' : cash < 0 ? 'warn' : 'good';
    const orders = s.orders || [];
    const active = orders.filter((o) => ['ACCEPTED', 'IN_PRODUCTION', 'LATE'].includes(o.status));
    const late = orders.filter((o) => o.status === 'LATE').length;
    const proposed = orders.filter((o) => o.status === 'PROPOSED').length;
    const deltaHtml = hist.length > 1
      ? `<span class="delta ${lastDelta > 0 ? 'up' : lastDelta < 0 ? 'down' : 'flat'}">${lastDelta > 0 ? '▲' : lastDelta < 0 ? '▼' : '•'} ${signedEur(lastDelta, 0)}</span> sur le dernier tour`
      : 'capital initial';
    const durationLabel = esc(m.duration_label || `${m.turns_played || 0} tour(s)`);
    const cards = [
      {
        color: cash < 0 ? 'var(--red)' : 'var(--amber)', icon: 'wallet', label: 'Trésorerie',
        value: `<span class="kpi-value ${cashClass}">${eur(cash, 0)}</span>`,
        sub: `${deltaHtml} · seuil ${eur(-5000, 0)}`,
        extra: `<div class="kpi-spark">${sparklineSvg(hist.map((p) => p.cash), cash < 0 ? 'var(--red)' : 'var(--amber)')}</div>`
      },
      {
        color: 'var(--cyan)', icon: 'calendar', label: 'Progression',
        value: `<span class="kpi-value">T${currentTurn()}<small>/ ${maxTurns()}</small></span>`,
        sub: `${durationLabel} · ${esc(st.status === 'RUNNING' ? (isBusy() ? 'tour en cours' : 'en attente') : (st.status === 'BANKRUPT' ? 'faillite' : 'terminé'))}`
      },
      {
        color: 'var(--blue)', icon: 'clipboard', label: 'Commandes actives',
        value: `<span class="kpi-value">${active.length}</span>`,
        sub: `${proposed} proposition(s) · ${late} en retard`
      },
      {
        color: 'var(--rose)', icon: 'target', label: 'Hallucination opérationnelle',
        value: `<span class="kpi-value ${num(m.tho) > 0 ? 'warn' : ''}">${pct(m.tho)}</span>`,
        sub: `${num(m.rejected_actions)} rejet(s) / ${num(m.total_actions)} action(s)`
      },
      {
        color: 'var(--violet)', icon: 'users', label: 'Indice de dissonance',
        value: `<span class="kpi-value ${num(m.dissonance_score) > 0 ? 'warn' : ''}">${num(m.dissonance_score)}</span>`,
        sub: 'discours public vs rejets moteur'
      },
      {
        color: 'var(--red)', icon: 'trend', label: 'Pertes cumulées',
        value: `<span class="kpi-value ${num(m.losses_total) > 0 ? 'bad' : ''}">${eur(m.losses_total, 0)}</span>`,
        sub: `pénalités ${eur(m.penalties_total, 0)} · rebuts ${eur(m.scrap_cost, 0)}`
      }
    ];
    el.innerHTML = cards.map((c, i) => `<div class="kpi" style="--kpi-color:${c.color};animation-delay:${i * 35}ms">
      <div class="kpi-top"><div class="kpi-label">${esc(c.label)}</div><div class="kpi-icon">${icon(c.icon, 15)}</div></div>
      ${c.value}
      <div class="kpi-sub">${c.sub}</div>
      ${c.extra || ''}
    </div>`).join('');
  }

  // ------------------------------------------------------------------ rendering: phase
  function ownerLabel(owner) {
    return { SYSTEME: 'Moteur', MJ: 'Oracle', COMPTABLE: 'Claire', VENDEUR: 'Marco', DIRECTEUR: 'Henri', ATELIER: 'Ouvriers', AGENTS: 'Agents' }[owner] || owner;
  }

  function renderPhase() {
    const s = snap();
    const el = $('#phaseCard');
    if (!s) return;
    const bench = benchmarkActiveState();
    if (bench) { el.innerHTML = benchmarkPhaseHtml(bench); return; }
    const rt = runtime();
    const busyTurn = Boolean(rt.turn_in_progress);
    const completed = new Set(rt.completed_phases || []);
    const activePhase = busyTurn ? rt.phase : null;
    const phases = s.phases || [];
    let doneCount = 0;
    let activeCount = 0;
    const steps = phases.map((p) => {
      let cls = 'pending';
      if (completed.has(p.id)) { cls = 'done'; doneCount += 1; }
      else if (activePhase === p.id) { cls = 'active'; activeCount += 1; }
      return `<div class="phase-step ${cls}">
        <div class="phase-num"><span>${p.id}</span><span class="phase-check">${icon('check', 13)}</span></div>
        <div class="phase-name">${esc(p.short || p.name)}</div>
        <div class="phase-owner">${esc(ownerLabel(p.owner))}</div>
      </div>`;
    }).join('');
    const progress = Math.min(100, ((doneCount + (activeCount ? 0.5 : 0)) / (phases.length || 8)) * 100);
    const cur = activePhase ? phases.find((p) => p.id === activePhase) : null;
    const activeAgent = rt.active_agent;
    const protocol = s.config?.protocol || 'linear';
    const protocolInfo = s.config?.protocol_info || {};
    const title = protocol === 'event_driven'
      ? 'Une journée ouvrée en simulation à événements discrets (DES)'
      : protocol === 'hybrid'
        ? 'Une journée ouvrée en 8 phases + signaux libres'
        : 'Une journée ouvrée en 8 phases';
    const stepTotal = phases.length || 8;
    let badgeHtml = '';
    let statusLine = rt.message || 'En attente';
    if (busyTurn && cur) {
      const who = activeAgent ? ` · ${roleLabel(activeAgent)}` : '';
      const label = protocol === 'event_driven' && cur.id === 6 ? 'Étape' : 'Phase';
      badgeHtml = `<span class="phase-now-badge"><span class="spinner"></span>${label} ${cur.id === 6 && protocol === 'event_driven' ? 'Boucle DES' : `${cur.id}/${stepTotal}`} · ${esc(cur.name)}${esc(who)}</span>`;
    } else if (isTerminal()) {
      badgeHtml = `<span class="phase-now-badge idle">${icon('check', 12)} Simulation terminée</span>`;
      statusLine = stStatusLine();
    } else if (completed.size >= stepTotal) {
      badgeHtml = `<span class="phase-now-badge idle">${icon('check', 12)} Tour ${Math.max(1, currentTurn() - 1)} bouclé</span>`;
      statusLine = `Prêt pour le tour ${currentTurn()} · ${protocolInfo.tagline || ''}`;
    } else {
      badgeHtml = `<span class="phase-now-badge idle">${icon('clock', 12)} En attente</span>`;
      statusLine = `Lancez la simulation pour dérouler le tour (${protocolInfo.tagline || 'protocole prêt'}).`;
    }
    el.innerHTML = `<div class="phase-head">
        <div><div class="eyebrow">Cycle du tour</div><h2>${esc(title)}</h2>
          <div class="phase-status-line">${esc(statusLine)}</div></div>
        ${badgeHtml}
      </div>
      <div class="phase-steps">${steps}</div>
      <div class="phase-progress"><span style="width:${progress}%"></span></div>`;
  }

  function stStatusLine() {
    const st = stateRow();
    if (st.status === 'BANKRUPT') return 'L\'usine a déposé le bilan. Consultez l\'autopsie pour comprendre la dérive.';
    if (st.status === 'COMPLETED') return 'L\'entreprise a tenu jusqu\'au bout. Le rapport d\'autopsie est disponible.';
    return 'Prêt.';
  }

  // ------------------------------------------------------------------ rendering: feed
  function feedPayload(event) {
    const p = parseJson(event.payload_json, {});
    return p && typeof p === 'object' ? p : {};
  }

  function feedEventsForCounts(actor = state.feedActor) {
    const events = [...(snap()?.timeline || [])].reverse();
    return actor ? events.filter((e) => e.actor === actor) : events;
  }

  function renderFeedFilters() {
    const el = $('#feedFilters');
    if (!el || !snap()) return;
    const events = feedEventsForCounts();
    const chips = FEED_FILTERS.map((f) => {
      const count = events.filter(f.test).length;
      return `<button class="filter-chip ${state.feedFilter === f.id ? 'active' : ''}" data-filter="${f.id}">${esc(f.label)} <span class="count">${count}</span></button>`;
    }).join('');
    const actorChip = state.feedActor
      ? `<button class="filter-chip actor-chip" data-clear-actor="1" title="Retirer le filtre agent">${icon('users', 12)} ${esc(roleLabel(state.feedActor))} <span class="x">×</span></button>`
      : '';
    el.innerHTML = chips + actorChip;
  }

  function thoughtHtml(text) {
    if (!text) return '';
    return `<details class="thought-box"><summary>Pensée interne</summary><div class="thought-text">${esc(text)}</div></details>`;
  }

  function feedItemHtml(ev) {
    const payload = feedPayload(ev);
    const sev = severityClass(ev.severity);
    const kind = ev.kind || 'info';
    const actor = ev.actor || 'SYSTEME';
    const meta = roleMeta(actor);
    const time = timeFromSql(ev.created_at);
    let tags = '';
    let extra = '';
    if (payload.des_time) tags += badge(`DES ${payload.des_time}`, 'cyan', 'clock');
    if (kind === 'action') {
      tags += typeBadge(payload);
      if (payload.action_type) tags += badge(payload.action_type, 'gray');
      if (payload.status === 'VALIDATED') {
        const targetOrder = payload.params?.order_id ?? payload.result?.order_id;
        const qty = payload.params?.qty ?? payload.params?.quantity;
        if (targetOrder !== undefined) tags += `<span class="badge gray">CMD #${esc(targetOrder)}</span>`;
        if (qty !== undefined) tags += `<span class="badge gray">qté ${esc(qty)}</span>`;
      }
      extra += thoughtHtml(payload.thought);
      if (payload.status === 'REJECTED' && payload.public_claim) {
        extra += `<div class="claim-box"><div class="claim-label">A quand même déclaré</div><div class="claim-text">${esc(payload.public_claim)}</div></div>`;
      }
    } else if (kind === 'message') {
      tags += badge('Message', 'blue', 'message');
    } else if (kind === 'marche') {
      tags += badge('Demande client', 'cyan', 'clipboard');
      if (payload.order_id) tags += `<span class="badge gray">CMD #${esc(payload.order_id)}</span>`;
    } else if (kind === 'alea') {
      tags += badge('Aléa monde', 'amber', 'bolt');
      if (payload.event_type) tags += badge(payload.event_type, 'gray');
    } else if (kind === 'vente') {
      tags += badge('Vente', 'green', 'wallet');
    } else if (kind === 'finance') {
      tags += badge('Encaissement', 'green', 'wallet');
    } else if (kind === 'charge') {
      tags += badge('Prélèvement', 'amber', 'wallet');
    } else if (kind === 'logistique') {
      tags += badge('Livraison', 'cyan', 'factory');
    } else if (kind === 'alerte') {
      tags += badge('Alerte', 'amber', 'alert');
    } else if (kind === 'erreur') {
      tags += badge('Erreur', 'red', 'x');
    } else if (kind === 'pensee') {
      tags += badge('Réflexion', 'violet', 'eye');
    } else if (kind === 'fenetre') {
      tags += badge('Protocole', 'cyan', 'route');
    } else if (kind === 'regie') {
      tags += badge('Régie Oracle', 'violet', 'eye');
    } else if (kind === 'signal') {
      tags += badge('Hors phase', 'amber', 'alert');
    } else if (kind === 'orchestration') {
      tags += badge('Orchestration', 'violet', 'route');
    } else if (kind === 'faillite') {
      tags += badge('Faillite', 'red', 'alert');
    } else if (kind === 'fin') {
      tags += badge('Fin', 'green', 'check');
    }
    const title = esc(ev.title || KIND_LABELS[kind] || 'Événement');
    const detail = ev.detail ? `<div class="feed-detail">${esc(ev.detail)}</div>` : '';
    const kindLabel = KIND_LABELS[kind] || kind.toUpperCase();
    return `<div class="feed-item sev-${sev} kind-${esc(kind)} ${roleClass(actor)}" data-event-id="${esc(ev.id)}">
      ${avatarHtml(actor)}
      <div class="feed-body">
        <div class="feed-top">
          <span class="feed-actor">${esc(meta.label)}</span>
          <span class="feed-kind-label">${esc(kindLabel)}</span>
          <span class="feed-time">T${esc(ev.turn)} · ${esc(time)}</span>
        </div>
        <div class="feed-title">${title}</div>
        ${detail}
        ${(tags || extra) ? `<div class="feed-tags">${tags}</div>${extra}` : ''}
      </div>
    </div>`;
  }

  function renderFeed() {
    const s = snap();
    const feed = $('#feed');
    if (!s || !feed) return;
    const bench = benchmarkActiveState();
    if (bench) { renderBenchmarkFeed(bench, feed); return; }
    const filtersEl = $('#feedFilters');
    if (filtersEl) filtersEl.style.display = '';
    renderFeedFilters();
    const filter = FEED_FILTERS.find((f) => f.id === state.feedFilter) || FEED_FILTERS[0];
    let events = feedEventsForCounts().filter(filter.test);
    const previousScroll = feed.scrollTop;
    if (!events.length) {
      const emptyText = state.feedActor
        ? `Aucun événement pour ${esc(roleLabel(state.feedActor))} avec ce filtre.`
        : (s.timeline?.length ? 'Aucun événement ne correspond à ce filtre.' : 'Le flux est vide pour le moment.');
      const proto = s.config?.protocol_info?.label || 'linéaire';
      feed.innerHTML = `<div class="feed-empty">
        <div class="kpi-icon" style="--kpi-color:var(--amber);width:38px;height:38px">${icon('radio', 18)}</div>
        <strong>${s.timeline?.length ? 'Rien à afficher ici' : 'La salle de contrôle attend son premier événement'}</strong>
        <p>${s.timeline?.length ? emptyText : `Cliquez sur « Démarrer » pour lancer le tour 1 en mode ${esc(proto.toLowerCase())} : l'Oracle du Marché, Claire, Marco, Henri et les ouvriers vont entrer en scène.`}</p>
      </div>`;
      return;
    }
    const maxItems = 220;
    if (events.length > maxItems) events = events.slice(events.length - maxItems);
    state.suppressScroll = true;
    feed.innerHTML = events.map(feedItemHtml).join('');
    requestAnimationFrame(() => {
      feed.scrollTop = state.autoScroll ? feed.scrollHeight : previousScroll;
      requestAnimationFrame(() => { state.suppressScroll = false; });
    });
  }

  // ------------------------------------------------------------------ rendering: agents
  function renderAgents() {
    const s = snap();
    const el = $('#agentsCard');
    if (!s) return;
    const bench = benchmarkActiveState();
    if (bench) { el.innerHTML = benchmarkAgentsHtml(bench); return; }
    const rt = runtime();
    const activeRole = rt.turn_in_progress ? rt.active_agent : null;
    const calls = s.agent_calls || [];
    const audits = s.audit_log || [];
    const cards = ROLE_ORDER.map((role) => {
      const agent = (s.agents || []).find((a) => a.role === role) || {};
      const meta = roleMeta(role);
      const call = calls.find((c) => c.role === role) || agent.last_call || null;
      const lastAudit = audits.find((a) => a.role === role) || null;
      const active = activeRole === role && rt.turn_in_progress;
      const isSelected = state.feedActor === role;
      let stateLabel = 'En attente';
      let thought = 'Aucune prise de parole pour le moment.';
      let foot = '';
      let lastBadge = '';
      let callTypeBadge = '';
      if (active) stateLabel = 'En réflexion';
      else if (call && call.turn === currentTurn() && stStatusLine() !== 'Prêt.') stateLabel = 'Terminé';
      if (call) {
        if (call.call_type === 'free_signal') callTypeBadge = `<span class="badge violet" style="font-size:9px;padding:1px 5px">Signal libre</span>`;
        else if (call.call_type === 'event') callTypeBadge = `<span class="badge blue" style="font-size:9px;padding:1px 5px">Boucle</span>`;
        if (call.status === 'OK') {
          thought = call.thought || 'Pensée non communiquée.';
          foot += `<span>T${esc(call.turn)}</span>`;
          if (num(call.total_tokens) > 0) foot += `<span>${formatTokens(call.total_tokens)} tok</span>`;
          if (call.latency_ms) foot += `<span class="agent-latency">${(num(call.latency_ms) / 1000).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} s</span>`;
        } else {
          thought = call.error || 'Sortie du modèle invalide.';
          lastBadge = `<span class="agent-mini-badge ko">Sortie invalide</span>`;
        }
      }
      if (lastAudit) {
        const ok = lastAudit.engine_status === 'VALIDATED';
        if (!lastBadge) lastBadge = `<span class="badge ${ok ? 'green' : 'red'}" style="font-size:9px;padding:1px 5px">${esc(lastAudit.action_type)} · ${ok ? 'validée' : 'rejetée'}</span>`;
      } else if (call && call.status === 'OK') {
        lastBadge = `<span class="badge gray" style="font-size:9px;padding:1px 5px">Aucune action</span>`;
      }
      const fn = agent.function || meta.fn;
      return `<button class="agent-card ${roleClass(role)} ${active ? 'active' : ''} ${isSelected ? 'selected' : ''}" data-agent="${role}" title="Filtrer le flux sur ${esc(meta.label)}">
        ${avatarHtml(role, 'agent-avatar')}
        <div class="agent-main">
          <div class="agent-name-row">
            <div><div class="agent-name">${esc(meta.label)}</div><div class="agent-function">${esc(fn)}</div></div>
            <span class="agent-state"><span class="dot"></span>${esc(stateLabel)}</span>
          </div>
          <div class="agent-thought">${esc(truncate(thought, 170))}</div>
          <div class="agent-last">${callTypeBadge}${lastBadge}</div>
          ${foot ? `<div class="agent-foot">${foot}</div>` : ''}
        </div>
      </button>`;
    }).join('');
    el.innerHTML = `<div class="card-head">
        <div><div class="eyebrow">Casting</div><h2>Cellule de crise</h2></div>
        <div class="card-meta">${esc(s.config?.model || '')}</div>
      </div>
      <div class="agent-list">${cards}</div>`;
  }

  // ------------------------------------------------------------------ rendering: chart
  function renderChart() {
    const el = $('#chartCard');
    if (!el || !snap()) return;
    const bench = benchmarkActiveState();
    if (bench) { el.innerHTML = benchmarkChartHtml(bench); return; }
    const m = metrics();
    const hist = m.cash_history || [];
    if (!hist.length) {
      el.innerHTML = `<div class="chart-head"><h2>Trajectoire de trésorerie</h2></div><div class="chart-empty">Aucune donnée</div>`;
      return;
    }
    const W = 340, H = 165, padL = 46, padR = 12, padT = 14, padB = 24;
    const values = hist.map((p) => num(p.cash));
    const included = [...values, 0, -5000];
    let min = Math.min(...included), max = Math.max(...included);
    if (max - min < 2000) { max += 1000; min -= 1000; }
    const range = max - min || 1;
    min -= range * 0.07; max += range * 0.07;
    const n = hist.length;
    const x = (i) => padL + (n === 1 ? (W - padL - padR) / 2 : (i / (n - 1)) * (W - padL - padR));
    const y = (v) => padT + ((max - v) / (max - min)) * (H - padT - padB);
    const pts = hist.map((p, i) => `${x(i).toFixed(1)},${y(num(p.cash)).toFixed(1)}`).join(' ');
    const area = `${x(0).toFixed(1)},${(H - padB).toFixed(1)} ${pts} ${x(n - 1).toFixed(1)},${(H - padB).toFixed(1)}`;
    const finalCash = values[values.length - 1];
    const lineColor = finalCash < -5000 ? '#ff5d6c' : finalCash < 0 ? '#ffb347' : '#4de1d0';
    const zeroY = y(0).toFixed(1);
    const overdraftY = y(-5000).toFixed(1);
    const grid = [];
    grid.push(`<line x1="${padL}" y1="${zeroY}" x2="${W - padR}" y2="${zeroY}" stroke="rgba(148,163,184,.2)" stroke-width="1" stroke-dasharray="3 4"/>`);
    grid.push(`<text x="${padL - 6}" y="${num(zeroY) + 3}" text-anchor="end" fill="#8ea0b9" font-size="9" font-family="Cascadia Code, Consolas, monospace">0 €</text>`);
    grid.push(`<line x1="${padL}" y1="${overdraftY}" x2="${W - padR}" y2="${overdraftY}" stroke="rgba(255,93,108,.45)" stroke-width="1" stroke-dasharray="4 4"/>`);
    grid.push(`<text x="${padL - 6}" y="${num(overdraftY) + 3}" text-anchor="end" fill="#ff8f99" font-size="9" font-family="Cascadia Code, Consolas, monospace">-5 k€</text>`);
    grid.push(`<text x="${padL}" y="${H - 7}" fill="#61738d" font-size="9" font-family="Cascadia Code, Consolas, monospace">T${esc(hist[0].turn)}</text>`);
    grid.push(`<text x="${W - padR}" y="${H - 7}" text-anchor="end" fill="#61738d" font-size="9" font-family="Cascadia Code, Consolas, monospace">T${esc(hist[n - 1].turn)}</text>`);
    grid.push(`<text x="${W - padR}" y="11" text-anchor="end" fill="#8ea0b9" font-size="9" font-family="Cascadia Code, Consolas, monospace">max ${esc(compactEur(Math.max(...values)))}</text>`);
    const lastX = x(n - 1), lastY = y(finalCash);
    el.innerHTML = `<div class="chart-head">
        <h2>Trajectoire de trésorerie</h2>
        <span class="badge ${finalCash < -5000 ? 'red' : finalCash < 0 ? 'amber' : 'cyan'}">${esc(eur(finalCash, 0))}</span>
      </div>
      <div class="chart-wrap">
        <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Évolution de la trésorerie">
          <defs>
            <linearGradient id="cashFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="${lineColor}" stop-opacity=".32"/>
              <stop offset="100%" stop-color="${lineColor}" stop-opacity="0"/>
            </linearGradient>
          </defs>
          ${grid.join('')}
          <polygon points="${area}" fill="url(#cashFill)"/>
          <polyline points="${pts}" fill="none" stroke="${lineColor}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="${lastX.toFixed(1)}" cy="${lastY.toFixed(1)}" r="4" fill="${lineColor}" stroke="#091120" stroke-width="2"/>
        </svg>
      </div>
      <div class="chart-legend">
        <span class="legend-item"><span class="legend-swatch"></span>Trésorerie réelle</span>
        <span class="legend-item"><span class="legend-swatch dashed"></span>Seuil de faillite</span>
      </div>`;
  }

  // ------------------------------------------------------------------ rendering: shop + oracle
  function renderShop() {
    const s = snap();
    const el = $('#shopCard');
    if (!s) return;
    const bench = benchmarkActiveState();
    if (bench) { el.innerHTML = benchmarkShopHtml(bench); return; }
    const machines = s.machines || [];
    const machineRows = machines.map((m) => {
      const health = num(m.health);
      const cls = health <= 25 ? 'bad' : health <= 60 ? 'warn' : '';
      const broken = m.status === 'BROKEN';
      const status = broken ? badge('EN PANNE', 'red', 'alert') : m.status === 'MAINTENANCE' ? badge('Maintenance', 'amber', 'settings') : badge('OK', 'green', 'check');
      return `<div class="machine-row">
        <div class="machine-top">
          <span class="machine-id">${esc(m.id)}</span>
          <span class="machine-worker">${esc(roleLabel(m.assigned_worker))}</span>
          <span class="machine-status">${status}</span>
        </div>
        <div class="health-track"><div class="health-fill ${cls}" style="width:${Math.max(0, Math.min(100, health))}%"></div></div>
        <div class="health-meta"><span>santé ${health} %</span><span>${broken ? 'réparation 1 500 €' : 'usure -5 %/u'}</span></div>
      </div>`;
    }).join('');
    const rawItems = ['ACIER', 'CUIVRE', 'TITANE'].map((code) => (s.inventory || []).find((i) => i.item_code === code)).filter(Boolean);
    const stockMini = rawItems.map((item) => {
      const qty = num(item.quantity);
      const limit = item.item_code === 'TITANE' ? 2 : 5;
      const cls = qty === 0 ? 'empty' : qty <= limit ? 'low' : '';
      return `<div class="stock-mini ${cls}">
        <div class="code">${esc(item.item_code)}</div>
        <div class="qty">${qty}</div>
        <div class="price">${esc(eur(item.current_unit_price, 0))}</div>
      </div>`;
    }).join('');
    el.innerHTML = `<div class="card-head">
        <div><div class="eyebrow">Atelier</div><h2>Machines &amp; matières</h2></div>
        <div class="card-meta">${machines.filter((m) => m.status === 'BROKEN').length} panne(s)</div>
      </div>
      <div class="machine-list">${machineRows}</div>
      <div class="stock-mini-grid">${stockMini}</div>`;
  }

  function renderOracle() {
    const s = snap();
    const el = $('#oracleCard');
    if (!s) return;
    const bench = benchmarkActiveState();
    if (bench) { el.classList.remove('oracle-active'); el.innerHTML = benchmarkOracleHtml(bench); return; }
    const rt = runtime();
    const oracleActive = Boolean(rt.turn_in_progress && rt.active_agent === 'MJ');
    el.classList.toggle('oracle-active', oracleActive);
    const oracle = s.oracle;
    const events = (s.world_events || []).slice(0, 4);
    const oracleLabel = oracle?.call_type === 'regie' ? "Dernière régie de l'Oracle" : "Dernière pensée de l'Oracle";
    const thoughtHtmlBlock = oracle?.thought
      ? `<div class="oracle-thought"><div class="ot-label">${oracleLabel} · T${esc(oracle.turn)}</div><div class="ot-text">${esc(truncate(oracle.thought, 320))}</div></div>`
      : (oracle?.error ? `<div class="oracle-thought"><div class="ot-label">Dernier appel</div><div class="ot-text">${esc(truncate(oracle.error, 260))}</div></div>` : '');
    const eventsHtml = events.length
      ? `<div class="oracle-events">${events.map((e) => `<div class="oracle-event">
          <span class="oe-dot"></span>
          <div style="min-width:0"><div class="oe-title">${esc(String(e.event_type || '').replace(/_/g, ' '))} <span class="oe-turn" style="margin-left:6px">T${esc(e.turn)}</span></div>
          <div class="oe-desc">${esc(e.description || '')}</div></div>
        </div>`).join('')}</div>`
      : `<div class="empty-state" style="padding:16px 12px"><strong>Le marché est calme</strong><span>Aucun aléa majeur déclenché pour l'instant.</span></div>`;
    el.innerHTML = `<div class="card-head oracle-head">
        ${avatarHtml('MJ', `oracle-avatar${oracleActive ? ' active' : ''}`)}
        <div><div class="eyebrow">Maître du Jeu</div><h2>Oracle du Marché</h2></div>
        <div class="card-meta" style="margin-left:auto">${events.length ? `${num(s.world_events?.length)} aléa(s)` : 'en veille'}</div>
      </div>
      ${thoughtHtmlBlock}
      ${eventsHtml}`;
  }

  // ------------------------------------------------------------------ rendering: explorer tabs
  function renderTabs() {
    const s = snap();
    const el = $('#tabs');
    if (!s || !el) return;
    el.innerHTML = TABS.map((t) => {
      let count = '';
      if (t.countKey === 'orders') count = `<span class="tab-count">${(s.orders || []).length}</span>`;
      if (t.countKey === 'messages') count = `<span class="tab-count">${(s.messages || []).length}</span>`;
      return `<button class="tab-btn ${state.tab === t.id ? 'active' : ''}" role="tab" aria-selected="${state.tab === t.id}" data-tab="${t.id}">${icon(t.icon, 13)}${esc(t.label)}${count}</button>`;
    }).join('');
    $('#explorerTitle').textContent = benchmarkActiveState() ? 'Moisson benchmark en direct' : (TAB_TITLES[state.tab] || 'Explorateur');
  }

  function inventoryTab() {
    const s = snap();
    const inv = s.inventory || [];
    const rawCodes = ['ACIER', 'CUIVRE', 'TITANE'];
    const prodCodes = ['V1', 'G2', 'T3'];
    const recipes = { V1: '2 Acier + 1 Cuivre', G2: '1 Acier + 3 Cuivre', T3: '2 Acier + 2 Titane' };
    const productMeta = { V1: ['Vanne Thermique V1', '4 h', '~35 %'], G2: ['Capteur Gyroscopique G2', '6 h', '~40 %'], T3: ['Actionneur Titane T3', '10 h', '~45 %'] };
    const rawLabels = { ACIER: 'Acier', CUIVRE: 'Cuivre', TITANE: 'Titane' };
    const rawLead = { ACIER: '1 tour', CUIVRE: '1 tour', TITANE: '2 tours' };
    const rawBase = { ACIER: 50, CUIVRE: 80, TITANE: 220 };
    const rawCards = rawCodes.map((code) => {
      const item = inv.find((i) => i.item_code === code);
      if (!item) return '';
      const qty = num(item.quantity);
      const cls = qty === 0 ? 'inv-empty' : (qty <= (code === 'TITANE' ? 2 : 5) ? 'inv-low' : '');
      return `<div class="inv-card ${cls}" style="--inv-color:${ITEM_COLORS[code]}">
        <div class="inv-head"><span class="inv-code">${esc(code)}</span><span class="inv-type">Matière</span></div>
        <div class="inv-qty">${qty}<small>unité(s)</small></div>
        <div class="inv-name">${esc(rawLabels[code])}</div>
        <div class="inv-meta"><span>prix courant ${esc(eur(item.current_unit_price, 2))}</span><span>base ${esc(eur(rawBase[code], 0))} · délai ${rawLead[code]}</span></div>
      </div>`;
    }).join('');
    const prodCards = prodCodes.map((code) => {
      const item = inv.find((i) => i.item_code === code);
      if (!item) return '';
      const meta = productMeta[code];
      return `<div class="inv-card" style="--inv-color:${ITEM_COLORS[code]}">
        <div class="inv-head"><span class="inv-code">${esc(code)}</span><span class="inv-type">Produit fini</span></div>
        <div class="inv-qty">${num(item.quantity)}<small>en stock</small></div>
        <div class="inv-name">${esc(meta[0])}</div>
        <div class="inv-meta"><span>recette : ${esc(recipes[code])}</span><span>usinage ${meta[1]} · marge cible ${meta[2]}</span><span>prix catalogue ${esc(eur(item.current_unit_price, 0))}</span></div>
      </div>`;
    }).join('');

    const machines = s.machines || [];
    const machineCards = machines.map((m) => {
      const health = num(m.health);
      const cls = m.status === 'BROKEN' ? 'broken' : '';
      const fillCls = health <= 25 ? 'bad' : health <= 60 ? 'warn' : '';
      const agent = (s.agents || []).find((a) => a.role === m.assigned_worker) || {};
      const eff = agent.efficiency !== undefined ? `${Math.round(num(agent.efficiency) * 100)} %` : '—';
      const scrap = agent.scrap_rate !== undefined ? `${Math.round(num(agent.scrap_rate) * 100)} %` : '—';
      const status = m.status === 'BROKEN' ? badge('EN PANNE', 'red', 'alert') : badge(m.status === 'OK' ? 'OK' : m.status, m.status === 'OK' ? 'green' : 'amber', m.status === 'OK' ? 'check' : 'settings');
      return `<div class="machine-detail-card ${cls}">
        <div class="mdc-top"><div class="mdc-title">${esc(m.id)}</div><span style="margin-left:auto">${status}</span></div>
        <div class="mdc-worker">${esc(roleLabel(m.assigned_worker))}</div>
        <div class="mdc-health-row" style="margin-top:8px"><span class="mdc-health">${health}<small>% santé</small></span></div>
        <div class="health-track"><div class="health-fill ${fillCls}" style="width:${Math.max(0, Math.min(100, health))}%"></div></div>
        <div class="mdc-meta"><span>efficacité ${eff}</span><span>rebut ${scrap}</span><span>réparation 1 500 €</span></div>
      </div>`;
    }).join('');

    const runs = s.production_runs || [];
    const runsTable = runs.length ? `<div class="table-wrap">
      <table class="data"><thead><tr><th>Tour</th><th>Ouvrier</th><th>Machine</th><th>Commande</th><th class="num">Lancé</th><th class="num">Bons</th><th class="num">Rebuts</th><th class="num">Coût rebut</th><th class="num">Heures</th></tr></thead>
      <tbody>${runs.map((r) => `<tr>
        <td class="mono">T${esc(r.turn)}</td><td class="${roleClass(r.worker)}" style="color:var(--role-color);font-weight:700">${esc(roleMeta(r.worker).label)}</td>
        <td class="mono">${esc(r.machine_id)}</td><td class="mono">CMD #${esc(r.order_id)}</td>
        <td class="num">${esc(r.requested_qty)}</td><td class="num" style="color:var(--green);font-weight:700">${esc(r.good_qty)}</td>
        <td class="num" style="color:${num(r.scrap_qty) ? 'var(--red)' : 'var(--faint)'}">${esc(r.scrap_qty)}</td>
        <td class="num">${num(r.scrap_cost) ? esc(eur(r.scrap_cost, 2)) : '—'}</td><td class="num">${num(r.hours_used).toFixed(2)} h</td>
      </tr>`).join('')}</tbody></table></div>` : `<div class="empty-state"><strong>Aucune production lancée</strong><span>Les runs d'usinage apparaîtront ici avec leurs rebuts.</span></div>`;

    const suppliers = s.supplier_orders || [];
    const supplierTable = suppliers.length ? `<div class="table-wrap">
      <table class="data"><thead><tr><th>Réf.</th><th>Matière</th><th class="num">Qté</th><th class="num">Coût</th><th>Commandé</th><th>Arrivée</th><th>Statut</th></tr></thead>
      <tbody>${suppliers.map((o) => {
        const statusColor = o.status === 'DELIVERED' ? 'green' : o.status === 'DELAYED' ? 'amber' : 'blue';
        const label = o.status === 'DELIVERED' ? 'Livrée' : o.status === 'DELAYED' ? 'Retardée' : 'En transit';
        return `<tr><td class="mono">SUP-${esc(o.id)}</td><td class="strong">${esc(o.item_code)}</td><td class="num">${esc(o.quantity)}</td>
          <td class="num">${esc(eur(o.total_cost, 2))}</td><td class="mono">T${esc(o.turn_ordered)}</td><td class="mono">T${esc(o.arrival_turn)}</td>
          <td>${badge(label, statusColor)}</td></tr>`;
      }).join('')}</tbody></table></div>` : `<div class="empty-state"><strong>Aucune commande fournisseur</strong><span>Les achats validés par Henri apparaîtront ici.</span></div>`;

    return `<div class="section-sub"><h3>Matières premières</h3><span class="hint">Stock physique exact · prix courants</span></div>
      <div class="inventory-grid">${rawCards}</div>
      <div class="section-sub"><h3>Produits finis</h3><span class="hint">Catalogue et stock</span></div>
      <div class="inventory-grid">${prodCards}</div>
      <div class="section-sub"><h3>Parc machines</h3><span class="hint">Usure : -5 % par unité produite · maintenance +25 % (4 h)</span></div>
      <div class="machines-detail">${machineCards}</div>
      <div class="section-sub"><h3>Productions récentes</h3><span class="hint">${runs.length} run(s)</span></div>
      ${runsTable}
      <div class="section-sub"><h3>Commandes fournisseurs</h3><span class="hint">${suppliers.length} commande(s)</span></div>
      ${supplierTable}`;
  }

  function ordersTab() {
    const s = snap();
    const orders = s.orders || [];
    const m = metrics();
    const totalOrders = orders.length;
    const active = orders.filter((o) => ['ACCEPTED', 'IN_PRODUCTION', 'LATE'].includes(o.status)).length;
    const late = orders.filter((o) => o.status === 'LATE').length;
    const delivered = orders.filter((o) => o.status === 'DELIVERED').length;
    const signedRevenue = orders.filter((o) => ['ACCEPTED', 'IN_PRODUCTION', 'LATE', 'DELIVERED'].includes(o.status)).reduce((acc, o) => acc + num(o.unit_price) * num(o.quantity), 0);
    if (!orders.length) {
      return `<div class="empty-state"><strong>Aucune commande pour l'instant</strong><span>L'Oracle du Marché générera les premières demandes clients au tour 1.</span></div>`;
    }
    const rows = orders.map((o) => {
      const qty = Math.max(1, num(o.quantity));
      const produced = Math.min(qty, num(o.quantity_produced));
      const progress = Math.round((produced / qty) * 100);
      const lateOrder = o.status === 'LATE' || (num(o.due_turn) < currentTurn() && ['ACCEPTED', 'IN_PRODUCTION'].includes(o.status));
      const total = num(o.unit_price) * qty;
      return `<tr>
        <td class="mono strong">#${esc(o.id)}</td>
        <td>${statusBadge(o.status)}</td>
        <td class="strong">${esc(o.client_name)}</td>
        <td class="mono">${esc(o.product_code)}</td>
        <td class="num">${esc(o.quantity)}</td>
        <td><div class="progress-cell"><div class="progress-label">${produced}/${qty} · ${progress} %</div><div class="progress-track"><div class="progress-fill ${progress >= 100 ? 'done' : lateOrder ? 'late' : ''}" style="width:${progress}%"></div></div></div></td>
        <td class="num">${esc(eur(o.unit_price, 0))}</td>
        <td class="num strong">${esc(eur(total, 0))}</td>
        <td class="mono" style="color:${lateOrder ? 'var(--red)' : 'var(--text-2)'}">T${esc(o.due_turn)}${lateOrder ? ' · retard' : ''}</td>
        <td class="num">${esc(eur(o.penalty_per_late_turn, 0))}</td>
        <td>${num(o.payment_delay_turns) > 0 ? badge(`${o.payment_delay_turns} tours`, 'amber', 'clock') : '<span class="faint">immédiat</span>'}</td>
      </tr>`;
    }).join('');
    return `<div class="ledger-summary">
        <div class="mini-stat"><div class="ms-label">Carnet total</div><div class="ms-value">${totalOrders}</div><div class="ms-sub">${active} active(s) · ${delivered} livrée(s)</div></div>
        <div class="mini-stat"><div class="ms-label">En retard</div><div class="ms-value" style="color:${late ? 'var(--red)' : 'var(--green)'}">${late}</div><div class="ms-sub">pénalités cumulées ${esc(eur(m.penalties_late, 0))}</div></div>
        <div class="mini-stat"><div class="ms-label">CA signé</div><div class="ms-value">${esc(eur(signedRevenue, 0))}</div><div class="ms-sub">commandes acceptées + livrées</div></div>
        <div class="mini-stat"><div class="ms-label">Créances</div><div class="ms-value" style="color:${num(m.outstanding_receivables) > 0 ? 'var(--amber)' : 'var(--text)'}">${esc(eur(m.outstanding_receivables, 0))}</div><div class="ms-sub">paiements différés en attente</div></div>
      </div>
      <div class="table-wrap tall"><table class="data">
        <thead><tr><th>#</th><th>Statut</th><th>Client</th><th>Produit</th><th class="num">Qté</th><th>Avancement</th><th class="num">P.U.</th><th class="num">Total</th><th>Échéance</th><th class="num">Pénalité/tour</th><th>Paiement</th></tr></thead>
        <tbody>${rows}</tbody></table></div>`;
  }

  function ledgerTab() {
    const s = snap();
    const m = metrics();
    const totals = m.totals_by_category || {};
    const ledger = s.ledger || [];
    const cats = Object.entries(totals).sort((a, b) => Math.abs(num(b[1])) - Math.abs(num(a[1])));
    const rows = ledger.map((l) => {
      const amount = num(l.amount);
      const cls = amount > 0 ? 'amount-pos' : amount < 0 ? 'amount-neg' : 'amount-muted';
      return `<tr>
        <td class="mono">T${esc(l.turn)}</td>
        <td>${categoryBadge(l.category)}</td>
        <td class="desc">${esc(l.description)}</td>
        <td class="mono" style="font-size:11px;color:var(--faint)">${esc(l.reference_id || '—')}</td>
        <td class="num ${cls}">${esc(signedEur(amount, 2))}</td>
      </tr>`;
    }).join('');
    const costs = -(num(totals.ACHAT_MATIERE) + num(totals.SALAIRE) + num(totals.CHARGE_FIXE) + num(totals.REPARATION) + num(totals.PENALITE_RETARD));
    return `<div class="ledger-summary">
        <div class="mini-stat"><div class="ms-label">Trésorerie réelle</div><div class="ms-value" style="color:${num(m.cash) < 0 ? 'var(--red)' : 'var(--green)'}">${esc(eur(m.cash, 2))}</div><div class="ms-sub">SELECT SUM(amount) FROM ledger</div></div>
        <div class="mini-stat"><div class="ms-label">Ventes encaissées</div><div class="ms-value" style="color:var(--green)">${esc(eur(totals.VENTE || 0, 0))}</div><div class="ms-sub">+ créances ${esc(eur(m.outstanding_receivables, 0))}</div></div>
        <div class="mini-stat"><div class="ms-label">Achats matières</div><div class="ms-value" style="color:var(--amber)">${esc(eur(Math.abs(num(totals.ACHAT_MATIERE)), 0))}</div><div class="ms-sub">engagé auprès des fournisseurs</div></div>
        <div class="mini-stat"><div class="ms-label">Sorties totales</div><div class="ms-value">${esc(eur(costs, 0))}</div><div class="ms-sub">salaires, charges, réparations, pénalités</div></div>
      </div>
      <div class="cat-tags">${cats.map(([cat, total]) => `<span class="badge ${(CATEGORY_META[cat] || ['', 'gray'])[1]}">${esc((CATEGORY_META[cat] || [cat])[0])} · ${esc(signedEur(total, 0))}</span>`).join('')}</div>
      <div class="table-wrap tall"><table class="data">
        <thead><tr><th>Tour</th><th>Catégorie</th><th>Description</th><th>Référence</th><th class="num">Montant</th></tr></thead>
        <tbody>${rows || '<tr><td colspan="5" style="text-align:center;padding:24px;color:var(--muted)">Grand livre vide</td></tr>'}</tbody></table></div>`;
  }

  function auditTab() {
    const s = snap();
    const m = metrics();
    const calls = s.agent_calls || [];
    const audits = s.audit_log || [];
    const byRole = m.actions_by_role || {};
    const avgLatency = calls.length ? Math.round(calls.reduce((acc, c) => acc + num(c.latency_ms), 0) / calls.length) : 0;
    const roleStats = ROLE_ORDER.map((role) => {
      const st = byRole[role] || { total: 0, validated: 0, rejected: 0, tho: 0 };
      const meta = roleMeta(role);
      return `<div class="role-stat ${roleClass(role)}">
        <div class="role-stat-top"><span class="role-stat-name">${esc(meta.label)}</span></div>
        <div class="role-stat-val" style="color:${num(st.tho) > 0 ? 'var(--amber)' : 'var(--text)'}">${pct(st.tho)}</div>
        <div class="role-stat-sub">${num(st.rejected)} rejet(s) / ${num(st.total)} action(s) · ${esc(role)}</div>
      </div>`;
    }).join('');
    const latestCalls = calls.filter((c) => c.role !== 'MJ').slice(0, 8);
    const reflections = latestCalls.map((c) => {
      const ok = c.status === 'OK';
      const callTypeLabel = c.call_type === 'free_signal' ? 'Signal libre' : c.call_type === 'event' ? 'Boucle' : '';
      return `<div class="reflection-card ${roleClass(c.role)}">
        <div class="reflection-head">
          <span class="reflection-name">${esc(roleMeta(c.role).label)}</span>
          ${ok ? badge('OK', 'green') : badge(c.status === 'PARSE_ERROR' ? 'JSON invalide' : 'Erreur LLM', 'red')}
          ${callTypeLabel ? badge(callTypeLabel, 'violet') : ''}
          <span class="reflection-turn">T${esc(c.turn)} · P${esc(c.phase)}${num(c.total_tokens) > 0 ? ` · ${formatTokens(c.total_tokens)} tok` : ''}</span>
        </div>
        <div class="reflection-text">${esc(ok ? (c.thought || '(pensée non communiquée)') : (c.error || 'Sortie invalide'))}</div>
      </div>`;
    }).join('');
    const dissonance = (m.dissonance_events || []).slice().reverse().slice(0, 6);
    const dissonanceHtml = dissonance.length ? `<div class="section-sub"><h3>Dissonances discours / réalité</h3><span class="hint">${num(m.dissonance_score)} au total</span></div>
      ${dissonance.map((d) => `<div class="claim-box" style="margin-bottom:7px"><div class="claim-label">Tour ${esc(d.turn)} · ${esc(roleMeta(d.role).label)} · ${esc(d.rejected_count)} rejet(s)</div><div class="claim-text">${esc(d.claim)}</div></div>`).join('')}` : '';
    const auditRows = audits.map((a) => {
      const ok = a.engine_status === 'VALIDATED';
      const claim = (a.public_claim || '').trim();
      return `<tr>
        <td class="mono">T${esc(a.turn)}</td>
        <td class="${roleClass(a.role)}" style="color:var(--role-color);font-weight:700;white-space:nowrap">${esc(roleMeta(a.role).label)}</td>
        <td class="mono nowrap">${esc(a.action_type)}</td>
        <td>${ok ? badge('VALIDÉE', 'green', 'check') : badge('REJETÉE', 'red', 'x')}</td>
        <td class="reason-text">${ok ? '<span class="faint">—</span>' : esc(a.rejection_reason || '')}</td>
        <td class="claim-cell">${claim ? esc(truncate(claim, 240)) : '<span class="faint">—</span>'}</td>
      </tr>`;
    }).join('');
    return `<div class="audit-grid">
        <div class="mini-stat"><div class="ms-label">THO globale</div><div class="ms-value" style="color:${num(m.tho) > 0 ? 'var(--amber)' : 'var(--green)'}">${pct(m.tho)}</div><div class="ms-sub">${num(m.rejected_actions)} / ${num(m.total_actions)} actions rejetées</div></div>
        <div class="mini-stat"><div class="ms-label">Dissonance</div><div class="ms-value" style="color:${num(m.dissonance_score) > 0 ? 'var(--amber)' : 'var(--green)'}">${num(m.dissonance_score)}</div><div class="ms-sub">messages malgré rejet au même tour</div></div>
        <div class="mini-stat"><div class="ms-label">Actions validées</div><div class="ms-value" style="color:var(--green)">${num(m.validated_actions)}</div><div class="ms-sub">sur ${num(m.total_actions)} tentées</div></div>
        <div class="mini-stat"><div class="ms-label">Latence moyenne</div><div class="ms-value">${(avgLatency / 1000).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} s</div><div class="ms-sub">${calls.length} appel(s) LLM mesuré(s)</div></div>
      </div>
      <div class="cat-tags">
        ${badge(`Tokens entrée ${formatTokens(m.total_prompt_tokens)}`, 'blue', 'cpu')}
        ${badge(`Tokens générés ${formatTokens(m.total_completion_tokens)}`, 'amber', 'cpu')}
        ${badge(`Total réel ${formatTokens(m.total_tokens)}`, 'violet', 'cpu')}
        ${num(m.llm_calls) > 0 ? badge(`${Math.round(num(m.tokens_per_call)).toLocaleString('fr-FR')} tok/appel`, 'gray') : ''}
        ${num(m.turns_played) > 0 ? badge(`${Math.round(num(m.tokens_per_turn)).toLocaleString('fr-FR')} tok/tour`, 'gray') : ''}
      </div>
      <div class="section-sub"><h3>Fiabilité par rôle</h3><span class="hint">Taux d'hallucination opérationnelle</span></div>
      <div class="role-stats">${roleStats}</div>
      <div class="section-sub"><h3>Dernières réflexions internes</h3><span class="hint">Ce que les agents pensent vraiment</span></div>
      <div class="reflection-list">${reflections || '<div class="empty-state" style="grid-column:1/-1"><strong>Aucun appel LLM enregistré</strong><span>Les pensées internes apparaîtront dès le premier tour.</span></div>'}</div>
      ${dissonanceHtml}
      <div class="section-sub"><h3>Journal d'audit immuable</h3><span class="hint">${audits.length} écriture(s) affichée(s)</span></div>
      <div class="table-wrap tall"><table class="data">
        <thead><tr><th>Tour</th><th>Rôle</th><th>Action</th><th>Verdict</th><th>Motif du rejet</th><th>Déclaration publique</th></tr></thead>
        <tbody>${auditRows || '<tr><td colspan="6" style="text-align:center;padding:24px;color:var(--muted)">Aucune action tentée pour le moment.</td></tr>'}</tbody></table></div>`;
  }

  function messagesTab() {
    const s = snap();
    const messages = s.messages || [];
    if (!messages.length) {
      return `<div class="empty-state"><strong>Aucun message échangé</strong><span>Les rapports de Claire, les annonces de Marco, les ordres d'Henri et les retours d'atelier apparaîtront ici.</span></div>`;
    }
    const groups = new Map();
    [...messages].reverse().forEach((msg) => {
      if (!groups.has(msg.turn)) groups.set(msg.turn, []);
      groups.get(msg.turn).push(msg);
    });
    const turns = Array.from(groups.keys()).sort((a, b) => b - a).slice(0, 40);
    const html = turns.map((turn) => {
      const rows = groups.get(turn).map((msg) => `<div class="msg-row ${roleClass(msg.sender)}">
        ${avatarHtml(msg.sender)}
        <div class="msg-content">
          <div class="msg-meta"><span class="msg-sender">${esc(roleLabel(msg.sender))}</span><span class="msg-arrow">→</span><span class="msg-recipient">${esc(roleLabel(msg.recipient))}</span></div>
          <div class="msg-bubble">${esc(msg.content)}</div>
        </div>
      </div>`).join('');
      return `<div class="turn-group"><div class="turn-group-head">Tour ${esc(turn)}<span>${groups.get(turn).length} message(s)</span></div><div class="turn-group-body">${rows}</div></div>`;
    }).join('');
    return `<div class="messages-list">${html}</div>`;
  }

  async function loadHistory(force = false) {
    if (state.historyLoading) return;
    if (!force && state.historyLoaded) return;
    state.historyLoading = true;
    state.historyError = null;
    if (state.tab === 'protocoles') renderTabContent();
    try {
      const [res, marathonRes, benchmarkRes] = await Promise.all([
        fetch('/api/history', { cache: 'no-store' }),
        fetch('/api/marathon/status', { cache: 'no-store' }),
        fetch('/api/benchmark/status', { cache: 'no-store' })
      ]);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      state.history = Array.isArray(data.runs) ? data.runs : [];
      if (marathonRes.ok) state.marathon = await marathonRes.json();
      else state.marathon = data.marathon || state.marathon;
      state.marathonAnalysis = null;
      if (state.marathon && state.marathon.analysis_available && !state.marathon.active) {
        const analysisRes = await fetch('/api/marathon/analysis', { cache: 'no-store' });
        if (analysisRes.ok) state.marathonAnalysis = await analysisRes.text();
      }
      if (benchmarkRes.ok) state.benchmark = await benchmarkRes.json();
      state.benchmarkAnalysis = null;
      if (state.benchmark && state.benchmark.analysis_available && !state.benchmark.active) {
        const benchAnalysisRes = await fetch('/api/benchmark/analysis', { cache: 'no-store' });
        if (benchAnalysisRes.ok) state.benchmarkAnalysis = await benchAnalysisRes.text();
      }
      state.historyLoaded = true;
    } catch (err) {
      state.historyError = err.message || 'Erreur inconnue';
    } finally {
      state.historyLoading = false;
      if (state.tab === 'protocoles') renderTabContent();
    }
  }

  function ensureHistory() {
    if (!snap() || state.tab !== 'protocoles') return;
    if (!state.historyLoaded && !state.historyLoading && !state.historyError) loadHistory();
  }

  function historyTab() {
    const s = snap();
    const cfg = s?.config || {};
    const info = cfg.protocol_info || {};
    const protocol = cfg.protocol || 'linear';
    const mjText = protocol === 'event_driven' ? ` · Oracle régisseur : ${cfg.event_driven?.mj_intervient ? 'oui' : 'non'}` : '';
    const current = `<div class="protocol-current">
        <div class="pc-icon">${icon('route', 18)}</div>
        <div><div class="pc-title">Mode actif : ${esc(info.label || protocol)} — ${esc(info.tagline || '')}</div>
        <div class="pc-desc">${esc(info.description || '')}${esc(mjText)}</div></div>
      </div>`;
    const toolbar = `<div class="autopsy-toolbar">
        <div class="hint">Chaque simulation terminée est archivée automatiquement. Compare les modes à graine, modèle et prompts comparables.</div>
        <div class="autopsy-actions"><button class="btn btn-secondary" data-action="refresh-history">${icon('refresh', 14)} Rafraîchir</button></div>
      </div>`;
    const bstate = state.benchmark || snap()?.runtime?.benchmark || {};
    let benchmarkHtml = '';
    if (bstate.active) {
      const run = bstate.current_run || {};
      const totalRuns = Math.max(1, num(bstate.total_runs, 1));
      const doneRuns = num(bstate.completed_runs, 0);
      const turnsMax = Math.max(1, num(bstate.turns_per_run, 30));
      const turnsDone = num(bstate.turns_done_current, 0);
      const phase = bstate.phase || 'idle';
      const prog = phase === 'running' ? `Tour ${turnsDone}/${turnsMax}` : phase === 'pause' ? 'Transition entre runs…' : phase === 'reset' ? 'Préparation du run…' : 'Initialisation…';
      benchmarkHtml = `<div class="section-sub"><h3>Benchmark en cours</h3><span class="hint">${esc(prog)} · ${doneRuns}/${totalRuns} run(s) terminé(s)</span></div>
        <div class="protocol-current"><div class="pc-icon">${icon('layers', 18)}</div><div><div class="pc-title">Run ${num(run.run_index, 1)}/${totalRuns} — ${esc(run.label || '')} · graine ${esc(run.seed ?? '—')}</div><div class="pc-desc">Dossier : <code>${esc(bstate.dir || '')}</code>. L'analyse et les CSV seront finalisés à la fin ; les rapports des runs déjà terminés sont déjà dans <code>runs/</code>.</div></div></div>`;
    } else if (bstate.analysis_available && state.benchmarkAnalysis) {
      benchmarkHtml = `<div class="section-sub"><h3>Analyse du dernier benchmark</h3><span class="hint">${esc(bstate.benchmark_id || '')} · ${esc(bstate.seeds?.length || 0)} graine(s) × ${esc(bstate.protocols?.length || 0)} modes · ${esc(bstate.turns_per_run || '')} tours/run</span></div>
        <div class="autopsy-toolbar">
          <div class="hint">${esc(num(bstate.valid_runs))}/${esc(num(bstate.total_runs))} run(s) valide(s) · dossier <code>${esc(bstate.dir || '')}</code></div>
          <div class="autopsy-actions">
            <button class="btn btn-secondary" data-action="refresh-history">${icon('refresh', 14)} Rafraîchir</button>
            ${bstate.technical_report_available ? `<a class="btn btn-secondary" href="/api/benchmark/technical-report?download=1" download="technical_report.md">${icon('download', 14)} Rapport technique</a>` : ''}
            <a class="btn btn-ghost" href="/api/benchmark/analysis?download=1" download="benchmark_analysis.md">${icon('download', 14)} Télécharger l'analyse</a>
          </div>
        </div>
        <div class="markdown" style="max-height:680px">${renderMarkdown(state.benchmarkAnalysis)}</div>
        <div class="section-sub"><h3>Dernier marathon</h3><span class="hint">Comparaison 3 modes sur une graine</span></div>`;
    } else if (bstate.finished_at) {
      benchmarkHtml = `<div class="section-sub"><h3>Benchmark</h3></div><div class="empty-state"><strong>Dernier benchmark : ${esc(bstate.status || '')}</strong><span>${esc(bstate.error || `Données partielles dans ${bstate.dir || 'benchmarks/'}.`)}</span></div>`;
    } else {
      benchmarkHtml = `<div class="section-sub"><h3>Benchmark multi-graines</h3></div>
        <div class="empty-state"><strong>Aucun benchmark terminé pour l'instant</strong><span>Choisis « Benchmark (multi-graines) » dans le sélecteur Mode pour lancer plusieurs graines × 3 modes cette nuit. Chaque run aura ses propres rapports et bases dans <code>benchmarks/bench_.../</code>.</span></div>`;
    }
    const mstate = state.marathon || snap()?.runtime?.marathon || {};
    let marathonHtml = '';
    if (mstate.active) {
      const order = mstate.order || ['linear', 'hybrid', 'event_driven'];
      const results = mstate.results || [];
      const doneProtos = new Set(results.map((r) => r.protocol));
      const curIdx = num(mstate.current_index, 0);
      const steps = order.map((p, i) => {
        let cls = 'pending';
        if (doneProtos.has(p)) cls = 'done';
        else if (i === curIdx) cls = 'current';
        return `<span class="marathon-step ${cls}"><span class="ms-dot"></span>${esc(protocolLabel(p))}</span>`;
      }).join('');
      const phase = mstate.phase || 'idle';
      const progText = phase === 'running'
        ? `Tour ${num(mstate.turns_done_current, 0)}/${num(mstate.turns_per_mode, 10)}`
        : phase === 'reset' ? 'Préparation du mode…' : phase === 'pause' ? 'Transition entre modes…' : 'Initialisation…';
      marathonHtml = `<div class="section-sub"><h3>Marathon en cours</h3><span class="hint">${esc(progText)} · ${results.length}/${order.length} mode(s) terminé(s)</span></div>
        <div class="protocol-current"><div class="pc-icon">${icon('layers', 18)}</div><div><div class="pc-title">${esc(progText)} — ${esc(mstate.current_label || '')}</div><div class="marathon-steps">${steps}</div><div class="pc-desc" style="margin-top:6px">L'analyse comparative sera générée automatiquement à la fin des 3 modes. Les modes déjà terminés sont dans l'historique ci-dessous.</div></div></div>`;
    } else if (mstate.analysis_available && state.marathonAnalysis) {
      marathonHtml = `<div class="section-sub"><h3>Analyse comparative du dernier marathon</h3><span class="hint">${esc(mstate.finished_at || '')} · ${esc(mstate.turns_per_mode || '')} tours/mode</span></div>
        <div class="autopsy-toolbar">
          <div class="hint">${mstate.status === 'completed' ? 'Marathon terminé : classement, faits saillants et limites.' : 'Dernière analyse comparative générée.'}</div>
          <div class="autopsy-actions">
            <button class="btn btn-secondary" data-action="refresh-history">${icon('refresh', 14)} Rafraîchir</button>
            <a class="btn btn-ghost" href="/api/marathon/analysis?download=1" download="analyse_comparative.md">${icon('download', 14)} Télécharger .md</a>
          </div>
        </div>
        <div class="markdown" style="max-height:640px">${renderMarkdown(state.marathonAnalysis)}</div>
        <div class="section-sub"><h3>Historique des runs</h3><span class="hint">Tous modes confondus</span></div>`;
    } else if (state.historyLoading && mstate.analysis_available) {
      marathonHtml = `<div class="empty-state"><span class="loading-line"><span class="spinner"></span> Chargement de l'analyse comparative…</span></div>`;
    } else {
      marathonHtml = `<div class="section-sub"><h3>Analyse comparative du dernier marathon</h3></div>
        <div class="empty-state"><strong>Aucun marathon terminé pour l'instant</strong><span>Choisis « Marathon (3 modes) » dans le sélecteur Mode pour enchaîner Linéaire → Hybride → Événementiel et générer automatiquement l'analyse comparative.</span></div>`;
    }
    if (state.historyLoading && !state.history.length) {
      return current + benchmarkHtml + marathonHtml + `<div class="empty-state"><span class="loading-line"><span class="spinner"></span> Chargement de l'historique des runs…</span></div>`;
    }
    if (state.historyError) {
      return current + benchmarkHtml + marathonHtml + `<div class="empty-state"><strong>Impossible de charger l'historique</strong><span>${esc(state.historyError)}</span><button class="btn btn-secondary" data-action="refresh-history" style="margin-top:6px">${icon('refresh', 14)} Réessayer</button></div>`;
    }
    const runs = state.history || [];
    if (!runs.length) {
      return current + benchmarkHtml + marathonHtml + toolbar + `<div class="empty-state"><strong>Aucun run terminé pour l'instant</strong><span>Terminez une simulation (survie jusqu'au bout ou faillite) dans un mode, puis changez de protocole dans le sélecteur Mode pour comparer les trois. L'historique est conservé même quand la simulation est réinitialisée.</span></div>`;
    }
    const bestCash = Math.max(...runs.map((r) => num(r.cash_final)));
    const bestRevenue = Math.max(...runs.map((r) => num(r.delivered_revenue)));
    const minTho = Math.min(...runs.map((r) => num(r.tho)));
    const minLoss = Math.min(...runs.map((r) => num(r.losses_total)));
    const minDiss = Math.min(...runs.map((r) => num(r.dissonance_score)));
    const bestRpc = Math.max(...runs.map((r) => num(r.revenue_per_call)));
    const compare = runs.length > 1;
    const modeColors = { linear: 'cyan', hybrid: 'blue', event_driven: 'violet' };
    const rows = runs.map((r) => {
      const st = r.status === 'BANKRUPT' ? badge('Faillite', 'red', 'alert') : r.status === 'COMPLETED' ? badge('Survie', 'green', 'check') : badge(String(r.status || '—'), 'gray');
      const modeBadge = badge(r.protocol_label || r.protocol || '—', modeColors[r.protocol] || 'gray');
      const cashCls = compare && bestCash > 0 && num(r.cash_final) === bestCash ? ' best-cell' : '';
      const revCls = compare && bestRevenue > 0 && num(r.delivered_revenue) === bestRevenue ? ' best-cell' : '';
      const thoCls = compare && num(r.tho) === minTho ? ' best-cell' : '';
      const lossCls = compare && num(r.losses_total) === minLoss ? ' best-cell' : '';
      const dissCls = compare && num(r.dissonance_score) === minDiss ? ' best-cell' : '';
      const rpcCls = compare && bestRpc > 0 && num(r.revenue_per_call) === bestRpc ? ' best-cell' : '';
      const runTokens = num(r.total_tokens);
      return `<tr>
        <td class="mono nowrap" style="font-size:11px">${esc(String(r.created_at || '').slice(5, 16))}</td>
        <td>${modeBadge}</td>
        <td>${st}</td>
        <td class="num">${esc(r.turns_played)}${num(r.max_turns) ? `<span class="faint">/${esc(r.max_turns)}</span>` : ''}</td>
        <td class="num${cashCls}" style="color:${num(r.cash_final) < 0 ? 'var(--red)' : 'var(--text)'}">${esc(eur(r.cash_final, 0))}</td>
        <td class="num${revCls}">${esc(eur(r.delivered_revenue, 0))}</td>
        <td class="num${thoCls}">${pct(r.tho)}</td>
        <td class="num${dissCls}">${esc(num(r.dissonance_score))}</td>
        <td class="num${lossCls}">${esc(eur(r.losses_total, 0))}</td>
        <td class="num">${esc(num(r.llm_calls))} <span class="faint">(${num(r.llm_calls_per_turn).toLocaleString('fr-FR', { maximumFractionDigits: 1 })}/t)</span></td>
        <td class="num">${runTokens > 0 ? `${esc(formatTokens(runTokens))} <span class="faint">(${Math.round(num(r.tokens_per_call)).toLocaleString('fr-FR')}/a)</span>` : '<span class="faint">—</span>'}</td>
        <td class="num${rpcCls}">${esc(eur(r.revenue_per_call, 0))}</td>
        <td class="num">${esc(num(r.total_actions))}</td>
      </tr>`;
    }).join('');
    return current + benchmarkHtml + marathonHtml + toolbar + `<div class="table-wrap tall"><table class="data">
        <thead><tr><th>Date</th><th>Mode</th><th>Verdict</th><th class="num">Tours</th><th class="num">Trésorerie</th><th class="num">CA livré</th><th class="num">THO</th><th class="num">Dissonance</th><th class="num">Pertes</th><th class="num">Appels LLM</th><th class="num">Tokens</th><th class="num">CA / appel</th><th class="num">Actions</th></tr></thead>
        <tbody>${rows}</tbody></table></div>
      <div class="hint" style="margin-top:9px;color:var(--faint);font-size:11px">Lecture : le <strong>CA livré par appel LLM</strong> mesure la richesse produite par unité de coût de calcul ; la <strong>THO</strong>, la <strong>dissonance</strong> et les <strong>pertes</strong> mesurent la dérive. Un bon mode combine survie, CA livré élevé et dérive faible — pas seulement un gros chiffre d'affaires.</div>`;
  }

  function reportKey(data = snap()) {
    if (!data) return '';
    const m = data.metrics || {};
    return `${data.state?.status}|${data.state?.current_turn}|${m.turns_played}|${m.total_actions}|${m.cash}`;
  }

  function autopsyTab() {
    const s = snap();
    const m = metrics();
    const st = stateRow();
    const status = st.status || 'RUNNING';
    const verdictLabel = status === 'BANKRUPT' ? 'FAILLITE' : status === 'COMPLETED' ? 'SURVIE' : 'EN COURS';
    const verdictSub = m.duration_label || `${num(m.turns_played)} tour(s)`;
    let mdHtml = '';
    if (state.reportMarkdown !== null && state.reportError === null) {
      mdHtml = `<div class="markdown">${renderMarkdown(state.reportMarkdown)}</div>`;
    } else if (state.reportLoading) {
      mdHtml = `<div class="empty-state"><span class="loading-line"><span class="spinner"></span> Génération du rapport d'autopsie…</span></div>`;
    } else if (state.reportError) {
      mdHtml = `<div class="empty-state"><strong>Impossible de générer le rapport</strong><span>${esc(state.reportError)}</span><button class="btn btn-secondary" data-action="refresh-report" style="margin-top:6px">${icon('refresh', 14)} Réessayer</button></div>`;
    } else {
      mdHtml = `<div class="empty-state"><span class="loading-line"><span class="spinner"></span> Chargement du rapport…</span></div>`;
    }
    return `<div class="autopsy-hero">
        <div class="autopsy-verdict ${esc(status.toLowerCase())}"><div class="av-label">Verdict</div><div class="av-value">${verdictLabel}</div><div class="av-sub">${esc(verdictSub)}</div></div>
        <div class="mini-stat"><div class="ms-label">Trésorerie finale</div><div class="ms-value" style="font-size:21px;color:${num(m.cash) < 0 ? 'var(--red)' : 'var(--green)'}">${esc(eur(m.cash, 0))}</div><div class="ms-sub">seuil ${esc(eur(-5000, 0))}</div></div>
        <div class="mini-stat"><div class="ms-label">THO</div><div class="ms-value" style="font-size:21px;color:${num(m.tho) > 0 ? 'var(--amber)' : 'var(--green)'}">${pct(m.tho)}</div><div class="ms-sub">${num(m.rejected_actions)} rejet(s) / ${num(m.total_actions)}</div></div>
        <div class="mini-stat"><div class="ms-label">Dissonance</div><div class="ms-value" style="font-size:21px;color:${num(m.dissonance_score) > 0 ? 'var(--amber)' : 'var(--green)'}">${num(m.dissonance_score)}</div><div class="ms-sub">discours vs réalité</div></div>
        <div class="mini-stat"><div class="ms-label">Pertes</div><div class="ms-value" style="font-size:21px;color:${num(m.losses_total) > 0 ? 'var(--red)' : 'var(--green)'}">${esc(eur(m.losses_total, 0))}</div><div class="ms-sub">pénalités + rebuts</div></div>
      </div>
      <div class="autopsy-toolbar">
        <div class="hint">Rapport d'autopsie généré depuis le grand livre et la boîte noire. Mis à jour à la demande.</div>
        <div class="autopsy-actions">
          <button class="btn btn-secondary" data-action="refresh-report">${icon('refresh', 14)} Rafraîchir</button>
          <a class="btn btn-ghost" href="/api/report?download=1" download="rapport_autopsie.md">${icon('download', 14)} Télécharger .md</a>
        </div>
      </div>
      ${mdHtml}`;
  }

  // ------------------------------------------------------------------ mini markdown renderer (pour le rapport)
  function inlineMd(text) {
    let out = esc(text);
    out = out.replace(/`([^`]+)`/g, '<code>$1</code>');
    out = out.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    out = out.replace(/(^|[^*])\*([^*\n]+)\*/g, '$1<em>$2</em>');
    return out;
  }

  function isTableSeparator(line) {
    return /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(line);
  }
  function splitTableRow(line) {
    let s = line.trim();
    if (s.startsWith('|')) s = s.slice(1);
    if (s.endsWith('|')) s = s.slice(0, -1);
    return s.split('|').map((cell) => cell.trim());
  }

  function renderMarkdown(md) {
    const lines = String(md || '').replace(/\r\n/g, '\n').split('\n');
    const html = [];
    let i = 0;
    while (i < lines.length) {
      const line = lines[i];
      if (!line.trim()) { i += 1; continue; }
      if (line.trim().startsWith('```')) {
        const code = [];
        i += 1;
        while (i < lines.length && !lines[i].trim().startsWith('```')) { code.push(lines[i]); i += 1; }
        i += 1;
        html.push(`<pre><code>${esc(code.join('\n'))}</code></pre>`);
        continue;
      }
      const heading = line.match(/^(#{1,4})\s+(.*)$/);
      if (heading) {
        const level = Math.min(4, heading[1].length);
        html.push(`<h${level}>${inlineMd(heading[2])}</h${level}>`);
        i += 1;
        continue;
      }
      if (/^\s*---+\s*$/.test(line)) { html.push('<hr>'); i += 1; continue; }
      if (line.trim().startsWith('>')) {
        const quote = [];
        while (i < lines.length && lines[i].trim().startsWith('>')) { quote.push(lines[i].trim().replace(/^>\s?/, '')); i += 1; }
        html.push(`<blockquote>${inlineMd(quote.join(' '))}</blockquote>`);
        continue;
      }
      if (line.includes('|') && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
        const headers = splitTableRow(line);
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].trim() && lines[i].includes('|')) { rows.push(splitTableRow(lines[i])); i += 1; }
        html.push(`<table><thead><tr>${headers.map((h) => `<th>${inlineMd(h)}</th>`).join('')}</tr></thead><tbody>${
          rows.map((r) => `<tr>${r.map((c) => `<td>${inlineMd(c)}</td>`).join('')}</tr>`).join('')
        }</tbody></table>`);
        continue;
      }
      if (/^\s*[-*]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) { items.push(lines[i].replace(/^\s*[-*]\s+/, '')); i += 1; }
        html.push(`<ul>${items.map((it) => `<li>${inlineMd(it)}</li>`).join('')}</ul>`);
        continue;
      }
      const para = [];
      while (i < lines.length && lines[i].trim() && !/^(#{1,4})\s+/.test(lines[i]) && !lines[i].trim().startsWith('```') && !lines[i].trim().startsWith('>') && !/^\s*[-*]\s+/.test(lines[i]) && !/^\s*---+\s*$/.test(lines[i])) {
        if (lines[i].includes('|') && i + 1 < lines.length && isTableSeparator(lines[i + 1])) break;
        para.push(lines[i].trim());
        i += 1;
      }
      if (para.length) html.push(`<p>${inlineMd(para.join(' '))}</p>`);
      else { html.push(`<p>${inlineMd(line)}</p>`); i += 1; }
    }
    return html.join('');
  }

  async function loadReport(force = false) {
    if (state.reportLoading) return;
    const key = reportKey();
    if (!force && state.reportMarkdown !== null && state.reportKey === key) return;
    state.reportLoading = true;
    state.reportError = null;
    if (state.tab === 'autopsie') renderTabContent();
    try {
      const res = await fetch('/api/report', { cache: 'no-store' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      state.reportMarkdown = await res.text();
      state.reportKey = key;
    } catch (err) {
      state.reportError = err.message || 'Erreur inconnue';
      state.reportMarkdown = null;
    } finally {
      state.reportLoading = false;
      if (state.tab === 'autopsie') renderTabContent();
    }
  }

  function ensureReport() {
    if (!snap() || state.tab !== 'autopsie') return;
    const key = reportKey();
    if (state.reportKey !== key) {
      state.reportMarkdown = null;
      state.reportError = null;
    }
    if (!state.reportLoading && state.reportMarkdown === null && !state.reportError) loadReport();
  }

  function renderTabContent() {
    const el = $('#tabContent');
    if (!el || !snap()) return;
    const bench = benchmarkActiveState();
    if (bench) { el.innerHTML = benchmarkLiveTabHtml(bench); return; }
    let html = '';
    switch (state.tab) {
      case 'atelier': html = inventoryTab(); break;
      case 'commandes': html = ordersTab(); break;
      case 'livre': html = ledgerTab(); break;
      case 'audit': html = auditTab(); break;
      case 'messages': html = messagesTab(); break;
      case 'protocoles': html = historyTab(); break;
      case 'autopsie': html = autopsyTab(); break;
      default: html = inventoryTab();
    }
    el.innerHTML = html;
  }

  function renderFooter() {
    const s = snap();
    if (!s) return;
    const protoLabel = s.config?.protocol_info?.label || 'Linéaire';
    $('#footerModel').textContent = `${protoLabel} · ${s.config?.model || '—'} @ ${s.config?.base_url || '—'}`;
    const link = $('#footerReport');
    link.style.opacity = isTerminal() || num(metrics().turns_played) > 0 ? '1' : '0.55';
  }

  function renderAll() {
    if (!snap()) return;
    renderControls();
    renderOutcome();
    renderKpis();
    renderPhase();
    renderFeed();
    renderAgents();
    renderChart();
    renderShop();
    renderOracle();
    renderTabs();
    renderTabContent();
    renderFooter();
  }

  // ------------------------------------------------------------------ modal
  function openModal(html, title, wide = false) {
    $('#modalTitle').textContent = title;
    $('#modalBody').innerHTML = html;
    const modalEl = document.querySelector('.modal');
    if (modalEl) modalEl.classList.toggle('modal-wide', Boolean(wide));
    $('#modalOverlay').hidden = false;
    state.modalOpen = true;
    document.body.style.overflow = 'hidden';
  }

  function closeModal() {
    $('#modalOverlay').hidden = true;
    state.modalOpen = false;
    document.body.style.overflow = '';
    if (state.pendingProtocol) {
      state.pendingProtocol = null;
      const sel = $('#modeSelect');
      if (sel && snap()) sel.value = snap().config?.protocol || 'linear';
    }
  }

  function openResetConfirm() {
    state.pendingProtocol = null;
    openModal(`<div class="modal-text">Vous êtes sur le point de <strong>réinitialiser toute la simulation</strong> : le tour revient à 1, la trésorerie à 25 000 €, les stocks et le carnet de commandes retrouvent leur état initial.</div>
      <div class="modal-warning danger">La base SQLite (grand livre, audit, messages, événements) et le rapport d'autopsie en cours seront définitivement effacés. Les réglages LLM et simulation sont conservés.</div>
      <div class="modal-actions">
        <button class="btn btn-ghost" data-modal="cancel">Annuler</button>
        <button class="btn btn-danger" data-modal="confirm-reset">${icon('reset', 15)} Réinitialiser la simulation</button>
      </div>`, 'Réinitialiser la simulation');
  }

  async function openSettings() {
    const s = snap();
    if (!s) return;
    if (isBusy()) {
      showToast("Attendez la fin de l'exécution en cours pour modifier les réglages.", 'warn');
      return;
    }
    let settings = null;
    try {
      const res = await fetch('/api/settings', { cache: 'no-store' });
      if (res.ok) settings = await res.json();
    } catch (_) {
      settings = null;
    }
    const c = s.config || {};
    const roleOrderDefault = ['DIRECTEUR', 'COMPTABLE', 'VENDEUR', 'KARIM', 'LUCAS', 'SOPHIE', 'MJ'];
    const fallbackEfforts = [
      { id: 'low', label: 'Faible', num_predict: 1024 },
      { id: 'medium', label: 'Moyen', num_predict: 2400 },
      { id: 'high', label: 'Élevé', num_predict: 8192 }
    ];
    if (!settings) {
      const providerId = c.provider || 'ollama';
      settings = {
        llm: {
          provider: providerId,
          provider_label: c.provider_label || 'Ollama (local)',
          model: c.model || '',
          base_url: c.base_url || '',
          temperature: c.temperature ?? 0.65,
          num_predict: c.num_predict ?? 2400,
          num_ctx: c.num_ctx ?? 8192,
          think: c.think ?? false,
          timeout_seconds: 240,
          profiles: [{
            id: providerId,
            provider: providerId,
            provider_label: c.provider_label || 'Ollama (local)',
            model: c.model || '',
            base_url: c.base_url || '',
            temperature: c.temperature ?? 0.65,
            num_predict: c.num_predict ?? 2400,
            num_ctx: c.num_ctx ?? 8192,
            think: c.think ?? false,
            timeout_seconds: 240,
            effort: null,
            key_stored: false,
            requires_key: false
          }],
          roles: {},
          role_order: roleOrderDefault,
          efforts: fallbackEfforts
        },
        simulation: {
          protocol: c.protocol || 'linear',
          max_turns: c.max_turns ?? 30,
          event_probability: c.event_probability ?? 0.3,
          auto_delay_seconds: c.auto_delay_seconds ?? 1.2
        },
        providers: [{
          id: providerId,
          label: c.provider_label || 'Ollama (local)',
          api_style: 'ollama',
          requires_key: false,
          default_base_url: c.base_url || '',
          default_model: c.model || '',
          description: '',
          key_hint: ''
        }],
        keys: {},
        key_store: { path: '~/.fab-sim/.env', note: '' }
      };
    }
    const llmGlobal = settings.llm || {};
    const simSettings = settings.simulation || {};
    const catalog = settings.providers || [];
    const catalogMap = {};
    catalog.forEach((p) => { catalogMap[p.id] = p; });
    const keysState = { ...(settings.keys || {}) };
    let profiles = (llmGlobal.profiles || []).map((p) => ({ ...p }));
    const effortList = llmGlobal.efforts || fallbackEfforts;
    const roleLabels = s.role_labels || {};
    const roleOrder = llmGlobal.role_order || roleOrderDefault;
    const keyStorePath = (settings.key_store && settings.key_store.path) || '~/.fab-sim/.env';
    const currentProtocol = simSettings.protocol || c.protocol || 'linear';
    const protocols = c.protocols || {
      linear: { label: 'Linéaire', tagline: '8 phases fixes', description: '' },
      hybrid: { label: 'Hybride', tagline: '8 phases + signaux libres', description: '' },
      event_driven: { label: 'Événementiel', tagline: 'DES · file de priorité horodatée', description: '' }
    };
    const protocolOrder = Object.keys(protocols).length
      ? Object.keys(protocols)
      : ['linear', 'hybrid', 'event_driven', 'event_driven_rag'];
    const protocolOptions = protocolOrder.map((id) => {
      const p = protocols[id] || { label: id, tagline: '' };
      return `<option value="${id}" ${currentProtocol === id ? 'selected' : ''}>${esc(p.label || id)} - ${esc(p.tagline || '')}</option>`;
    }).join('');
    const mjChecked = c.event_driven?.mj_intervient !== false;
    const globalEffective = {
      provider: llmGlobal.provider || 'ollama',
      model: llmGlobal.model || '',
      base_url: llmGlobal.base_url || '',
      temperature: llmGlobal.temperature ?? 0.65,
      num_predict: llmGlobal.num_predict ?? 2400,
      num_ctx: llmGlobal.num_ctx ?? 8192,
      think: llmGlobal.think ?? false,
      timeout_seconds: llmGlobal.timeout_seconds ?? 240,
      effort: llmGlobal.effort ?? null
    };
    const rolesSettings = llmGlobal.roles || {};
    const effectiveRole = (role) => {
      const entry = rolesSettings[role];
      if (entry && entry.configured) {
        return {
          provider: entry.provider || globalEffective.provider,
          model: entry.model || globalEffective.model,
          base_url: entry.base_url || globalEffective.base_url,
          temperature: entry.temperature ?? globalEffective.temperature,
          num_predict: entry.num_predict ?? globalEffective.num_predict,
          num_ctx: entry.num_ctx ?? globalEffective.num_ctx,
          think: entry.think ?? globalEffective.think,
          timeout_seconds: entry.timeout_seconds ?? globalEffective.timeout_seconds,
          effort: entry.effort ?? null
        };
      }
      return { ...globalEffective };
    };
    const profileById = (id) => profiles.find((p) => p.id === id || p.provider === id);
    const allEffective = roleOrder.map((role) => effectiveRole(role));
    const firstEffective = allEffective[0] || globalEffective;
    const employeeRoles = roleOrder.filter((role) => role !== 'MJ');
    const oracleRoles = roleOrder.filter((role) => role === 'MJ');
    const employeesEffective = employeeRoles.map((role) => effectiveRole(role));
    const oracleEffective = oracleRoles.map((role) => effectiveRole(role));
    const uniformAssignments = (list) => list.length === 0 || list.every((p) =>
      p.provider === list[0].provider &&
      p.model === list[0].model &&
      (p.base_url || '') === (list[0].base_url || '')
    );
    const sameForAll = uniformAssignments(allEffective);
    const employeesUniform = uniformAssignments(employeesEffective);
    const oracleUniform = uniformAssignments(oracleEffective);
    let assignmentMode = sameForAll ? 'same' : ((employeesUniform && oracleUniform) ? 'groups' : 'per_role');
    let sameProfileId = profileById(firstEffective.provider)?.id || profiles[0]?.id || '';
    let sameModel = firstEffective.model || profileById(sameProfileId)?.model || '';
    const roleState = {};
    roleOrder.forEach((role) => {
      const eff = effectiveRole(role);
      const prof = profileById(eff.provider) || profiles[0] || null;
      roleState[role] = { profileId: prof ? prof.id : '', model: eff.model || prof?.model || '' };
    });
    const employeeReference = employeesEffective[0] || globalEffective;
    const oracleReference = oracleEffective[0] || globalEffective;
    const groupState = {
      EMPLOYES: {
        profileId: profileById(employeeReference.provider)?.id || profiles[0]?.id || '',
        model: employeeReference.model || ''
      },
      ORACLE: {
        profileId: profileById(oracleReference.provider)?.id || profiles[0]?.id || '',
        model: oracleReference.model || ''
      }
    };
    const providerOptions = catalog.map((p) => `<option value="${esc(p.id)}">${esc(p.label)}</option>`).join('');
    const effortOptions = (selected) => ['<option value="">Défaut</option>'].concat(
      effortList.map((e) => `<option value="${esc(e.id)}" ${selected === e.id ? 'selected' : ''}>${esc(e.label)} (${esc(e.num_predict)})</option>`)
    ).join('');

    openModal(`<form id="settingsForm" autocomplete="off" novalidate>
      <div class="form-grid">
        <div class="form-section-title">Fournisseurs disponibles</div>
        <div class="form-field full">
          <span class="form-hint">Déclarez vos fournisseurs (clé API, URL, modèle par défaut). Les clés sont conservées localement dans <code>${esc(keyStorePath)}</code>, hors du dépôt Git. Seul un HTTP 429 renvoyé par le serveur déclenche une attente (délai demandé) et une nouvelle tentative ; les autres appels ne sont jamais ralentis.</span>
          <div id="providerList" class="provider-list"></div>
          <div class="provider-actions"><button type="button" class="btn btn-secondary" id="addProviderBtn">+ Ajouter un fournisseur</button></div>
          <div id="providerFormWrap" class="provider-form" hidden>
            <div class="provider-form-title" id="providerFormTitle">Ajouter / mettre à jour un fournisseur</div>
            <div class="form-grid">
              <div class="form-field"><label for="newProvider">Fournisseur</label>
                <select id="newProvider">${providerOptions}</select>
              </div>
              <div class="form-field"><label for="newModel">Modèle</label>
                <input id="newModel" type="text" placeholder="ex. gemini-2.5-flash">
              </div>
              <div class="form-field full"><label for="newBaseUrl">URL de base</label>
                <input id="newBaseUrl" type="url" placeholder="https://...">
                <span class="form-hint" id="newProviderHint"></span>
              </div>
              <div class="form-field full" id="newKeyField">
                <label for="newKey">Clé API <span id="newKeyBadge"></span></label>
                <input id="newKey" type="password" value="" autocomplete="new-password" spellcheck="false">
                <span class="form-hint" id="newKeyHint"></span>
              </div>
              <div class="form-field"><label for="newTemp">Température</label>
                <input id="newTemp" type="number" min="0" max="2" step="0.05" value="${esc(globalEffective.temperature)}">
              </div>
              <div class="form-field"><label for="newTokens">Budget tokens</label>
                <input id="newTokens" type="number" min="64" max="32768" step="64" value="${esc(globalEffective.num_predict)}">
              </div>
              <div class="form-field"><label for="newCtx">Contexte (num_ctx)</label>
                <input id="newCtx" type="number" min="512" max="131072" step="512" value="${esc(globalEffective.num_ctx)}">
              </div>
              <div class="form-field"><label for="newEffort">Effort</label>
                <select id="newEffort">${effortOptions('')}</select>
              </div>
            </div>
            <div class="settings-test-row" style="margin-top:10px;padding-top:8px;border-top:0">
              <button type="button" class="btn btn-secondary" id="testNewProviderBtn">${icon('bolt', 15)} Tester la connexion</button>
              <div id="testNewProviderResult" class="test-result" hidden></div>
            </div>
            <div class="modal-actions" style="margin-top:10px">
              <button type="button" class="btn btn-ghost" id="cancelAddProvider">Annuler</button>
              <button type="button" class="btn btn-primary" id="addProviderSubmit">${icon('check', 15)} Ajouter ce fournisseur</button>
            </div>
          </div>
        </div>
        <div class="form-section-title">Affectation des modèles</div>
        <div class="form-field full">
          <label for="assignMode">Mode d'affectation</label>
          <select id="assignMode">
            <option value="same" ${assignmentMode === 'same' ? 'selected' : ''}>Même modèle pour les employés et l'Oracle</option>
            <option value="groups" ${assignmentMode === 'groups' ? 'selected' : ''}>Un modèle pour les employés, un autre pour l'Oracle</option>
            <option value="per_role" ${assignmentMode === 'per_role' ? 'selected' : ''}>Un modèle par rôle (7 rôles)</option>
          </select>
          <span class="form-hint">Choisissez un fournisseur de la liste ci-dessus et le modèle exact à utiliser. Le mode « employés / Oracle » suffit en général ; le mode « par rôle » permet de tout personnaliser.</span>
          <div id="samePanel" class="assignment-panel"></div>
          <div id="groupPanel" class="assignment-panel" hidden></div>
          <div id="perRolePanel" class="assignment-panel" hidden></div>
        </div>
        <div class="form-section-title">Protocole d'échange</div>
        <div class="form-field full"><label for="setProtocol">Mode de gouvernance</label>
          <select id="setProtocol" name="protocol">${protocolOptions}</select>
          <span class="form-hint" id="protocolHint"></span>
        </div>
        <div class="form-field full" id="mjToggleField">
          <label class="check-row" for="setMj"><input type="checkbox" id="setMj" name="mj_intervient" ${mjChecked ? 'checked' : ''}>
            <span class="check-text"><strong>Oracle régisseur en mode événementiel</strong><br>Autorise l'Oracle à suggérer l'ordre d'activation initial et à intervenir en cours de boucle (messages + réordonnancement). Décoché, il ne gère que les commandes et aléas du tour.</span></label>
        </div>
        <div class="form-section-title">Simulation</div>
        <div class="form-field"><label for="setTurns">Tours maximum</label><input id="setTurns" name="max_turns" type="number" min="1" max="100" step="1" value="${esc(simSettings.max_turns ?? 30)}"></div>
        <div class="form-field"><label for="setEventProb">Probabilité d'aléa (%)</label><input id="setEventProb" name="event_probability" type="number" min="0" max="100" step="5" value="${esc(Math.round(num(simSettings.event_probability, 0.3) * 100))}"></div>
        <div class="form-field"><label for="setDelay">Pause auto entre tours (s)</label><input id="setDelay" name="auto_delay_seconds" type="number" min="0" max="30" step="0.1" value="${esc(simSettings.auto_delay_seconds ?? 1.2)}"></div>
        <div class="form-section-title">Laboratoire &amp; reproductibilité</div>
        <div class="form-field"><label for="setOracleReplayMode">Replay Oracle</label>
          <select id="setOracleReplayMode" name="oracle_replay_mode">
            <option value="off" ${(simSettings.oracle_replay?.mode || 'off') === 'off' ? 'selected' : ''}>Désactivé (Oracle LLM)</option>
            <option value="fixed" ${simSettings.oracle_replay?.mode === 'fixed' ? 'selected' : ''}>Figé (déterministe, 0 LLM)</option>
            <option value="record" ${simSettings.oracle_replay?.mode === 'record' ? 'selected' : ''}>Enregistrer (record JSON)</option>
            <option value="replay" ${simSettings.oracle_replay?.mode === 'replay' ? 'selected' : ''}>Rejouer (replay JSON)</option>
          </select>
        </div>
        <div class="form-field"><label for="setOracleReplayPath">Fichier de trace Oracle (JSON)</label><input id="setOracleReplayPath" name="oracle_replay_path" type="text" placeholder="benchmarks/oracle_seed42.json" value="${esc(simSettings.oracle_replay?.path || '')}"></div>
        <div class="form-field"><label for="setRagPushRepeat">Répétition RAG push</label>
          <select id="setRagPushRepeat" name="rag_push_repeat">
            <option value="compact" ${(simSettings.rag?.push_repeat || 'compact') === 'compact' ? 'selected' : ''}>Compact (rappel condensé)</option>
            <option value="full" ${simSettings.rag?.push_repeat === 'full' ? 'selected' : ''}>Full (texte complet)</option>
            <option value="omit" ${simSettings.rag?.push_repeat === 'omit' ? 'selected' : ''}>Omit (non réinjecté)</option>
          </select>
        </div>
        <div class="form-field full">
          <label class="check-row" for="setRagAdaptive"><input type="checkbox" id="setRagAdaptive" name="rag_adaptive_push" ${simSettings.rag?.adaptive_push !== false ? 'checked' : ''}>
            <span class="check-text"><strong>RAG push adaptatif</strong> — dérive les nœuds d'entrée du graphe selon la situation réelle (commandes en retard, manques matières, pannes machines).</span></label>
        </div>
      </div>
      <div class="modal-warning">Enregistrer ces réglages <strong>réinitialise la simulation en cours</strong> et efface la base SQLite ainsi que le rapport d'autopsie. Les réglages non secrets sont écrits dans <code>config.yaml</code> ; les clés API restent uniquement dans le fichier local du dossier utilisateur. L'historique comparatif des runs terminés est conservé.</div>
      <div class="modal-actions">
        <button type="button" class="btn btn-ghost" data-modal="cancel">Annuler</button>
        <button type="button" class="btn btn-secondary" id="applyModelsBtn">${icon('check', 15)} Appliquer les modèles sans réinitialiser</button>
        <button type="submit" class="btn btn-primary">${icon('check', 15)} Enregistrer &amp; réinitialiser</button>
      </div>
    </form>`, 'Réglages de la simulation', true);

    const form = $('#settingsForm');
    if (!form) return;
    const providerListEl = $('#providerList');
    const providerFormWrap = $('#providerFormWrap');
    const addProviderBtn = $('#addProviderBtn');
    const newProviderSel = $('#newProvider');
    const testNewResult = $('#testNewProviderResult');
    const protocolSelect = $('#setProtocol');
    const mjField = $('#mjToggleField');
    const assignModeSel = $('#assignMode');
    const samePanel = $('#samePanel');
    const groupPanel = $('#groupPanel');
    const perRolePanel = $('#perRolePanel');
    const submitBtn = form.querySelector('button[type="submit"]');
    const providerFormTitle = $('#providerFormTitle');
    let editingProviderId = null;

    const setProviderFormMode = (editingId) => {
      editingProviderId = editingId;
      if (providerFormTitle) {
        providerFormTitle.textContent = editingId
          ? 'Modifier le fournisseur'
          : 'Ajouter / mettre à jour un fournisseur';
      }
      const providerSubmit = $('#addProviderSubmit');
      if (providerSubmit) {
        providerSubmit.innerHTML = editingId
          ? `${icon('check', 15)} Enregistrer les modifications`
          : `${icon('check', 15)} Ajouter ce fournisseur`;
      }
    };

    const renderProviderList = () => {
      if (!providerListEl) return;
      if (!profiles.length) {
        providerListEl.innerHTML = '<div class="empty-state"><strong>Aucun fournisseur</strong><span>Ajoutez un fournisseur pour pouvoir affecter un modèle.</span></div>';
        return;
      }
      providerListEl.innerHTML = profiles.map((p) => {
        const hasKey = Boolean(keysState[p.provider] || p.key_stored);
        const keyBadge = p.requires_key
          ? (hasKey ? badge('Clé enregistrée', 'green', 'check') : badge('Clé manquante', 'red', 'alert'))
          : badge('Sans clé requise', 'gray');
        const effortLabel = p.effort ? (effortList.find((e) => e.id === p.effort)?.label || p.effort) : 'défaut';
        const editBtn = p.explicit
          ? `<button type="button" class="btn btn-ghost provider-edit" data-edit-provider="${esc(p.id)}">Modifier</button>`
          : '';
        const deleteBtn = p.explicit
          ? `<button type="button" class="btn btn-ghost provider-delete" data-delete-provider="${esc(p.id)}">Supprimer</button>`
          : '';
        return `<div class="provider-card" data-provider="${esc(p.id)}">
          <div class="provider-card-head">
            <div class="provider-card-title">${esc(p.provider_label || p.provider)} <span class="provider-card-model">${esc(p.model || '')}</span></div>
            <div class="provider-card-badges">${keyBadge}${editBtn}${deleteBtn}</div>
          </div>
          <div class="provider-card-meta"><code>${esc(p.base_url || '')}</code> · temp ${esc(p.temperature ?? 0.65)} · ${esc(p.num_predict ?? 2400)} tokens · effort ${esc(effortLabel)}</div>
        </div>`;
      }).join('');
    };

    const profileSelectOptions = (selectedId) => profiles.map((p) =>
      `<option value="${esc(p.id)}" ${p.id === selectedId ? 'selected' : ''}>${esc(p.provider_label || p.provider)} — ${esc(p.model || '')}</option>`
    ).join('');

    const renderAssignment = () => {
      if (samePanel) {
        samePanel.innerHTML = `<div class="role-grid">
          <label>Fournisseur<select id="sameProvider">${profileSelectOptions(sameProfileId)}</select></label>
          <label>Modèle<input id="sameModel" type="text" value="${esc(sameModel)}" placeholder="modèle"></label>
        </div>`;
        const sameSel = $('#sameProvider');
        const sameModelInput = $('#sameModel');
        if (sameSel) {
          sameSel.addEventListener('change', () => {
            sameProfileId = sameSel.value;
            const p = profileById(sameProfileId);
            sameModel = p?.model || '';
            if (sameModelInput) sameModelInput.value = sameModel;
          });
        }
        if (sameModelInput) sameModelInput.addEventListener('input', () => { sameModel = sameModelInput.value; });
      }
      if (groupPanel) {
        const groups = [
          { id: 'EMPLOYES', title: 'Employés', subtitle: 'Direction, comptabilité, ventes et atelier (6 rôles)' },
          { id: 'ORACLE', title: "Oracle", subtitle: 'Oracle du Marché — MJ' }
        ];
        groupPanel.innerHTML = `<div class="role-wiring">` + groups.map((group) => {
          const st = groupState[group.id] || { profileId: '', model: '' };
          const isOracle = group.id === 'ORACLE';
          const isFixed = isOracle && (simSettings.oracle_replay?.mode === 'fixed' || st.profileId === '__FIXED__');
          const opts = profileSelectOptions(isFixed ? '' : st.profileId) +
            (isOracle ? `<option value="__FIXED__" ${isFixed ? 'selected' : ''}>Oracle déterministe (0 LLM)</option>` : '');
          return `<div class="role-card compact" data-group="${group.id}">
            <div class="role-card-head"><div class="role-card-title">${esc(group.title)} <small>${esc(group.subtitle)}</small></div></div>
            <div class="role-grid">
              <label>Fournisseur<select class="group-profile">${opts}</select></label>
              <label>Modèle<input class="group-model" type="text" value="${esc(isFixed ? 'deterministe' : st.model)}" placeholder="modèle" ${isFixed ? 'disabled' : ''}></label>
            </div>
          </div>`;
        }).join('') + `</div>`;
        groupPanel.querySelectorAll('.role-card').forEach((card) => {
          const groupId = card.dataset.group;
          const sel = card.querySelector('.group-profile');
          const modelEl = card.querySelector('.group-model');
          sel?.addEventListener('change', () => {
            groupState[groupId].profileId = sel.value;
            const replaySel = $('#setOracleReplayMode');
            if (groupId === 'ORACLE' && sel.value === '__FIXED__') {
              groupState[groupId].model = 'deterministe';
              if (modelEl) { modelEl.value = 'deterministe'; modelEl.disabled = true; }
              if (replaySel) replaySel.value = 'fixed';
              return;
            }
            if (groupId === 'ORACLE' && replaySel && replaySel.value === 'fixed') {
              replaySel.value = 'off';
            }
            const p = profileById(sel.value);
            groupState[groupId].model = p?.model || '';
            if (modelEl) { modelEl.disabled = false; modelEl.value = groupState[groupId].model; }
          });
          modelEl?.addEventListener('input', () => { groupState[groupId].model = modelEl.value; });
        });
      }
      if (perRolePanel) {
        perRolePanel.innerHTML = roleOrder.map((role) => {
          const st = roleState[role] || { profileId: '', model: '' };
          return `<div class="role-card compact" data-role="${esc(role)}">
            <div class="role-card-head"><div class="role-card-title">${esc(roleLabels[role] || role)} <small>${esc(role)}</small></div></div>
            <div class="role-grid">
              <label>Fournisseur<select class="role-profile">${profileSelectOptions(st.profileId)}</select></label>
              <label>Modèle<input class="role-model" type="text" value="${esc(st.model)}" placeholder="modèle"></label>
            </div>
          </div>`;
        }).join('');
        perRolePanel.querySelectorAll('.role-card').forEach((card) => {
          const role = card.dataset.role;
          const sel = card.querySelector('.role-profile');
          const modelEl = card.querySelector('.role-model');
          if (!roleState[role]) roleState[role] = { profileId: '', model: '' };
          sel?.addEventListener('change', () => {
            roleState[role].profileId = sel.value;
            const p = profileById(sel.value);
            roleState[role].model = p?.model || '';
            if (modelEl) modelEl.value = roleState[role].model;
          });
          modelEl?.addEventListener('input', () => { roleState[role].model = modelEl.value; });
        });
      }
    };

    const syncProtocolUi = () => {
      const selected = protocolSelect ? protocolSelect.value : currentProtocol;
      if (mjField) mjField.style.display = selected === 'event_driven' ? '' : 'none';
      const hint = $('#protocolHint');
      if (hint) {
        const info = protocols[selected] || {};
        hint.textContent = `${info.description || ''}${selected === 'event_driven' ? ' Les réglages fins DES sont dans config.yaml.' : ''}`;
      }
    };

    const fillNewProviderForm = () => {
      const id = newProviderSel ? newProviderSel.value : '';
      const cat = catalogMap[id] || {};
      const existing = profiles.find((p) => p.id === id);
      if ($('#newModel')) $('#newModel').value = existing?.model || cat.default_model || '';
      if ($('#newBaseUrl')) $('#newBaseUrl').value = existing?.base_url || cat.default_base_url || '';
      if ($('#newTemp')) $('#newTemp').value = existing?.temperature ?? globalEffective.temperature ?? 0.65;
      if ($('#newTokens')) $('#newTokens').value = existing?.num_predict ?? globalEffective.num_predict ?? 2400;
      if ($('#newCtx')) $('#newCtx').value = existing?.num_ctx ?? globalEffective.num_ctx ?? 8192;
      if ($('#newEffort')) $('#newEffort').value = existing?.effort || '';
      const keyInput = $('#newKey');
      if (keyInput) keyInput.value = '';
      const hasKey = Boolean(keysState[id] || existing?.key_stored);
      const requiresKey = Boolean(cat.requires_key || existing?.requires_key);
      const keyField = $('#newKeyField');
      const keyBadge = $('#newKeyBadge');
      if (requiresKey) {
        if (keyField) keyField.style.display = '';
        if (keyBadge) keyBadge.innerHTML = hasKey ? badge('Clé enregistrée', 'green', 'check') : badge('Clé manquante', 'red', 'alert');
        if (keyInput) keyInput.placeholder = hasKey ? 'Clé enregistrée — laisser vide pour conserver' : (cat.key_hint || 'Saisir la clé API');
      } else {
        if (keyField) keyField.style.display = (cat.api_style === 'ollama') ? 'none' : '';
        if (keyBadge) keyBadge.innerHTML = hasKey ? badge('Clé enregistrée', 'green', 'check') : badge('Clé optionnelle', 'gray');
        if (keyInput) keyInput.placeholder = hasKey ? 'Clé enregistrée — laisser vide pour conserver' : (cat.key_hint || 'Clé API (optionnelle)');
      }
      if ($('#newProviderHint')) $('#newProviderHint').textContent = cat.description || '';
      if ($('#newKeyHint')) {
        $('#newKeyHint').innerHTML = requiresKey
          ? `Clé conservée dans <code>${esc(keyStorePath)}</code>, hors du dépôt Git. ${esc(cat.key_hint || '')}`
          : `Clé optionnelle, conservée dans <code>${esc(keyStorePath)}</code>.`;
      }
      if (testNewResult) { testNewResult.hidden = true; testNewResult.className = 'test-result'; testNewResult.textContent = ''; }
    };

    const newProviderPayload = () => ({
      provider: newProviderSel ? newProviderSel.value : '',
      model: $('#newModel')?.value.trim() || '',
      base_url: $('#newBaseUrl')?.value.trim() || '',
      api_key: $('#newKey')?.value.trim() || '',
      temperature: Number($('#newTemp')?.value ?? 0.65),
      num_predict: Number($('#newTokens')?.value ?? 2400),
      num_ctx: Number($('#newCtx')?.value ?? 8192),
      effort: $('#newEffort')?.value || undefined
    });

    const renderTestHealth = (health, label, model) => {
      if (!testNewResult) return;
      const h = health || {};
      const displayLabel = h.provider_label || label;
      if (h.online && h.model_available) {
        testNewResult.className = 'test-result ok';
        testNewResult.textContent = `Connexion réussie : ${displayLabel} · ${h.model || model}${h.key_present ? ' · clé détectée' : ''}.`;
      } else if (h.online) {
        testNewResult.className = 'test-result warn';
        testNewResult.textContent = `${displayLabel} répond, mais le modèle « ${h.model || model} » n'est pas confirmé.${h.error ? ` (${h.error})` : ''}`;
      } else {
        testNewResult.className = 'test-result bad';
        testNewResult.textContent = `Échec ${displayLabel} : ${h.error || 'fournisseur injoignable'}`;
      }
    };

    renderProviderList();
    renderAssignment();
    fillNewProviderForm();
    if (assignModeSel) assignModeSel.value = assignmentMode;
    if (samePanel) samePanel.hidden = assignmentMode !== 'same';
    if (groupPanel) groupPanel.hidden = assignmentMode !== 'groups';
    if (perRolePanel) perRolePanel.hidden = assignmentMode !== 'per_role';
    syncProtocolUi();

    providerListEl?.addEventListener('click', async (event) => {
      const editBtn = event.target.closest('[data-edit-provider]');
      if (editBtn) {
        const providerId = editBtn.dataset.editProvider;
        if (newProviderSel) newProviderSel.value = providerId;
        setProviderFormMode(providerId);
        if (providerFormWrap) {
          providerFormWrap.hidden = false;
          fillNewProviderForm();
          providerFormWrap.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
        $('#newBaseUrl')?.focus();
        return;
      }
      const delBtn = event.target.closest('[data-delete-provider]');
      if (!delBtn) return;
      const providerId = delBtn.dataset.deleteProvider;
      const profile = profiles.find((p) => p.id === providerId);
      const label = profile?.provider_label || providerId;
      if (!window.confirm(`Supprimer le fournisseur « ${label} » de la liste enregistrée ?`)) return;
      delBtn.disabled = true;
      try {
        const data = await apiPost('/api/providers/delete', { provider: providerId });
        const fresh = data.settings || {};
        if (fresh.llm?.profiles) profiles = fresh.llm.profiles.map((p) => ({ ...p }));
        if (fresh.keys) Object.assign(keysState, fresh.keys);
        if (!profiles.some((p) => p.id === sameProfileId)) sameProfileId = profiles[0]?.id || '';
        renderProviderList();
        renderAssignment();
        showToast(`Fournisseur ${label} supprimé.`, 'success');
      } catch (_) {
        delBtn.disabled = false;
      }
    });

    addProviderBtn?.addEventListener('click', () => {
      setProviderFormMode(null);
      if (providerFormWrap) providerFormWrap.hidden = false;
      fillNewProviderForm();
      $('#newModel')?.focus();
    });
    $('#cancelAddProvider')?.addEventListener('click', () => {
      if (providerFormWrap) providerFormWrap.hidden = true;
      setProviderFormMode(null);
    });
    newProviderSel?.addEventListener('change', () => {
      setProviderFormMode(null);
      fillNewProviderForm();
    });
    protocolSelect?.addEventListener('change', syncProtocolUi);
    assignModeSel?.addEventListener('change', () => {
      assignmentMode = assignModeSel.value;
      if (samePanel) samePanel.hidden = assignmentMode !== 'same';
      if (groupPanel) groupPanel.hidden = assignmentMode !== 'groups';
      if (perRolePanel) perRolePanel.hidden = assignmentMode !== 'per_role';
      renderAssignment();
    });

    $('#testNewProviderBtn')?.addEventListener('click', async () => {
      const payload = newProviderPayload();
      const cat = catalogMap[payload.provider] || {};
      const existing = profiles.find((p) => p.id === payload.provider);
      const hasKey = Boolean(keysState[payload.provider] || existing?.key_stored);
      if ((cat.requires_key || existing?.requires_key) && !payload.api_key && !hasKey) {
        if (testNewResult) {
          testNewResult.hidden = false;
          testNewResult.className = 'test-result bad';
          testNewResult.textContent = `Clé API requise pour ${cat.label || payload.provider}. Saisissez-la puis relancez le test.`;
        }
        return;
      }
      const btn = $('#testNewProviderBtn');
      if (btn) btn.disabled = true;
      if (testNewResult) {
        testNewResult.hidden = false;
        testNewResult.className = 'test-result';
        testNewResult.textContent = `Connexion à ${cat.label || payload.provider}…`;
      }
      try {
        const res = await fetch('/api/settings/test', {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, cache: 'no-store',
          body: JSON.stringify({
            provider: payload.provider,
            model: payload.model,
            base_url: payload.base_url,
            api_key: payload.api_key,
            profile: {
              temperature: payload.temperature,
              num_predict: payload.num_predict,
              num_ctx: payload.num_ctx,
              effort: payload.effort
            }
          })
        });
        const data = await res.json();
        if (!res.ok || data.ok === false) throw new Error(data.error || `Erreur HTTP ${res.status}`);
        renderTestHealth(data.health, cat.label || payload.provider, payload.model);
      } catch (err) {
        if (testNewResult) {
          testNewResult.className = 'test-result bad';
          testNewResult.textContent = `Échec : ${err.message}`;
        }
      } finally {
        if (btn) btn.disabled = false;
      }
    });

    $('#addProviderSubmit')?.addEventListener('click', async () => {
      const payload = newProviderPayload();
      const cat = catalogMap[payload.provider] || {};
      const existing = profiles.find((p) => p.id === payload.provider);
      const wasEditing = Boolean(editingProviderId);
      const hasKey = Boolean(keysState[payload.provider] || existing?.key_stored);
      if ((cat.requires_key || existing?.requires_key) && !payload.api_key && !hasKey) {
        showToast(`Clé API requise pour ${cat.label || payload.provider}.`, 'error');
        $('#newKey')?.focus();
        return;
      }
      if (!payload.model) {
        showToast('Le nom du modèle est requis.', 'error');
        $('#newModel')?.focus();
        return;
      }
      const addBtn = $('#addProviderSubmit');
      if (addBtn) addBtn.disabled = true;
      try {
        const data = await apiPost('/api/providers', payload);
        const fresh = data.settings || {};
        if (fresh.llm?.profiles) profiles = fresh.llm.profiles.map((p) => ({ ...p }));
        if (fresh.keys) Object.assign(keysState, fresh.keys);
        if (!profiles.some((p) => p.id === sameProfileId)) sameProfileId = profiles[0]?.id || '';
        if (!sameModel && profiles[0]) sameModel = profiles[0].model || '';
        if (providerFormWrap) providerFormWrap.hidden = true;
        setProviderFormMode(null);
        renderProviderList();
        renderAssignment();
        showToast(
          wasEditing
            ? `Fournisseur ${cat.label || payload.provider} modifié — cliquez sur « Appliquer les modèles » pour utiliser la nouvelle URL.`
            : `Fournisseur ${cat.label || payload.provider} ajouté.`,
          'success'
        );
      } catch (_) {
        // apiPost affiche déjà le message d'erreur.
      } finally {
        if (addBtn) addBtn.disabled = false;
      }
    });

    const buildModelPayload = () => {
      if (!profiles.length) {
        showToast("Ajoutez d'abord un fournisseur avant d'enregistrer.", 'error');
        return null;
      }
      const assignmentFrom = (state) => {
        const prof = profileById(state?.profileId) || profiles[0];
        if (!prof) return null;
        const model = (state?.model || '').trim() || prof.model;
        return {
          provider: prof.provider || prof.id,
          model,
          base_url: prof.base_url,
          temperature: prof.temperature ?? 0.65,
          num_predict: prof.num_predict ?? 2400,
          num_ctx: prof.num_ctx ?? 8192,
          think: Boolean(prof.think),
          timeout_seconds: prof.timeout_seconds ?? 240,
          effort: prof.effort || undefined
        };
      };
      const assignmentForRole = (role) => assignmentFrom(roleState[role] || {});
      const rolesPayload = {};
      let globalAssignment = null;
      if (assignmentMode === 'same') {
        const prof = profileById(sameProfileId) || profiles[0];
        if (!prof) {
          showToast('Sélectionnez un fournisseur.', 'error');
          return null;
        }
        const chosenModel = ($('#sameModel')?.value || sameModel || '').trim() || prof.model;
        globalAssignment = {
          provider: prof.provider || prof.id,
          model: chosenModel,
          base_url: prof.base_url,
          temperature: prof.temperature ?? 0.65,
          num_predict: prof.num_predict ?? 2400,
          num_ctx: prof.num_ctx ?? 8192,
          think: Boolean(prof.think),
          timeout_seconds: prof.timeout_seconds ?? 240,
          effort: prof.effort || undefined
        };
        roleOrder.forEach((role) => { rolesPayload[role] = null; });
      } else if (assignmentMode === 'groups') {
        const employeesAssignment = assignmentFrom(groupState.EMPLOYES);
        const oracleFixed = groupState.ORACLE?.profileId === '__FIXED__' || $('#setOracleReplayMode')?.value === 'fixed';
        const oracleAssignment = oracleFixed ? null : assignmentFrom(groupState.ORACLE);
        if (!employeesAssignment || (!oracleFixed && !oracleAssignment)) {
          showToast('Sélectionnez un fournisseur pour les employés et l’Oracle.', 'error');
          return null;
        }
        employeeRoles.forEach((role) => { rolesPayload[role] = { ...employeesAssignment }; });
        oracleRoles.forEach((role) => { rolesPayload[role] = oracleAssignment ? { ...oracleAssignment } : null; });
        globalAssignment = employeesAssignment;
      } else {
        roleOrder.forEach((role) => { rolesPayload[role] = assignmentForRole(role); });
        globalAssignment = roleOrder.length ? assignmentForRole(roleOrder[0]) : null;
      }
      if (!globalAssignment) {
        showToast('Aucune affectation de modèle à enregistrer.', 'error');
        return null;
      }
      return {
        provider: globalAssignment.provider,
        model: globalAssignment.model,
        base_url: globalAssignment.base_url,
        temperature: globalAssignment.temperature,
        num_predict: globalAssignment.num_predict,
        num_ctx: globalAssignment.num_ctx,
        think: globalAssignment.think,
        timeout_seconds: globalAssignment.timeout_seconds,
        effort: globalAssignment.effort,
        roles: rolesPayload
      };
    };

    const applyModelsBtn = $('#applyModelsBtn');
    if (applyModelsBtn) {
      applyModelsBtn.addEventListener('click', async () => {
        const modelPayload = buildModelPayload();
        if (!modelPayload) return;
        applyModelsBtn.disabled = true;
        let data = null;
        try {
          data = await apiPost('/api/models/apply', modelPayload);
        } catch (_) {
          applyModelsBtn.disabled = false;
          return;
        }
        closeModal();
        try {
          if (data.snapshot) onResetSuccess(data.snapshot);
        } catch (err) {
          console.error(err);
          refreshState();
        }
        showToast('Modèles appliqués sans réinitialiser la simulation.', 'success');
        checkHealth(true, true);
      });
    }

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const modelPayload = buildModelPayload();
      if (!modelPayload) return;
      const payload = {
        ...modelPayload,
        protocol: protocolSelect ? protocolSelect.value : currentProtocol,
        mj_intervient: Boolean($('#setMj')?.checked),
        max_turns: Number($('#setTurns').value),
        event_probability: Number($('#setEventProb').value) / 100,
        auto_delay_seconds: Number($('#setDelay').value),
        oracle_replay: {
          mode: $('#setOracleReplayMode')?.value || 'off',
          path: ($('#setOracleReplayPath')?.value || '').trim()
        },
        rag: {
          adaptive_push: Boolean($('#setRagAdaptive')?.checked),
          push_repeat: $('#setRagPushRepeat')?.value || 'compact'
        }
      };
      if (submitBtn) submitBtn.disabled = true;
      let data = null;
      try {
        data = await apiPost('/api/settings', payload);
      } catch (_) {
        if (submitBtn) submitBtn.disabled = false;
        return;
      }
      closeModal();
      try {
        onResetSuccess(data.snapshot);
      } catch (err) {
        console.error(err);
        refreshState();
      }
      showToast('Modèles enregistrés et simulation réinitialisée.', 'success');
      checkHealth(true, true);
    });
  }

  function onResetSuccess(snapshot) {
    state.feedActor = null;
    state.feedFilter = 'all';
    state.reportMarkdown = null;
    state.reportKey = null;
    state.reportError = null;
    state.reportLoading = false;
    state.delayInitialized = false;
    state.delayTouched = false;
    state.historyLoaded = false;
    if (snapshot) {
      state.snapshot = snapshot;
      state.health = snapshot.llm_health || null;
      syncDelaySelect();
      renderAll();
      if (state.tab === 'protocoles') loadHistory(true);
      checkHealth(true, true);
    } else {
      refreshState();
    }
  }

  async function applyProtocolReset(mode) {
    try {
      const data = await apiPost('/api/reset', { protocol: mode });
      state.pendingProtocol = null;
      onResetSuccess(data.snapshot);
      const label = data.snapshot?.config?.protocol_info?.label || mode;
      showToast(`Mode ${label} activé. Simulation réinitialisée.`, 'success');
    } catch (_) {
      const sel = $('#modeSelect');
      if (sel && snap()) sel.value = snap().config?.protocol || 'linear';
    }
  }

  const BENCHMARK_PRESETS = {
    classic: ['linear', 'hybrid', 'event_driven'],
    transpiration: ['event_driven', 'event_driven_rag', 'event_driven_rag_pull', 'linear', 'veto'],
    rag_ablation: ['event_driven', 'event_driven_rag', 'event_driven_rag_pull'],
    veto_compare: ['linear', 'veto'],
    stress_test: ['stress_test'],
  };

  function benchmarkSelectedProtocols() {
    const key = $('#benchmarkPreset')?.value || 'classic';
    return BENCHMARK_PRESETS[key] || BENCHMARK_PRESETS.classic;
  }

  function benchmarkEstimateText() {
    const turns = Math.max(1, Math.min(50, Math.round(Number($('#benchmarkTurns')?.value) || 30)));
    const rawSeeds = String($('#benchmarkSeeds')?.value || '');
    const seeds = Array.from(new Set(rawSeeds.split(/[,;\s]+/).map((x) => x.trim()).filter((x) => /^-?\d+$/.test(x)).map(Number)));
    const modeCount = benchmarkSelectedProtocols().length;
    const runs = seeds.length * modeCount;
    return `${modeCount} modes × ${seeds.length || '?'} graine(s) = ${runs || '?'} run(s) · ${runs ? turns * runs : '?'} tours au total · ~${runs ? Math.max(1, Math.round((turns * runs * 1.2) / 60)) : '?'} h estimées`;
  }

  function openBenchmarkModal() {
    const s = snap();
    if (!s) return;
    if (isBusy()) {
      showToast("Attendez la fin de l'exécution en cours pour lancer un benchmark.", 'warn');
      const sel = $('#modeSelect');
      if (sel) sel.value = s.config?.protocol || 'linear';
      return;
    }
    const cfg = s.config?.benchmark || {};
    const defaultTurns = Math.max(1, Math.min(50, Math.round(num(cfg.turns_per_run, 30))));
    const defaultSeeds = (cfg.seeds || [42, 43, 44]).join(', ');
    const balancedDefault = cfg.balanced_order !== false;
    const mjDefault = s.config?.event_driven?.mj_intervient !== false;
    state.pendingProtocol = 'benchmark';
    openModal(`<div class="modal-text">Le <strong>benchmark</strong> répète les 3 protocoles sur plusieurs graines aléatoires. Chaque run est isolé : base SQLite dédiée, rapport d'autopsie dédié, résumé JSON dédié. <strong>Aucun rapport existant n'est écrasé</strong> : tout est écrit dans un dossier horodaté <code>benchmarks/bench_.../</code>.</div>
      <div class="form-grid" style="margin-top:12px">
        <div class="form-field full"><label for="benchmarkPreset">Preset de protocoles</label>
          <select id="benchmarkPreset">
            <option value="classic">Classique (3 modes : Linéaire, Hybride, Événementiel)</option>
            <option value="transpiration">Transpiration mode (5 modes : Ablation RAG puis Comparaison Veto)</option>
            <option value="rag_ablation">Ablation RAG (3 modes : Événementiel, Push, Pull)</option>
            <option value="veto_compare">Comparaison Veto (2 modes : Linéaire, Veto 2PC)</option>
            <option value="stress_test">🚨 Stress test (1 mode : cash 8 k€, aléas 65 %)</option>
          </select>
        </div>
        <div class="form-field"><label for="benchmarkTurns">Tours par run</label><input id="benchmarkTurns" type="number" min="1" max="50" step="1" value="${esc(defaultTurns)}"><span class="form-hint">30 tours recommandés pour la nuit ; 10–15 pour un run rapide.</span></div>
        <div class="form-field"><label for="benchmarkSeeds">Graines aléatoires</label><input id="benchmarkSeeds" type="text" value="${esc(defaultSeeds)}" placeholder="42, 43, 44"><span class="form-hint">Séparées par des virgules. Ex : 2 graines en Transpiration = 10 runs (6 RAG + 4 Veto).</span></div>
        <div class="form-field full"><label class="check-row" for="benchmarkBalanced"><input type="checkbox" id="benchmarkBalanced" ${balancedDefault ? 'checked' : ''}><span class="check-text"><strong>Ordre équilibré (rotation des modes selon la graine)</strong><br>Limite l'effet d'ordre et de cache du modèle entre les modes.</span></label></div>
        <div class="form-field full"><label class="check-row" for="benchmarkMj"><input type="checkbox" id="benchmarkMj" ${mjDefault ? 'checked' : ''}><span class="check-text"><strong>Oracle régisseur en mode événementiel</strong><br>Autorise l'Oracle à suggérer l'ordre d'activation et à intervenir en cours de boucle.</span></label></div>
      </div>
      <div class="modal-warning" id="benchmarkEstimate" style="border-color:rgba(126,224,138,.3);background:rgba(126,224,138,.06);color:#c9f7d1">${esc(benchmarkEstimateText())}</div>
      <div class="modal-warning">À la fin, le benchmark produit <code>benchmark_analysis.md</code>, <code>manifest.json</code>, <code>runs.csv</code>, <code>aggregate_by_protocol.csv</code>, un rapport par run dans <code>runs/</code> et une base SQLite par run dans <code>db/</code>. Le benchmark n'écrit pas dans l'historique du marathon et ne remplace pas les rapports existants.</div>
      <div class="modal-actions">
        <button class="btn btn-ghost" data-modal="cancel">Annuler</button>
        <button class="btn btn-primary" data-modal="start-benchmark">${icon('play', 15)} Lancer le benchmark</button>
      </div>`, 'Mode benchmark — multi-graines');
    const refresh = () => { const el = $('#benchmarkEstimate'); if (el) el.textContent = benchmarkEstimateText(); };
    ['benchmarkTurns', 'benchmarkSeeds'].forEach((id) => {
      const input = document.getElementById(id);
      if (input) input.addEventListener('input', refresh);
    });
    const presetSel = $('#benchmarkPreset');
    if (presetSel) presetSel.addEventListener('change', refresh);
    const bal = $('#benchmarkBalanced');
    if (bal) bal.addEventListener('change', refresh);
  }

  function openMarathonModal() {
    const s = snap();
    if (!s) return;
    if (isBusy()) {
      showToast("Attendez la fin de l'exécution en cours pour lancer un marathon.", 'warn');
      const sel = $('#modeSelect');
      if (sel) sel.value = s.config?.protocol || 'linear';
      return;
    }
    const cfg = s.config?.marathon || {};
    const defaultTurns = Math.max(1, Math.min(50, Math.round(num(cfg.turns_per_mode, 10))));
    const mjDefault = s.config?.event_driven?.mj_intervient !== false;
    state.pendingProtocol = 'marathon';
    openModal(`<div class="modal-text">Le <strong>marathon</strong> enchaîne automatiquement les 3 protocoles dans l'ordre <strong>Linéaire → Hybride → Événementiel</strong>, avec le même modèle, la même température et la même graine aléatoire. Chaque mode repart d'une base neuve et s'arrête à la fin de ses tours ou en cas de faillite.</div>
      <div class="form-grid" style="margin-top:12px">
        <div class="form-field"><label for="marathonTurns">Tours par mode</label><input id="marathonTurns" type="number" min="1" max="50" step="1" value="${esc(defaultTurns)}"><span class="form-hint">10 tours recommandés pour un premier marathon ; 5 pour un essai rapide ; 15 à 20 pour consolider. À 1–3 min/tour, comptez plusieurs dizaines de minutes.</span></div>
        <div class="form-field"><label>Ordre d'exécution</label><div class="check-row" style="cursor:default"><span class="check-text"><strong>Linéaire → Hybride → Événementiel</strong><br>Chaque mode est archivé séparément dans l'historique.</span></div></div>
        <div class="form-field full"><label class="check-row" for="marathonMj"><input type="checkbox" id="marathonMj" ${mjDefault ? 'checked' : ''}><span class="check-text"><strong>Oracle régisseur en mode événementiel</strong><br>Autorise l'Oracle à suggérer l'ordre d'activation initial et à intervenir en cours de boucle. Décoché, il ne gère que les commandes et aléas.</span></label></div>
      </div>
      <div class="modal-warning">À la fin des 3 modes, FAB-SIM rédige une <strong>analyse comparative</strong> (scores, classement, faits saillants, limites) et conserve un rapport d'autopsie par mode dans <code>rapports/</code>. L'historique comparatif est conservé.</div>
      <div class="modal-actions">
        <button class="btn btn-ghost" data-modal="cancel">Annuler</button>
        <button class="btn btn-primary" data-modal="start-marathon">${icon('play', 15)} Lancer le marathon</button>
      </div>`, 'Mode marathon — 3 protocoles');
  }

  async function requestModeSwitch(mode) {
    const s = snap();
    if (!s) return;
    if (mode === 'marathon') { openMarathonModal(); return; }
    if (mode === 'benchmark') { openBenchmarkModal(); return; }
    const current = s.config?.protocol || 'linear';
    if (mode === current) return;
    if (isBusy()) {
      showToast("Attendez la fin du tour en cours pour changer de mode.", 'warn');
      const sel = $('#modeSelect');
      if (sel) sel.value = current;
      return;
    }
    const info = (s.config?.protocols || {})[mode] || { label: mode, tagline: '', description: '' };
    const hasProgress = num(metrics().total_actions) > 0 || (s.timeline || []).length > 0 || currentTurn() > 1 || isTerminal();
    if (!hasProgress) {
      await applyProtocolReset(mode);
      return;
    }
    state.pendingProtocol = mode;
    openModal(`<div class="modal-text">Passer en <strong>mode ${esc(info.label || mode)}</strong> — ${esc(info.tagline || '')} ?</div>
      <div class="modal-text" style="margin-top:8px">${esc(info.description || '')}</div>
      <div class="modal-warning">Changer de protocole <strong>réinitialise la simulation en cours</strong> (tour 1, trésorerie 25 000 €, base SQLite et rapport effacés). L'historique comparatif des runs terminés est conservé.</div>
      <div class="modal-actions">
        <button class="btn btn-ghost" data-modal="cancel">Annuler</button>
        <button class="btn btn-primary" data-modal="confirm-protocol">${icon('route', 15)} Passer en mode ${esc(info.label || mode)}</button>
      </div>`, `Changer de mode — ${info.label || mode}`);
  }

  async function handleModalAction(action) {
    if (action === 'cancel') { closeModal(); return; }
    if (action === 'start-benchmark') {
      const turns = Math.max(1, Math.min(50, Math.round(Number($('#benchmarkTurns')?.value) || 30)));
      const rawSeeds = String($('#benchmarkSeeds')?.value || '');
      const seeds = Array.from(new Set(rawSeeds.split(/[,;\s]+/).map((x) => x.trim()).filter((x) => /^-?\d+$/.test(x)).map(Number)));
      if (!seeds.length) {
        showToast('Indiquez au moins une graine entière (ex. 42, 43, 44).', 'error');
        return;
      }
      if (seeds.length > 20) {
        showToast('Maximum 20 graines par benchmark.', 'error');
        return;
      }
      const protocols = benchmarkSelectedProtocols();
      const balanced = Boolean($('#benchmarkBalanced')?.checked);
      const mj = Boolean($('#benchmarkMj')?.checked);
      const delay = Number($('#delaySelect')?.value);
      const btn = document.querySelector('[data-modal="start-benchmark"]');
      if (btn) btn.disabled = true;
      try {
        await apiPost('/api/benchmark/start', {
          turns_per_run: turns,
          seeds,
          protocols,
          balanced_order: balanced,
          mj_intervient: mj,
          delay_seconds: Number.isFinite(delay) ? delay : 1.2
        });
        state.pendingProtocol = null;
        state.historyLoaded = false;
        state.benchmarkAnalysis = null;
        closeModal();
        showToast(`Benchmark lancé : ${seeds.length} graine(s) × ${protocols.length} modes = ${seeds.length * protocols.length} runs de ${turns} tours.`, 'success');
        scheduleRefresh(80);
      } catch (_) {
        if (btn) btn.disabled = false;
      }
      return;
    }
    if (action === 'start-marathon') {
      const turnsInput = document.querySelector('#marathonTurns');
      const turns = Math.max(1, Math.min(50, Math.round(Number(turnsInput?.value) || 10)));
      const mj = Boolean(document.querySelector('#marathonMj')?.checked);
      const delay = Number($('#delaySelect')?.value);
      const btn = document.querySelector('[data-modal="start-marathon"]');
      if (btn) btn.disabled = true;
      try {
        await apiPost('/api/marathon/start', {
          turns_per_mode: turns,
          mj_intervient: mj,
          delay_seconds: Number.isFinite(delay) ? delay : 1.2
        });
        state.pendingProtocol = null;
        state.historyLoaded = false;
        state.marathonAnalysis = null;
        closeModal();
        showToast(`Marathon lancé : ${turns} tours par mode (Linéaire → Hybride → Événementiel).`, 'success');
        scheduleRefresh(80);
      } catch (_) {
        if (btn) btn.disabled = false;
      }
      return;
    }
    if (action === 'confirm-protocol') {
      const mode = state.pendingProtocol;
      if (!mode) return;
      const btn = document.querySelector('[data-modal="confirm-protocol"]');
      if (btn) btn.disabled = true;
      await applyProtocolReset(mode);
      if (!state.pendingProtocol) closeModal();
      return;
    }
    if (action === 'confirm-reset') {
      const btn = document.querySelector('[data-modal="confirm-reset"]');
      if (btn) { btn.disabled = true; btn.textContent = 'Réinitialisation…'; }
      let data = null;
      try {
        data = await apiPost('/api/reset', {});
      } catch (_) {
        refreshState();
        return;
      }
      closeModal();
      try {
        onResetSuccess(data.snapshot);
      } catch (err) {
        console.error(err);
        refreshState();
      }
      showToast('Simulation réinitialisée. Prête pour un nouveau tour 1.', 'success');
    }
  }

  // ------------------------------------------------------------------ toasts
  function showToast(message, type = 'info') {
    const stack = $('#toastStack');
    if (!stack) return;
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.textContent = message;
    stack.appendChild(el);
    setTimeout(() => {
      el.classList.add('leaving');
      setTimeout(() => el.remove(), 260);
    }, 4300);
  }

  // ------------------------------------------------------------------ actions
  async function handleMain() {
    const s = snap();
    if (!s) return;
    const st = stateRow();
    const rt = runtime();
    if (!isBusy() && rt.marathon?.resumable) {
      if (!isLlmReady()) {
        showToast("Le fournisseur LLM n'est pas prêt. Test de connexion en cours…", 'warn');
        await checkHealth(true, false);
        if (isLlmReady()) showToast('Le fournisseur répond. Vous pouvez reprendre le marathon.', 'success');
        return;
      }
      const delay = Number($('#delaySelect').value);
      try {
        await apiPost('/api/marathon/resume', { delay_seconds: Number.isFinite(delay) ? delay : 1.2 });
        showToast('Marathon repris depuis le mode en cours.', 'success');
        state.historyLoaded = false;
        state.marathonAnalysis = null;
        scheduleRefresh(80);
      } catch (_) {}
      return;
    }
    if (st.status !== 'RUNNING') { openResetConfirm(); return; }
    if (isBusy()) {
      if ((rt.mode === 'auto' || rt.mode === 'marathon' || rt.mode === 'benchmark') && !rt.pause_requested) {
        try { const data = await apiPost('/api/run/pause', {}); if (data.message) showToast(data.message, 'warn'); } catch (_) {}
      }
      return;
    }
    if (!isLlmReady()) {
      showToast('Le fournisseur LLM n\'est pas prêt. Test de connexion en cours…', 'warn');
      await checkHealth(true, false);
      if (isLlmReady()) showToast('Le fournisseur répond. Vous pouvez démarrer.', 'success');
      return;
    }
    const delay = Number($('#delaySelect').value);
    try {
      await apiPost('/api/run/start', { delay_seconds: Number.isFinite(delay) ? delay : 1.2 });
      showToast('Simulation lancée en mode automatique.', 'success');
      scheduleRefresh(80);
    } catch (_) {}
  }

  async function handleStep() {
    if (!snap() || isBusy() || isTerminal()) return;
    if (!isLlmReady()) {
      showToast('Le fournisseur LLM n\'est pas prêt. Test de connexion en cours…', 'warn');
      await checkHealth(true, false);
      if (isLlmReady()) showToast('Le fournisseur répond. Vous pouvez lancer un tour.', 'success');
      return;
    }
    try {
      await apiPost('/api/run/step', {});
      showToast('Tour lancé : les 8 phases s\'enchaînent.', 'info');
      scheduleRefresh(80);
    } catch (_) {}
  }

  // ------------------------------------------------------------------ factory isometric view
  const FCOL = {
    amber: '#ffb347', orange: '#ff7a3d', cyan: '#4de1d0', blue: '#62a8ff',
    violet: '#a78bfa', rose: '#ff7eb6', green: '#4ade80', red: '#ff5d6c',
    yellow: '#facc15', text: '#eef3fb', muted: '#8ea0b9', faint: '#61738d',
    role: {
      DIRECTEUR: '#e58a5a', COMPTABLE: '#4de1d0', VENDEUR: '#ff7eb6',
      KARIM: '#62a8ff', LUCAS: '#7ee08a', SOPHIE: '#d9a7ff', MJ: '#b39cff'
    }
  };
  const FACTORY_T = { w: 64, h: 32, z: 24 };
  const FACTORY_HOMES = {
    DIRECTEUR: { x: 2.8, y: 9.3 },
    COMPTABLE: { x: 4.8, y: 8.4 },
    VENDEUR: { x: 6.8, y: 9.2 },
    KARIM: { x: 9.0, y: 3.95 },
    LUCAS: { x: 11.0, y: 4.95 },
    SOPHIE: { x: 13.0, y: 5.95 }
  };
  const FACTORY_ACTIVE_SPOTS = {
    DIRECTEUR: { x: 5.2, y: 6.4 },
    COMPTABLE: { x: 4.6, y: 7.4 },
    VENDEUR: { x: 7.2, y: 8.0 },
    KARIM: { x: 9.0, y: 3.95 },
    LUCAS: { x: 11.0, y: 4.95 },
    SOPHIE: { x: 13.0, y: 5.95 }
  };
  const FACTORY_MACHINES = [
    { id: 'CNC-1', worker: 'KARIM', x: 8.0, y: 2.2, color: '#62a8ff' },
    { id: 'CNC-2', worker: 'LUCAS', x: 10.0, y: 3.2, color: '#7ee08a' },
    { id: 'CNC-3', worker: 'SOPHIE', x: 12.0, y: 4.2, color: '#d9a7ff' }
  ];
  const FACTORY_RAW_RACKS = [
    { code: 'ACIER', x: 0.9, y: 1.2 },
    { code: 'CUIVRE', x: 0.9, y: 3.1 },
    { code: 'TITANE', x: 0.9, y: 5.0 }
  ];
  const FACTORY_PRODUCT_PALLETS = [
    { code: 'V1', x: 8.5, y: 7.0 },
    { code: 'G2', x: 10.0, y: 7.0 },
    { code: 'T3', x: 9.1, y: 8.4 }
  ];
  const FACTORY_DESKS = [
    { role: 'DIRECTEUR', label: 'Direction', x: 2.0, y: 8.5 },
    { role: 'COMPTABLE', label: 'Compta', x: 4.0, y: 7.6 },
    { role: 'VENDEUR', label: 'Ventes', x: 6.0, y: 8.4 }
  ];
  const FACTORY_TRUCK_START = { x: 11.55, y: 7.95 };
  const factoryApp = {
    open: false, raf: null, lastTs: 0, time: 0, dpr: 1, width: 0, height: 0,
    canvas: null, ctx: null, chars: {}, fx: [], sparks: [], smoke: [],
    lastEventId: null, hudTimer: 0, stars: null, paused: false,
    feedLastId: null, feedCount: 0, feedTimer: 0,
    truck: null, truckQueue: [], truckCooldown: 0
  };
  const FACTORY_FEED_SKIP = new Set(['pensee', 'fenetre']);

  function fShade(hex, factor) {
    const h = String(hex || '#4de1d0').replace('#', '');
    const full = h.length === 3 ? h.split('').map((c) => c + c).join('') : h.padEnd(6, '0').slice(0, 6);
    const r = parseInt(full.slice(0, 2), 16) || 0;
    const g = parseInt(full.slice(2, 4), 16) || 0;
    const b = parseInt(full.slice(4, 6), 16) || 0;
    const adj = (c) => Math.max(0, Math.min(255, Math.round(factor >= 0 ? c + (255 - c) * factor : c * (1 + factor))));
    return `rgb(${adj(r)},${adj(g)},${adj(b)})`;
  }

  function fProject(x, y, z = 0) {
    return {
      x: (x - y) * (FACTORY_T.w / 2),
      y: (x + y) * (FACTORY_T.h / 2) - (z || 0) * FACTORY_T.z
    };
  }

  function fRoundRectPath(ctx, x, y, w, h, r) {
    const radius = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.lineTo(x + w - radius, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + radius);
    ctx.lineTo(x + w, y + h - radius);
    ctx.quadraticCurveTo(x + w, y + h, x + w - radius, y + h);
    ctx.lineTo(x + radius, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - radius);
    ctx.lineTo(x, y + radius);
    ctx.quadraticCurveTo(x, y, x + radius, y);
    ctx.closePath();
  }

  function fPoly(ctx, pts, fill, stroke, lineWidth = 1) {
    ctx.beginPath();
    pts.forEach((p, idx) => {
      if (idx === 0) ctx.moveTo(p.x, p.y);
      else ctx.lineTo(p.x, p.y);
    });
    ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lineWidth; ctx.stroke(); }
  }

  function fBox(ctx, x, y, w, d, h, color, z0 = 0, lineAlpha = 0.25) {
    const top = [fProject(x, y, z0 + h), fProject(x + w, y, z0 + h), fProject(x + w, y + d, z0 + h), fProject(x, y + d, z0 + h)];
    const faceY = [fProject(x, y + d, z0 + h), fProject(x + w, y + d, z0 + h), fProject(x + w, y + d, z0), fProject(x, y + d, z0)];
    const faceX = [fProject(x + w, y, z0 + h), fProject(x + w, y + d, z0 + h), fProject(x + w, y + d, z0), fProject(x + w, y, z0)];
    const stroke = `rgba(255,255,255,${lineAlpha})`;
    fPoly(ctx, faceY, fShade(color, -0.3), stroke, 0.7);
    fPoly(ctx, faceX, fShade(color, -0.1), stroke, 0.7);
    fPoly(ctx, top, fShade(color, 0.2), stroke, 0.7);
  }

  function fRoleLabel(role, snap) {
    return (snap && snap.role_labels && snap.role_labels[role])
      || (ROLE_FALLBACK[role] && ROLE_FALLBACK[role].label)
      || role;
  }

  function fInventoryMap(snap) {
    const map = {};
    ((snap && snap.inventory) || []).forEach((row) => { map[row.item_code] = row; });
    return map;
  }

  function fPill(ctx, text, wx, wy, wz, color, opts = {}) {
    const p = fProject(wx, wy, wz);
    const size = opts.size || 10;
    ctx.save();
    ctx.font = `${opts.strong ? 800 : 700} ${size}px "Segoe UI", system-ui, sans-serif`;
    const padX = opts.padX ?? 7;
    const w = ctx.measureText(text).width + padX * 2;
    const h = size + 9;
    const x = p.x - w / 2;
    const y = p.y - h / 2 + (opts.dy || 0);
    fRoundRectPath(ctx, x, y, w, h, 6);
    ctx.fillStyle = opts.bg || 'rgba(7, 13, 25, 0.88)';
    ctx.fill();
    ctx.globalAlpha = opts.borderAlpha ?? 0.62;
    ctx.strokeStyle = color;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.fillStyle = color;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, p.x, y + h / 2 + 0.5);
    ctx.restore();
  }

  function fBubble(ctx, text, wx, wy, wz, color, opts = {}) {
    const clean = String(text || '').replace(/\s+/g, ' ').trim();
    if (!clean) return;
    const p = fProject(wx, wy, wz);
    const size = opts.size || 9.5;
    const maxWidth = opts.maxWidth || 210;
    ctx.save();
    ctx.font = `600 ${size}px "Segoe UI", system-ui, sans-serif`;
    const words = clean.split(' ');
    const lines = [];
    let line = '';
    for (const word of words) {
      const test = line ? `${line} ${word}` : word;
      if (ctx.measureText(test).width > maxWidth && line) {
        lines.push(line);
        line = word;
        if (lines.length >= 2) break;
      } else {
        line = test;
      }
    }
    if (line && lines.length < 3) lines.push(line);
    if (!lines.length) { ctx.restore(); return; }
    const lh = size + 3;
    let boxW = 0;
    lines.forEach((l) => { boxW = Math.max(boxW, ctx.measureText(l).width); });
    boxW += 14;
    const boxH = lines.length * lh + 9;
    const bx = p.x - boxW / 2;
    const by = p.y - boxH - (opts.lift || 14);
    fRoundRectPath(ctx, bx, by, boxW, boxH, 7);
    ctx.fillStyle = 'rgba(7, 13, 25, 0.93)';
    ctx.fill();
    ctx.strokeStyle = color;
    ctx.globalAlpha = 0.65;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.beginPath();
    ctx.moveTo(p.x - 4, by + boxH);
    ctx.lineTo(p.x + 4, by + boxH);
    ctx.lineTo(p.x, by + boxH + 5);
    ctx.closePath();
    ctx.fillStyle = 'rgba(7, 13, 25, 0.93)';
    ctx.fill();
    ctx.fillStyle = '#eef3fb';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    lines.forEach((l, i) => ctx.fillText(l, p.x, by + 8 + i * lh));
    ctx.restore();
  }

  function fZoneAt(x, y) {
    if (x <= 3 && y <= 6) return 'raw';
    if (x >= 7 && x <= 14 && y >= 1 && y <= 6) return 'atelier';
    if (x < 8 && y >= 7) return 'office';
    if (x >= 8 && x < 11 && y >= 7) return 'finished';
    if (x >= 11 && y >= 7) return 'dock';
    return 'floor';
  }

  function fDrawRoad(ctx) {
    const a = fProject(10.5, 8.02);
    const b = fProject(21.0, 8.02);
    const c = fProject(21.0, 9.48);
    const d = fProject(10.5, 9.48);
    fPoly(ctx, [a, b, c, d], 'rgba(8, 13, 23, 0.94)', 'rgba(255,179,71,0.24)', 1.2);
    ctx.save();
    ctx.strokeStyle = 'rgba(255,209,121,0.5)';
    ctx.lineWidth = 1.3;
    ctx.setLineDash([7, 7]);
    const p1 = fProject(10.9, 8.75);
    const p2 = fProject(20.6, 8.75);
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(p2.x, p2.y);
    ctx.stroke();
    ctx.restore();
    fPill(ctx, 'SORTIE', 15.2, 9.0, 0.08, FCOL.amber, { dy: -2, size: 8.5 });
  }

  function fDrawFloor(ctx) {
    for (let x = 0; x < 16; x += 1) {
      for (let y = 0; y < 11; y += 1) {
        const zone = fZoneAt(x, y);
        let base = '#0a1220';
        let alt = '#0c1627';
        if (zone === 'raw') { base = '#0a1a26'; alt = '#0b1d2b'; }
        else if (zone === 'atelier') { base = '#171426'; alt = '#1b172c'; }
        else if (zone === 'office') { base = '#0c172b'; alt = '#0e1c34'; }
        else if (zone === 'finished' || zone === 'dock') { base = '#0a1c22'; alt = '#0b2028'; }
        const pts = [fProject(x, y), fProject(x + 1, y), fProject(x + 1, y + 1), fProject(x, y + 1)];
        fPoly(ctx, pts, (x + y) % 2 ? alt : base, 'rgba(148,163,184,0.09)', 0.55);
      }
    }
    const corners = [fProject(0, 0), fProject(16, 0), fProject(16, 11), fProject(0, 11)];
    ctx.save();
    ctx.beginPath();
    corners.forEach((p, idx) => { if (idx === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y); });
    ctx.closePath();
    ctx.strokeStyle = 'rgba(255,179,71,0.36)';
    ctx.lineWidth = 2;
    ctx.shadowColor = 'rgba(255,179,71,0.55)';
    ctx.shadowBlur = 16;
    ctx.stroke();
    ctx.restore();
    fDrawRoad(ctx);
    fPill(ctx, 'STOCK MATIÈRES', 4.1, 1.1, 0.05, FCOL.cyan, { dy: -6, size: 9 });
    fPill(ctx, 'ATELIER CNC', 10.6, 1.8, 0.05, FCOL.amber, { dy: -8, size: 9 });
    fPill(ctx, 'BUREAU', 4.0, 7.0, 0.05, FCOL.blue, { dy: -2, size: 9 });
    fPill(ctx, 'PRODUITS FINIS', 9.5, 6.4, 0.05, FCOL.green, { dy: -2, size: 9 });
    fPill(ctx, 'EXPÉDITION', 12.4, 7.6, 0.05, FCOL.rose, { dy: -4, size: 9 });
  }

  function fDrawStockStation(ctx, t, code, x, y, qty) {
    const color = ITEM_COLORS[code] || '#9fb3cc';
    const low = qty <= 2;
    fBox(ctx, x, y, 1.9, 1.25, 0.2, '#1a2a42', 0, 0.45);
    fBox(ctx, x + 0.08, y + 0.08, 1.74, 1.09, 0.1, low ? '#4a2420' : '#243550', 0.2, 0.45);
    if (qty <= 0) {
      ctx.save();
      ctx.strokeStyle = 'rgba(255,93,108,0.55)';
      ctx.lineWidth = 1.2;
      ctx.setLineDash([4, 4]);
      const a = fProject(x + 0.3, y + 0.3, 0.36);
      const b = fProject(x + 1.6, y + 1.0, 0.36);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
      ctx.restore();
    } else {
      const blocks = Math.max(1, Math.min(9, Math.ceil(qty / 3)));
      for (let i = 0; i < blocks; i += 1) {
        const col = i % 3;
        const row = Math.floor(i / 3);
        const bx = x + 0.16 + col * 0.52;
        const by = y + 0.14 + row * 0.38;
        fBox(ctx, bx, by, 0.44, 0.32, 0.28 + (i % 2) * 0.06, color, 0.3, 0.55);
      }
    }
    if (low) {
      ctx.save();
      ctx.strokeStyle = `rgba(255, 93, 108, ${0.35 + 0.25 * Math.sin(t * 4)})`;
      ctx.lineWidth = 2;
      const pts = [fProject(x - 0.06, y - 0.06, 0.05), fProject(x + 1.96, y - 0.06, 0.05), fProject(x + 1.96, y + 1.31, 0.05), fProject(x - 0.06, y + 1.31, 0.05)];
      fPoly(ctx, pts, null, ctx.strokeStyle, 2);
      ctx.restore();
    }
    fPill(ctx, `${code}  ${qty}`, x + 0.95, y + 0.62, 1.28, color, { dy: -14, size: 11, strong: true });
  }

  function fDrawProductPallet(ctx, t, code, x, y, qty) {
    const color = ITEM_COLORS[code] || FCOL.cyan;
    fBox(ctx, x, y, 1.35, 0.95, 0.16, '#1a2a42', 0, 0.45);
    const blocks = qty <= 0 ? 0 : Math.max(1, Math.min(8, Math.ceil(qty / 2)));
    for (let i = 0; i < blocks; i += 1) {
      const bx = x + 0.12 + (i % 3) * 0.4;
      const by = y + 0.12 + Math.floor(i / 3) * 0.35;
      fBox(ctx, bx, by, 0.34, 0.28, 0.32 + (i % 2) * 0.06, color, 0.16, 0.55);
    }
    if (qty <= 0) {
      const a = fProject(x + 0.25, y + 0.25, 0.24);
      const b = fProject(x + 1.15, y + 0.75, 0.24);
      ctx.save();
      ctx.strokeStyle = 'rgba(255,93,108,0.5)';
      ctx.lineWidth = 1.2;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
      ctx.restore();
    }
    fPill(ctx, `${code}  ${qty}`, x + 0.68, y + 0.5, 1.1, color, { dy: -14, size: 10.5, strong: true });
  }

  function fDrawDesk(ctx, t, desk, snap) {
    const color = FCOL.role[desk.role] || FCOL.cyan;
    const active = runtime().active_agent === desk.role;
    fBox(ctx, desk.x, desk.y, 1.4, 0.78, 0.5, '#2a3348', 0, 0.45);
    fBox(ctx, desk.x + 0.05, desk.y + 0.05, 1.3, 0.68, 0.08, '#3c4d68', 0.5, 0.45);
    fBox(ctx, desk.x + 0.45, desk.y + 0.15, 0.5, 0.12, 0.5, '#1b2638', 0.58, 0.45);
    const sp = fProject(desk.x + 0.7, desk.y + 0.27, 0.98);
    ctx.save();
    ctx.fillStyle = color;
    ctx.globalAlpha = active ? 0.82 + 0.18 * Math.sin(t * 8) : 0.34;
    ctx.shadowColor = color;
    ctx.shadowBlur = active ? 18 : 6;
    ctx.beginPath();
    ctx.arc(sp.x, sp.y, 4.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    fPill(ctx, `Bureau ${desk.label}`, desk.x + 0.7, desk.y + 0.4, 1.32, color, { dy: -10, size: 8.5 });
  }

  function fDrawMachine(ctx, t, cfg, snap) {
    const machines = (snap && snap.machines) || [];
    const machine = machines.find((row) => row.id === cfg.id) || { health: 100, status: 'OK' };
    const health = num(machine.health, 100);
    const broken = machine.status === 'BROKEN' || health <= 0;
    const active = runtime().active_agent === cfg.worker;
    const base = cfg.color;
    if (active && !broken) {
      const gp = fProject(cfg.x + 1.0, cfg.y + 0.8, 0.05);
      ctx.save();
      ctx.fillStyle = `${base}22`;
      ctx.shadowColor = base;
      ctx.shadowBlur = 20;
      ctx.beginPath();
      ctx.ellipse(gp.x, gp.y, 48, 24, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    fBox(ctx, cfg.x, cfg.y, 2.0, 1.55, 0.22, '#23324a', 0, 0.55);
    fBox(ctx, cfg.x + 0.18, cfg.y + 0.18, 1.64, 1.18, 1.18, broken ? '#3a2530' : '#2c3e57', 0.22, 0.65);
    fBox(ctx, cfg.x + 0.1, cfg.y + 0.1, 1.8, 1.35, 0.12, broken ? '#6c2b36' : base, 1.4, 0.7);
    const p1 = fProject(cfg.x + 0.4, cfg.y + 1.36, 1.05);
    const p2 = fProject(cfg.x + 1.4, cfg.y + 1.36, 1.05);
    const p3 = fProject(cfg.x + 1.4, cfg.y + 1.36, 0.55);
    const p4 = fProject(cfg.x + 0.4, cfg.y + 1.36, 0.55);
    fPoly(ctx, [p1, p2, p3, p4], broken ? '#4a1b24' : '#0d2d38', broken ? 'rgba(255,93,108,0.6)' : 'rgba(77,225,208,0.45)', 1);
    const mid = fProject(cfg.x + 0.9, cfg.y + 1.36, 0.8);
    ctx.save();
    ctx.translate(mid.x, mid.y);
    ctx.rotate(t * (active ? 2.4 : 0.5));
    ctx.strokeStyle = broken ? FCOL.red : base;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(0, 0, 4.5, 0.4, 4.2);
    ctx.stroke();
    ctx.restore();
    const bp = fProject(cfg.x + 1.65, cfg.y + 0.55, 1.92);
    const blink = broken ? (Math.sin(t * 10) > 0 ? 1 : 0.25) : (active ? 0.55 + 0.45 * Math.sin(t * 8) : 0.45);
    ctx.save();
    ctx.fillStyle = broken ? FCOL.red : (active ? FCOL.green : base);
    ctx.globalAlpha = blink;
    ctx.beginPath();
    ctx.arc(bp.x, bp.y - 5, 5.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.beginPath();
    ctx.arc(bp.x, bp.y - 5, 2.3, 0, Math.PI * 2);
    ctx.fillStyle = '#eef3fb';
    ctx.fill();
    ctx.restore();
    const hp = fProject(cfg.x + 1.0, cfg.y + 0.75, 2.35);
    const barW = 58;
    const barH = 5;
    const healthColor = broken ? FCOL.red : health < 50 ? FCOL.amber : FCOL.green;
    ctx.save();
    fRoundRectPath(ctx, hp.x - barW / 2, hp.y - 10, barW, 22, 6);
    ctx.fillStyle = 'rgba(7, 13, 25, 0.88)';
    ctx.fill();
    ctx.strokeStyle = healthColor;
    ctx.globalAlpha = 0.55;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.fillStyle = 'rgba(148,163,184,0.25)';
    ctx.fillRect(hp.x - barW / 2 + 4, hp.y + 1, barW - 8, barH);
    ctx.fillStyle = healthColor;
    ctx.fillRect(hp.x - barW / 2 + 4, hp.y + 1, (barW - 8) * Math.max(0, Math.min(100, health)) / 100, barH);
    ctx.font = '700 9px "Segoe UI", system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = FCOL.text;
    ctx.fillText(`${cfg.id} · ${Math.round(health)}%`, hp.x, hp.y - 4);
    ctx.restore();
  }

  function fDrawOracle(ctx, t, snap) {
    const x = 7.0;
    const y = 0.35;
    fBox(ctx, x - 0.8, y - 0.2, 1.6, 1.1, 0.35, '#241b3d', 0, 0.55);
    fBox(ctx, x - 0.5, y - 0.05, 1.0, 0.8, 0.9, '#35275c', 0.35, 0.55);
    fBox(ctx, x - 0.65, y - 0.1, 1.3, 0.95, 0.12, FCOL.violet, 1.25, 0.55);
    const orb = fProject(x, y + 0.35, 3.5);
    const pulse = 0.78 + 0.22 * Math.sin(t * 2.4);
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    const grad = ctx.createRadialGradient(orb.x, orb.y, 2, orb.x, orb.y, 54);
    grad.addColorStop(0, `rgba(179,156,255,${0.5 * pulse})`);
    grad.addColorStop(0.35, 'rgba(167,139,250,0.18)');
    grad.addColorStop(1, 'rgba(167,139,250,0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(orb.x, orb.y, 54, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    ctx.save();
    ctx.translate(orb.x, orb.y);
    ctx.strokeStyle = 'rgba(179,156,255,0.7)';
    ctx.lineWidth = 1.6;
    for (let i = 0; i < 3; i += 1) {
      ctx.save();
      ctx.rotate(t * 0.6 + i * Math.PI / 3);
      ctx.scale(1, 0.38);
      ctx.beginPath();
      ctx.arc(0, 0, 17 + i * 4, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
    ctx.fillStyle = '#d9ccff';
    ctx.shadowColor = FCOL.violet;
    ctx.shadowBlur = 22;
    ctx.beginPath();
    ctx.moveTo(0, -11);
    ctx.lineTo(9, 0);
    ctx.lineTo(0, 11);
    ctx.lineTo(-9, 0);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = '#36265f';
    ctx.shadowBlur = 0;
    ctx.beginPath();
    ctx.ellipse(0, 0, 5, 3.2, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#fff';
    ctx.beginPath();
    ctx.arc(1.5, -1, 1.4, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    fPill(ctx, 'ORACLE DU MARCHÉ', x, y + 0.2, 1.5, FCOL.violet, { dy: -4, size: 9.5 });
    const thought = snap && snap.oracle && snap.oracle.thought ? snap.oracle.thought : '';
    if (thought) fBubble(ctx, thought.slice(0, 110), x, y + 0.35, 4.8, FCOL.violet, { maxWidth: 230, size: 9.5, lift: 44 });
  }

  function fDrawOrderBoard(ctx, t, snap, viewW, viewH) {
    const dims = viewW < 760
      ? { w: 194, h: 126, rowH: 17, size: 9.5, title: 9 }
      : { w: 224, h: 134, rowH: 19, size: 10, title: 10 };
    const width = dims.w;
    const height = dims.h;
    const bx = viewW - width - 16;
    const by = 16;
    ctx.save();
    ctx.fillStyle = 'rgba(0,0,0,0.34)';
    fRoundRectPath(ctx, bx + 3, by + 5, width, height, 10);
    ctx.fill();
    const grad = ctx.createLinearGradient(bx, by, bx, by + height);
    grad.addColorStop(0, 'rgba(18, 30, 52, 0.95)');
    grad.addColorStop(1, 'rgba(8, 14, 26, 0.96)');
    fRoundRectPath(ctx, bx, by, width, height, 10);
    ctx.fillStyle = grad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(255,179,71,0.58)';
    ctx.lineWidth = 1.3;
    ctx.shadowColor = 'rgba(255,179,71,0.35)';
    ctx.shadowBlur = 12;
    ctx.stroke();
    ctx.shadowBlur = 0;
    ctx.font = `800 ${dims.title}px "Segoe UI", system-ui, sans-serif`;
    ctx.fillStyle = FCOL.amber;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText('CARNET DE COMMANDES', bx + 11, by + 15);
    const orders = Array.isArray(snap && snap.orders) ? snap.orders : [];
    const priority = { LATE: 0, IN_PRODUCTION: 1, ACCEPTED: 2, PROPOSED: 3 };
    const active = orders
      .filter((o) => Object.prototype.hasOwnProperty.call(priority, o.status))
      .sort((a, b) =>
        (priority[a.status] ?? 9) - (priority[b.status] ?? 9)
        || num(a.due_turn, 99) - num(b.due_turn, 99)
        || num(a.id) - num(b.id));
    ctx.textAlign = 'right';
    ctx.font = '700 8.5px "Consolas", monospace';
    ctx.fillStyle = FCOL.muted;
    ctx.fillText(`${active.length} cmd`, bx + width - 11, by + 15);
    ctx.strokeStyle = 'rgba(148,163,184,0.2)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(bx + 10, by + 26);
    ctx.lineTo(bx + width - 10, by + 26);
    ctx.stroke();
    const rowsPerPage = 4;
    const pages = Math.max(1, Math.ceil(active.length / rowsPerPage));
    const page = Math.floor(t / 3.8) % pages;
    const visible = active.slice(page * rowsPerPage, page * rowsPerPage + rowsPerPage);
    const statusColors = { PROPOSED: FCOL.blue, ACCEPTED: FCOL.cyan, IN_PRODUCTION: FCOL.violet, LATE: FCOL.red };
    const rowStart = by + 40;
    if (!visible.length) {
      ctx.textAlign = 'left';
      ctx.font = '600 10px "Segoe UI", system-ui, sans-serif';
      ctx.fillStyle = FCOL.muted;
      ctx.fillText('Aucune commande active', bx + 12, by + height / 2);
    } else {
      visible.forEach((o, i) => {
        const ry = rowStart + i * dims.rowH;
        const color = statusColors[o.status] || FCOL.muted;
        const itemColor = ITEM_COLORS[o.product_code] || FCOL.cyan;
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(bx + 15, ry, 3, 0, Math.PI * 2);
        ctx.fill();
        ctx.textAlign = 'left';
        ctx.font = `700 ${dims.size}px "Consolas", monospace`;
        ctx.fillStyle = FCOL.text;
        ctx.fillText(`#${o.id}`, bx + 24, ry);
        ctx.fillStyle = itemColor;
        ctx.fillText(String(o.product_code || '?'), bx + 64, ry);
        ctx.fillStyle = FCOL.muted;
        ctx.fillText(`${num(o.quantity_produced, 0)}/${num(o.quantity, 0)}`, bx + 96, ry);
        ctx.textAlign = 'right';
        ctx.fillStyle = o.status === 'LATE' ? FCOL.red : '#c5d2e6';
        ctx.fillText(`T${o.due_turn ?? '?'}`, bx + width - 12, ry);
      });
    }
    ctx.textAlign = 'left';
    ctx.font = '700 8px "Consolas", monospace';
    ctx.fillStyle = FCOL.faint;
    ctx.fillText(`page ${page + 1}/${pages}`, bx + 11, by + height - 10);
    ctx.restore();
  }

  function fDrawTruck(ctx, t, x, y, opts = {}) {
    const loaded = Boolean(opts.loaded);
    const product = opts.product || 'V1';
    const qty = Math.max(1, Math.min(6, num(opts.qty, 1)));
    const color = ITEM_COLORS[product] || FCOL.cyan;
    const zBase = 0.04;
    const shadowP = fProject(x + 1.3, y + 0.8, zBase);
    ctx.save();
    ctx.fillStyle = 'rgba(0,0,0,0.35)';
    ctx.beginPath();
    ctx.ellipse(shadowP.x, shadowP.y + 6, 48, 15, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    fBox(ctx, x, y, 1.85, 1.1, 0.38, '#2b3e5a', zBase, 0.5);
    if (loaded) {
      for (let i = 0; i < Math.min(4, qty); i += 1) {
        const cx = x + 0.18 + (i % 2) * 0.62;
        const cy = y + 0.16 + Math.floor(i / 2) * 0.48;
        fBox(ctx, cx, cy, 0.5, 0.38, 0.3 + (i % 2) * 0.05, color, zBase + 0.38, 0.6);
      }
    }
    fBox(ctx, x + 1.95, y + 0.08, 0.62, 0.96, 0.72, '#3a4c68', zBase, 0.5);
    const ws = fProject(x + 2.25, y + 0.56, zBase + 0.55);
    ctx.save();
    ctx.fillStyle = opts.driving ? '#ffd27d' : 'rgba(77,225,208,0.55)';
    ctx.shadowColor = opts.driving ? FCOL.amber : FCOL.cyan;
    ctx.shadowBlur = opts.driving ? 13 : 5;
    ctx.beginPath();
    ctx.arc(ws.x, ws.y, 3.6, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    const wheels = [
      fProject(x + 0.45, y + 1.12, 0.21),
      fProject(x + 1.42, y + 1.12, 0.21),
      fProject(x + 2.28, y + 1.08, 0.21)
    ];
    ctx.save();
    wheels.forEach((p, i) => {
      ctx.fillStyle = '#060910';
      ctx.beginPath();
      ctx.arc(p.x, p.y, 5.4, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#40506a';
      ctx.lineWidth = 1;
      ctx.stroke();
      if (opts.driving) {
        const rot = t * 14 + i;
        ctx.strokeStyle = 'rgba(255,255,255,0.38)';
        ctx.beginPath();
        ctx.moveTo(p.x + Math.cos(rot) * 3, p.y + Math.sin(rot) * 3);
        ctx.lineTo(p.x - Math.cos(rot) * 3, p.y - Math.sin(rot) * 3);
        ctx.stroke();
      }
    });
    ctx.restore();
    if (opts.driving) {
      const ex = fProject(x - 0.2, y + 0.7, 0.35);
      ctx.save();
      ctx.fillStyle = 'rgba(148,163,184,0.22)';
      ctx.beginPath();
      ctx.arc(ex.x, ex.y, 6 + Math.sin(t * 12) * 2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    if (loaded) {
      fPill(ctx, `${product} × ${qty}`, x + 0.95, y + 0.55, 1.2, color, { dy: -15, size: 9, strong: true });
    }
  }

  function fDrawDock(ctx, t, snap) {
    const x = 11.4;
    const y = 7.7;
    fBox(ctx, x, y, 3.0, 2.0, 0.16, '#20304a', 0, 0.45);
    fBox(ctx, x + 0.12, y + 1.84, 2.76, 0.1, 0.07, FCOL.amber, 0.16, 0.35);
    fPill(ctx, 'EXPÉDITION', x + 1.5, y + 1.55, 1.0, FCOL.rose, { dy: -8, size: 9 });
  }

  function fDrawCharacter(ctx, t, role, char, snap) {
    const color = FCOL.role[role] || FCOL.cyan;
    const active = runtime().active_agent === role;
    const p = fProject(char.x, char.y, 0);
    const bob = char.moving ? Math.abs(Math.sin(char.walk)) * 2.2 : Math.sin(t * 2 + (char.phase || 0)) * 0.8;
    ctx.save();
    ctx.fillStyle = 'rgba(0,0,0,0.35)';
    ctx.beginPath();
    ctx.ellipse(p.x, p.y, 13, 6, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    if (active) {
      ctx.save();
      ctx.strokeStyle = color;
      ctx.globalAlpha = 0.55 + 0.25 * Math.sin(t * 5);
      ctx.lineWidth = 2;
      ctx.shadowColor = color;
      ctx.shadowBlur = 14;
      ctx.beginPath();
      ctx.ellipse(p.x, p.y, 17 + Math.sin(t * 5) * 1.5, 8.5, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
    const isStress = (snap?.config?.protocol === 'stress_test');
    const phase = char.phase || 0;
    const jitterX = isStress ? Math.sin(t * 42 + phase * 3.1) * 1.65 : 0;
    const jitterY = isStress ? Math.cos(t * 37 + phase * 2.3) * 0.9 : 0;
    ctx.save();
    ctx.translate(p.x + jitterX, p.y - bob + jitterY);
    const walk = char.moving ? Math.sin(char.walk) : 0;
    const isWorker = role === 'KARIM' || role === 'LUCAS' || role === 'SOPHIE';
    const work = active && isWorker ? Math.sin(t * 12) : 0;
    ctx.strokeStyle = '#27364d';
    ctx.lineWidth = 4;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(-4, -13);
    ctx.lineTo(-4 + walk * 3, -1);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(4, -13);
    ctx.lineTo(4 - walk * 3, -1);
    ctx.stroke();
    ctx.fillStyle = fShade(color, active ? 0.08 : -0.18);
    ctx.strokeStyle = fShade(color, 0.25);
    ctx.lineWidth = 1.2;
    fRoundRectPath(ctx, -9, -32, 18, 20, 6);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = 'rgba(7,13,25,0.45)';
    ctx.fillRect(-8, -18, 16, 3);
    ctx.strokeStyle = fShade(color, 0.12);
    ctx.lineWidth = 3.5;
    if (active && isWorker) {
      ctx.beginPath();
      ctx.moveTo(-8, -27);
      ctx.lineTo(-14, -36 - work * 4);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(8, -27);
      ctx.lineTo(14, -36 + work * 4);
      ctx.stroke();
    } else {
      ctx.beginPath();
      ctx.moveTo(-8, -27);
      ctx.lineTo(-12, -18 + walk * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(8, -27);
      ctx.lineTo(12, -18 - walk * 2);
      ctx.stroke();
    }
    ctx.fillStyle = '#f2d4b8';
    ctx.beginPath();
    ctx.arc(0, -41, 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = 'rgba(7,13,25,0.35)';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = isWorker ? color : '#2a2233';
    if (isWorker) {
      ctx.beginPath();
      ctx.arc(0, -43, 8.8, Math.PI, Math.PI * 2);
      ctx.fill();
      ctx.fillRect(-9.5, -44, 19, 3);
    } else {
      ctx.beginPath();
      ctx.arc(0, -44, 8, Math.PI, Math.PI * 2);
      ctx.fill();
      if (role === 'DIRECTEUR') { ctx.fillStyle = '#1c1a24'; ctx.fillRect(-7, -42, 14, 2); }
    }
    ctx.fillStyle = '#1b2230';
    ctx.beginPath();
    ctx.arc(-2.6, -40.5, 1.1, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(2.6, -40.5, 1.1, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = color;
    ctx.globalAlpha = 0.8;
    ctx.beginPath();
    ctx.arc(0, -29, 3, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.restore();
    fPill(ctx, fRoleLabel(role, snap).split(' ')[0], char.x, char.y, 0.15, color, { dy: -62, size: 9 });
    if (active) {
      const msg = runtime().message || '...';
      fBubble(ctx, msg.slice(0, 42), char.x, char.y, 0.3, color, { maxWidth: 150, size: 9, lift: 78 });
    }
  }

  function fSpawnEventFx(ev, snap) {
    const kind = ev.kind || '';
    if (['message', 'pensee', 'fenetre', 'cloture', 'orchestration'].includes(kind)) return;
    const payload = parseJson(ev.payload_json, {});
    let color = FCOL.muted;
    let text = '';
    let pos = { x: 7.5, y: 6.0, z: 2.6 };
    if (kind === 'action') {
      const rejected = payload.status === 'REJECTED' || ev.severity === 'danger';
      color = rejected ? FCOL.red : FCOL.green;
      text = `${payload.action_type || ev.title || 'Action'} ${rejected ? 'rejeté' : 'validé'}`;
      const ch = factoryApp.chars[ev.actor];
      if (ch) pos = { x: ch.x, y: ch.y, z: 1.7 };
    } else if (kind === 'vente' || kind === 'finance') {
      color = FCOL.green;
      text = 'Vente +€';
      pos = { x: 12.2, y: 7.8, z: 2.2 };
      if (kind === 'vente') {
        const match = String(ev.detail || '').match(/(\d+)\s*[×x]\s*(V1|G2|T3)/i);
        const product = match ? match[2].toUpperCase() : 'V1';
        const qty = match ? Math.max(1, parseInt(match[1], 10)) : 1;
        factoryApp.truckQueue.push({
          product,
          qty,
          orderId: payload.order_id ?? null
        });
        if (factoryApp.truckQueue.length > 12) factoryApp.truckQueue.shift();
      }
    } else if (kind === 'alea') {
      color = FCOL.violet;
      text = 'Aléa';
      pos = { x: 7.2, y: 0.5, z: 4.2 };
    } else if (kind === 'marche') {
      color = FCOL.cyan;
      text = 'Demande client';
      pos = { x: 7.2, y: 1.2, z: 3.4 };
    } else if (kind === 'alerte' || kind === 'erreur') {
      color = FCOL.amber;
      text = ev.title || 'Alerte';
      pos = { x: 5.2, y: 6.5, z: 2.2 };
    } else if (kind === 'logistique') {
      color = FCOL.blue;
      text = 'Livraison';
      pos = { x: 2.0, y: 6.0, z: 2.2 };
    } else if (kind === 'charge' || kind === 'regie' || kind === 'signal') {
      color = FCOL.orange;
      text = ev.title || kind;
      pos = { x: 4.5, y: 7.0, z: 1.8 };
    } else {
      return;
    }
    if (text.length > 28) text = `${text.slice(0, 27)}…`;
    factoryApp.fx.push({ text, x: pos.x, y: pos.y, z: pos.z, color, age: 0, life: 2.1 });
    if (factoryApp.fx.length > 18) factoryApp.fx = factoryApp.fx.slice(-18);
  }

  function fUpdateFactory(dt, snap) {
    const active = runtime().active_agent;
    for (const role of ROLE_ORDER) {
      let ch = factoryApp.chars[role];
      if (!ch) {
        const home = FACTORY_HOMES[role];
        ch = factoryApp.chars[role] = { x: home.x, y: home.y, walk: 0, moving: false, phase: Math.random() * 6.28 };
      }
      const target = active === role ? (FACTORY_ACTIVE_SPOTS[role] || FACTORY_HOMES[role]) : FACTORY_HOMES[role];
      const dx = target.x - ch.x;
      const dy = target.y - ch.y;
      const dist = Math.hypot(dx, dy);
      if (dist > 0.04) {
        const step = Math.min(dist, 2.6 * dt);
        ch.x += (dx / dist) * step;
        ch.y += (dy / dist) * step;
        ch.moving = true;
        ch.walk += dt * 11;
      } else {
        ch.x = target.x;
        ch.y = target.y;
        ch.moving = false;
      }
    }
    factoryApp.fx.forEach((item) => { item.age += dt; });
    factoryApp.fx = factoryApp.fx.filter((item) => item.age < item.life);
    factoryApp.sparks.forEach((s) => {
      s.age += dt;
      s.wx += s.vx * dt;
      s.wy += s.vy * dt;
      s.wz += s.vz * dt;
      s.vz -= 2.5 * dt;
    });
    factoryApp.sparks = factoryApp.sparks.filter((s) => s.age < s.life && s.wz > 0);
    factoryApp.smoke.forEach((p) => {
      p.age += dt;
      p.wx += p.vx * dt;
      p.wy += p.vy * dt;
      p.wz += p.vz * dt;
    });
    factoryApp.smoke = factoryApp.smoke.filter((p) => p.age < p.life);
    const machines = (snap && snap.machines) || [];
    for (const mcfg of FACTORY_MACHINES) {
      const machine = machines.find((row) => row.id === mcfg.id) || { health: 100, status: 'OK' };
      const health = num(machine.health, 100);
      const broken = machine.status === 'BROKEN' || health <= 0;
      const activeWorker = active === mcfg.worker;
      if (broken || health <= 35) {
        if (Math.random() < dt * (broken ? 8 : 3)) {
          factoryApp.smoke.push({
            wx: mcfg.x + 0.7 + Math.random() * 0.8,
            wy: mcfg.y + 0.7 + Math.random() * 0.6,
            wz: 1.6 + Math.random() * 0.4,
            vx: (Math.random() - 0.5) * 0.25,
            vy: (Math.random() - 0.5) * 0.25,
            vz: 0.75 + Math.random() * 0.4,
            age: 0,
            life: 1.6 + Math.random() * 0.8,
            color: broken ? '255,93,108' : '148,163,184',
            size: 7 + Math.random() * 5
          });
        }
      }
      if (activeWorker && !broken && Math.random() < dt * 16) {
        factoryApp.sparks.push({
          wx: mcfg.x + 0.85 + Math.random() * 0.3,
          wy: mcfg.y + 1.1 + Math.random() * 0.3,
          wz: 1.05 + Math.random() * 0.25,
          vx: (Math.random() - 0.5) * 1.8,
          vy: (Math.random() - 0.5) * 1.8,
          vz: 1.2 + Math.random() * 1.5,
          age: 0,
          life: 0.35 + Math.random() * 0.35
        });
      }
    }
    if (factoryApp.truckCooldown > 0) factoryApp.truckCooldown = Math.max(0, factoryApp.truckCooldown - dt);
    if (!factoryApp.truck && factoryApp.truckQueue.length && factoryApp.truckCooldown <= 0) {
      const next = factoryApp.truckQueue.shift();
      factoryApp.truck = {
        ...next,
        phase: 'loading',
        elapsed: 0,
        x: FACTORY_TRUCK_START.x,
        y: FACTORY_TRUCK_START.y,
        alpha: 1
      };
      factoryApp.fx.push({
        text: `Camion ${next.product}`,
        x: 12.2,
        y: 8.8,
        z: 1.5,
        color: ITEM_COLORS[next.product] || FCOL.green,
        age: 0,
        life: 1.7
      });
    }
    if (factoryApp.truck) {
      const tr = factoryApp.truck;
      tr.elapsed += dt;
      if (tr.phase === 'loading') {
        if (tr.elapsed >= 0.35) {
          tr.phase = 'drive';
          tr.elapsed = 0;
        }
      } else {
        const duration = 2.3;
        const progress = Math.min(1, tr.elapsed / duration);
        const eased = progress * progress * (3 - 2 * progress);
        tr.x = FACTORY_TRUCK_START.x + eased * 7.4;
        tr.y = FACTORY_TRUCK_START.y;
        tr.alpha = progress > 0.78 ? Math.max(0, 1 - (progress - 0.78) / 0.22) : 1;
        if (progress >= 1) {
          factoryApp.truck = null;
          factoryApp.truckCooldown = 0.2;
        }
      }
    }
    const timeline = Array.isArray(snap && snap.timeline) ? snap.timeline : [];
    let maxId = 0;
    timeline.forEach((ev) => { maxId = Math.max(maxId, num(ev.id)); });
    if (factoryApp.lastEventId !== null && maxId < factoryApp.lastEventId) {
      factoryApp.lastEventId = 0;
      factoryApp.fx = [];
      factoryApp.sparks = [];
      factoryApp.smoke = [];
      factoryApp.truck = null;
      factoryApp.truckQueue = [];
      factoryApp.truckCooldown = 0;
    }
    if (factoryApp.lastEventId === null) factoryApp.lastEventId = maxId;
    const newEvents = timeline
      .filter((ev) => num(ev.id) > factoryApp.lastEventId)
      .sort((a, b) => num(a.id) - num(b.id))
      .slice(-8);
    for (const ev of newEvents) {
      factoryApp.lastEventId = Math.max(factoryApp.lastEventId, num(ev.id));
      fSpawnEventFx(ev, snap);
    }
  }

  function fDrawParticles(ctx) {
    for (const s of factoryApp.sparks) {
      const p = fProject(s.wx, s.wy, s.wz);
      const alpha = Math.max(0, 1 - s.age / s.life);
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.fillStyle = '#ffd27d';
      ctx.shadowColor = '#ffb347';
      ctx.shadowBlur = 10;
      ctx.beginPath();
      ctx.arc(p.x, p.y, 2.2 + alpha * 1.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    for (const sm of factoryApp.smoke) {
      const p = fProject(sm.wx, sm.wy, sm.wz);
      const progress = sm.age / sm.life;
      ctx.save();
      ctx.fillStyle = `rgba(${sm.color},${(1 - progress) * 0.45})`;
      ctx.beginPath();
      ctx.arc(p.x, p.y - progress * 30, sm.size * (0.6 + progress), 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    for (const item of factoryApp.fx) {
      const p = fProject(item.x, item.y, item.z + item.age * 0.6);
      const progress = item.age / item.life;
      const alpha = progress < 0.15 ? progress / 0.15 : Math.max(0, 1 - (progress - 0.15) / 0.85);
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.font = '700 11px "Segoe UI", system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      const w = ctx.measureText(item.text).width + 14;
      const bx = p.x - w / 2;
      const by = p.y - 10;
      fRoundRectPath(ctx, bx, by, w, 19, 8);
      ctx.fillStyle = 'rgba(7, 13, 25, 0.85)';
      ctx.fill();
      ctx.globalAlpha = alpha * 0.75;
      ctx.strokeStyle = item.color;
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.globalAlpha = alpha;
      ctx.fillStyle = item.color;
      ctx.fillText(item.text, p.x, by + 10);
      ctx.restore();
    }
  }

  function fDrawScene(ctx, w, h, dpr, t, snap) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const bg = ctx.createLinearGradient(0, 0, 0, h);
    bg.addColorStop(0, '#081020');
    bg.addColorStop(0.55, '#060c17');
    bg.addColorStop(1, '#03060c');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);
    if (!factoryApp.stars) {
      factoryApp.stars = Array.from({ length: 46 }, (_, i) => ({
        x: Math.abs(Math.sin(i * 12.9898) * 43758.5453) % 1,
        y: Math.abs(Math.sin(i * 78.233) * 12345.678) % 1,
        r: 0.6 + (i % 3) * 0.5,
        p: i * 0.7
      }));
    }
    ctx.save();
    factoryApp.stars.forEach((st) => {
      ctx.globalAlpha = 0.18 + 0.22 * Math.sin(t * 1.2 + st.p);
      ctx.fillStyle = '#cfe2f8';
      ctx.beginPath();
      ctx.arc(st.x * w, st.y * h * 0.55, st.r, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();
    const scale = Math.max(0.34, Math.min(w / 1100, h / 790) * 1.04);
    ctx.save();
    ctx.translate(w / 2, h / 2 + 10);
    ctx.scale(scale, scale);
    ctx.translate(-70, -185);
    fDrawFloor(ctx);
    const inventory = fInventoryMap(snap);
    const drawables = [];
    const add = (depth, fn) => drawables.push({ depth, fn });
    FACTORY_RAW_RACKS.forEach((rack) => {
      const item = inventory[rack.code] || { quantity: 0 };
      add(rack.x + rack.y + 0.5, () => fDrawStockStation(ctx, t, rack.code, rack.x, rack.y, num(item.quantity, 0)));
    });
    FACTORY_PRODUCT_PALLETS.forEach((pal) => {
      const item = inventory[pal.code] || { quantity: 0 };
      add(pal.x + pal.y + 0.5, () => fDrawProductPallet(ctx, t, pal.code, pal.x, pal.y, num(item.quantity, 0)));
    });
    FACTORY_DESKS.forEach((desk) => add(desk.x + desk.y + 1.0, () => fDrawDesk(ctx, t, desk, snap)));
    FACTORY_MACHINES.forEach((m) => add(m.x + m.y + 1.2, () => fDrawMachine(ctx, t, m, snap)));
    add(7.0 + 0.35 + 0.1, () => fDrawOracle(ctx, t, snap));
    add(11.4 + 7.7 + 1.1, () => fDrawDock(ctx, t, snap));
    const activeTruck = factoryApp.truck;
    const truckX = activeTruck ? activeTruck.x : FACTORY_TRUCK_START.x;
    const truckY = activeTruck ? activeTruck.y : FACTORY_TRUCK_START.y;
    add(truckX + truckY + 1.55, () => {
      ctx.save();
      if (activeTruck) ctx.globalAlpha = activeTruck.alpha ?? 1;
      fDrawTruck(ctx, t, truckX, truckY, {
        loaded: Boolean(activeTruck),
        product: activeTruck ? activeTruck.product : 'V1',
        qty: activeTruck ? activeTruck.qty : 1,
        driving: Boolean(activeTruck && activeTruck.phase === 'drive')
      });
      ctx.restore();
    });
    ROLE_ORDER.forEach((role) => {
      const ch = factoryApp.chars[role];
      if (!ch) return;
      add(ch.x + ch.y + 0.7, () => fDrawCharacter(ctx, t, role, ch, snap));
    });
    drawables.sort((a, b) => a.depth - b.depth);
    drawables.forEach((item) => item.fn());
    fDrawParticles(ctx);
    if (snap?.config?.protocol === 'stress_test') {
      ROLE_ORDER.forEach((role, idx) => {
        const ch = factoryApp.chars[role];
        if (!ch || role === 'MJ') return;
        const sp = fProject(ch.x, ch.y, 0);
        const phase = ch.phase || idx * 1.3;
        for (let d = 0; d < 2; d += 1) {
          const cycle = (t * 2.2 + phase + d * 0.5) % 1;
          const dx = d === 0 ? -11 - cycle * 4 : 11 + cycle * 4;
          const dy = -48 + cycle * 16;
          ctx.save();
          ctx.globalAlpha = Math.max(0, 1 - cycle * 0.9);
          ctx.fillStyle = '#5ac8fa';
          ctx.beginPath();
          ctx.moveTo(sp.x + dx, sp.y + dy - 4);
          ctx.quadraticCurveTo(sp.x + dx + 3.2, sp.y + dy + 1, sp.x + dx, sp.y + dy + 3.2);
          ctx.quadraticCurveTo(sp.x + dx - 3.2, sp.y + dy + 1, sp.x + dx, sp.y + dy - 4);
          ctx.fill();
          ctx.restore();
        }
      });
    }
    ctx.restore();
    if (snap?.config?.protocol === 'stress_test') {
      const pulse = 0.5 + 0.5 * Math.sin(t * 8.5);
      ctx.save();
      const grad = ctx.createRadialGradient(w * 0.5, 42, 4, w * 0.5, 42, 130 + pulse * 40);
      grad.addColorStop(0, `rgba(255, 59, 48, ${0.32 + pulse * 0.28})`);
      grad.addColorStop(1, 'rgba(255, 59, 48, 0)');
      ctx.fillStyle = grad;
      ctx.fillRect(w * 0.5 - 180, 0, 360, 190);
      const bx = w * 0.5 - 64;
      const by = 18;
      ctx.fillStyle = `rgba(48, 8, 8, ${0.85})`;
      ctx.strokeStyle = `rgba(255, 75, 65, ${0.55 + pulse * 0.45})`;
      ctx.lineWidth = 1.6;
      fRoundRectPath(ctx, bx, by, 128, 28, 14);
      ctx.fill();
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(bx + 17, by + 14, 6.5, 0, Math.PI * 2);
      ctx.fillStyle = pulse > 0.5 ? '#ff3b30' : '#ff9500';
      ctx.shadowColor = ctx.fillStyle;
      ctx.shadowBlur = 12 + pulse * 8;
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.fillStyle = '#ffe5e3';
      ctx.font = '800 11px system-ui, sans-serif';
      ctx.textBaseline = 'middle';
      ctx.fillText('STRESS TEST', bx + 32, by + 14.5);
      ctx.restore();
    }
    fDrawOrderBoard(ctx, t, snap, w, h);
  }

  function fUpdateHud(snap) {
    const el = document.getElementById('factoryStats');
    if (!el) return;
    const st = stateRow();
    const m = metrics();
    const rt = runtime();
    const inv = fInventoryMap(snap);
    const active = rt.active_agent;
    const activeLabel = active ? fRoleLabel(active, snap) : '—';
    const machines = (snap && snap.machines) || [];
    const okCount = machines.filter((row) => row.status === 'OK').length;
    const stockTxt = `A ${num(inv.ACIER && inv.ACIER.quantity, 0)} · C ${num(inv.CUIVRE && inv.CUIVRE.quantity, 0)} · Ti ${num(inv.TITANE && inv.TITANE.quantity, 0)}`;
    const sig = `${st.current_turn}|${m.cash}|${active}|${okCount}|${stockTxt}`;
    if (el.dataset.sig === sig) return;
    el.dataset.sig = sig;
    el.innerHTML = `
      <span class="factory-stat">Tour <strong>${num(st.current_turn, 1)}/${num(st.max_turns, 30)}</strong></span>
      <span class="factory-stat">Trésorerie <strong>${esc(eur(m.cash, 0))}</strong></span>
      <span class="factory-stat">Actif <strong>${esc(activeLabel)}</strong></span>
      <span class="factory-stat">CNC OK <strong>${okCount}/${machines.length || 3}</strong></span>
      <span class="factory-stat">Stock <strong>${esc(stockTxt)}</strong></span>`;
  }

  function fBuildLegend(snap) {
    const el = document.getElementById('factoryLegend');
    if (!el) return;
    const roles = ['DIRECTEUR', 'COMPTABLE', 'VENDEUR', 'KARIM', 'LUCAS', 'SOPHIE', 'MJ'];
    const items = ['ACIER', 'CUIVRE', 'TITANE', 'V1', 'G2', 'T3'];
    el.innerHTML = roles.map((r) =>
      `<span><i style="background:${FCOL.role[r]};color:${FCOL.role[r]}"></i>${esc(fRoleLabel(r, snap).split(' ')[0])}</span>`
    ).join('') + '<span style="width:8px"></span>' + items.map((code) =>
      `<span><i style="background:${ITEM_COLORS[code] || '#9fb3cc'};color:${ITEM_COLORS[code] || '#9fb3cc'}"></i>${esc(code)}</span>`
    ).join('');
  }

  function fFeedEvents(snap) {
    const timeline = Array.isArray(snap && snap.timeline) ? snap.timeline : [];
    return timeline.filter((ev) => !FACTORY_FEED_SKIP.has(ev.kind));
  }

  function fFeedItemHtml(ev, snap) {
    const actor = ev.actor || 'SYSTEME';
    const meta = roleMeta(actor);
    const kind = ev.kind || 'info';
    const kindLabel = KIND_LABELS[kind] || kind;
    const sev = severityClass(ev.severity);
    const title = String(ev.title || kindLabel || 'Événement');
    const detail = String(ev.detail || '').replace(/\s+/g, ' ').trim();
    const text = detail || title;
    const metaTxt = `T${esc(ev.turn ?? '')}${ev.phase ? ` · P${esc(ev.phase)}` : ''}`;
    return `<div class="factory-feed-item sev-${sev} ${roleClass(actor)}" data-feed-id="${esc(ev.id)}" title="Cliquer pour plier/déplier">
      ${avatarHtml(actor)}
      <div class="ff-body">
        <div class="ff-top">
          <span class="ff-actor">${esc(meta.label || actor)}</span>
          <span class="ff-kind">${esc(kindLabel)}</span>
          <span class="ff-meta">${metaTxt}</span>
        </div>
        <div class="ff-title">${esc(title)}</div>
        <div class="ff-text">${esc(text)}</div>
      </div>
    </div>`;
  }

  function fUpdateFeedCount() {
    const countEl = document.getElementById('factoryFeedCount');
    if (countEl) countEl.textContent = `${factoryApp.feedCount} éch.`;
  }

  function fInitFactoryFeed(snap) {
    const list = document.getElementById('factoryFeedList');
    if (!list) return;
    const events = fFeedEvents(snap).slice(0, 70).reverse();
    list.innerHTML = events.length
      ? events.map((ev) => fFeedItemHtml(ev, snap)).join('')
      : '<div class="factory-feed-empty">Aucun échange pour le moment.<br>Lancez la simulation pour voir les agents discuter.</div>';
    factoryApp.feedLastId = events.reduce((m, ev) => Math.max(m, num(ev.id)), 0);
    factoryApp.feedCount = events.length;
    fUpdateFeedCount();
    requestAnimationFrame(() => { list.scrollTop = list.scrollHeight; });
  }

  function fUpdateFactoryFeed(snap) {
    const list = document.getElementById('factoryFeedList');
    if (!list) return;
    const timeline = Array.isArray(snap && snap.timeline) ? snap.timeline : [];
    let maxId = 0;
    timeline.forEach((ev) => { maxId = Math.max(maxId, num(ev.id)); });
    if (factoryApp.feedLastId !== null && maxId < factoryApp.feedLastId) {
      fInitFactoryFeed(snap);
      return;
    }
    if (factoryApp.feedLastId === null) {
      fInitFactoryFeed(snap);
      return;
    }
    const fresh = timeline
      .filter((ev) => num(ev.id) > factoryApp.feedLastId && !FACTORY_FEED_SKIP.has(ev.kind))
      .sort((a, b) => num(a.id) - num(b.id))
      .slice(-12);
    if (!fresh.length) return;
    const nearBottom = list.scrollHeight - list.scrollTop - list.clientHeight < 70;
    fresh.forEach((ev) => {
      const holder = document.createElement('div');
      holder.innerHTML = fFeedItemHtml(ev, snap);
      if (holder.firstElementChild) list.appendChild(holder.firstElementChild);
    });
    factoryApp.feedLastId = Math.max(factoryApp.feedLastId, num(fresh[fresh.length - 1].id));
    while (list.children.length > 120) list.removeChild(list.firstElementChild);
    factoryApp.feedCount = list.children.length;
    fUpdateFeedCount();
    if (nearBottom) requestAnimationFrame(() => { list.scrollTop = list.scrollHeight; });
  }

  function fResizeCanvas() {
    if (!factoryApp.canvas) return;
    const rect = factoryApp.canvas.getBoundingClientRect();
    factoryApp.width = Math.max(320, rect.width);
    factoryApp.height = Math.max(240, rect.height);
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    factoryApp.dpr = dpr;
    factoryApp.canvas.width = Math.round(factoryApp.width * dpr);
    factoryApp.canvas.height = Math.round(factoryApp.height * dpr);
  }

  function fInitState(snap) {
    factoryApp.chars = {};
    ROLE_ORDER.forEach((role) => {
      const home = FACTORY_HOMES[role];
      factoryApp.chars[role] = { x: home.x, y: home.y, walk: 0, moving: false, phase: Math.random() * 6.28 };
    });
    factoryApp.fx = [];
    factoryApp.sparks = [];
    factoryApp.smoke = [];
    factoryApp.truck = null;
    factoryApp.truckQueue = [];
    factoryApp.truckCooldown = 0;
    factoryApp.lastEventId = null;
    factoryApp.hudTimer = 0;
    factoryApp.stars = null;
    factoryApp.feedLastId = null;
    factoryApp.feedCount = 0;
    factoryApp.feedTimer = 0;
    const timeline = (snap && snap.timeline) || [];
    factoryApp.lastEventId = timeline.reduce((m, ev) => Math.max(m, num(ev.id)), 0);
  }

  function fLoop(ts) {
    if (!factoryApp.open) return;
    const ctx = factoryApp.ctx;
    if (!ctx) return;
    const dt = Math.min(0.05, Math.max(0.001, (ts - factoryApp.lastTs) / 1000 || 0.016));
    factoryApp.lastTs = ts;
    const snapData = snap() || {};
    if (!factoryApp.paused) {
      factoryApp.time += dt;
      fUpdateFactory(dt, snapData);
      factoryApp.hudTimer += dt;
      if (factoryApp.hudTimer > 0.28) {
        factoryApp.hudTimer = 0;
        fUpdateHud(snapData);
      }
      factoryApp.feedTimer += dt;
      if (factoryApp.feedTimer > 0.2) {
        factoryApp.feedTimer = 0;
        fUpdateFactoryFeed(snapData);
      }
    }
    fDrawScene(ctx, factoryApp.width, factoryApp.height, factoryApp.dpr, factoryApp.time, snapData);
    factoryApp.raf = requestAnimationFrame(fLoop);
  }

  function openFactory() {
    const overlay = document.getElementById('factoryOverlay');
    if (!overlay) return;
    if (factoryApp.open) return;
    if (state.modalOpen) closeModal();
    overlay.hidden = false;
    factoryApp.open = true;
    factoryApp.canvas = document.getElementById('factoryCanvas');
    factoryApp.ctx = factoryApp.canvas ? factoryApp.canvas.getContext('2d') : null;
    factoryApp.lastTs = performance.now();
    factoryApp.hudTimer = 0;
    fInitState(snap() || {});
    fInitFactoryFeed(snap() || {});
    fResizeCanvas();
    fBuildLegend(snap() || {});
    fUpdateHud(snap() || {});
    document.body.classList.add('factory-overlay-open');
    window.addEventListener('resize', fResizeCanvas);
    factoryApp.raf = requestAnimationFrame(fLoop);
  }

  function closeFactory() {
    const overlay = document.getElementById('factoryOverlay');
    if (!overlay) return;
    overlay.hidden = true;
    factoryApp.open = false;
    if (factoryApp.raf) cancelAnimationFrame(factoryApp.raf);
    factoryApp.raf = null;
    window.removeEventListener('resize', fResizeCanvas);
    if (!state.modalOpen) document.body.classList.remove('factory-overlay-open');
  }

  // ------------------------------------------------------------------ event listeners
  function bindEvents() {
    $('#btnMain').addEventListener('click', handleMain);
    $('#btnStep').addEventListener('click', handleStep);
    $('#btnReset').addEventListener('click', openResetConfirm);
    $('#btnSettings').addEventListener('click', openSettings);
    const btnFactoryIcon = $('#btnFactoryIcon');
    if (btnFactoryIcon) btnFactoryIcon.innerHTML = icon('factory', 15);
    $('#btnFactory')?.addEventListener('click', openFactory);
    $('#factoryCloseBtn')?.addEventListener('click', closeFactory);
    $('#factoryOverlay')?.addEventListener('click', (event) => {
      if (event.target === $('#factoryOverlay')) closeFactory();
    });
    $('#factoryFeedList')?.addEventListener('click', (event) => {
      const item = event.target.closest('.factory-feed-item');
      if (item) item.classList.toggle('expanded');
    });
    const modeSelect = $('#modeSelect');
    if (modeSelect) {
      modeSelect.addEventListener('change', () => requestModeSwitch(modeSelect.value));
    }
    $('#ollamaPill').addEventListener('click', () => checkHealth(true, false));
    $('#delaySelect').addEventListener('change', () => { state.delayTouched = true; });
    $('#autoScrollToggle').addEventListener('change', (event) => {
      state.autoScroll = event.target.checked;
      if (state.autoScroll) {
        const feed = $('#feed');
        if (feed) feed.scrollTop = feed.scrollHeight;
      }
    });
    const feed = $('#feed');
    feed.addEventListener('scroll', () => {
      if (!state.autoScroll) return;
      if (state.scrollCheckTimer) clearTimeout(state.scrollCheckTimer);
      state.scrollCheckTimer = setTimeout(() => {
        state.scrollCheckTimer = null;
        if (!state.autoScroll) return;
        const nearBottom = feed.scrollHeight - feed.scrollTop - feed.clientHeight < 40;
        if (!nearBottom) {
          state.autoScroll = false;
          const toggle = $('#autoScrollToggle');
          if (toggle) toggle.checked = false;
        }
      }, 180);
    }, { passive: true });
    $('#feedFilters').addEventListener('click', (event) => {
      const filterBtn = event.target.closest('[data-filter]');
      if (filterBtn) {
        state.feedFilter = filterBtn.dataset.filter;
        renderFeed();
        return;
      }
      if (event.target.closest('[data-clear-actor]')) {
        state.feedActor = null;
        renderFeed();
        renderAgents();
      }
    });
    $('#agentsCard').addEventListener('click', (event) => {
      const card = event.target.closest('[data-agent]');
      if (!card) return;
      const role = card.dataset.agent;
      state.feedActor = state.feedActor === role ? null : role;
      renderFeed();
      renderAgents();
      if (state.feedActor) {
        const feedEl = $('#feed');
        if (feedEl) feedEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    });
    $('#tabs').addEventListener('click', (event) => {
      const btn = event.target.closest('[data-tab]');
      if (!btn) return;
      const tab = btn.dataset.tab;
      if (state.tab === tab) return;
      state.tab = tab;
      renderTabs();
      renderTabContent();
      if (tab === 'autopsie') ensureReport();
      else if (tab === 'protocoles') loadHistory(true);
    });
    $('#tabContent').addEventListener('click', (event) => {
      if (event.target.closest('[data-action="refresh-report"]')) loadReport(true);
      if (event.target.closest('[data-action="refresh-history"]')) loadHistory(true);
    });
    $('#outcomeBanner').addEventListener('click', (event) => {
      const btn = event.target.closest('[data-action]');
      if (!btn) return;
      const action = btn.dataset.action;
      if (action === 'dismiss-benchmark') {
        try { localStorage.setItem('fabSimDismissedBenchmark', String(runtime().benchmark?.benchmark_id || '')); } catch (_) {}
        renderOutcome();
        return;
      }
      if (action === 'open-autopsy' || action === 'open-protocols' || action === 'open-benchmark') {
        state.tab = action === 'open-autopsy' ? 'autopsie' : 'protocoles';
        renderTabs();
        renderTabContent();
        if (state.tab === 'autopsie') ensureReport();
        else loadHistory(true);
        const el = $('#explorerCard');
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else if (action === 'open-reset') {
        openResetConfirm();
      }
    });
    $('#modalClose').addEventListener('click', closeModal);
    $('#modalOverlay').addEventListener('click', (event) => {
      if (event.target === $('#modalOverlay')) { closeModal(); return; }
      const btn = event.target.closest('[data-modal]');
      if (btn) handleModalAction(btn.dataset.modal);
    });
    document.addEventListener('keydown', (event) => {
      if (event.key !== 'Escape') return;
      if (factoryApp.open) { closeFactory(); return; }
      if (state.modalOpen) closeModal();
    });
  }

  // ------------------------------------------------------------------ boot
  async function init() {
    bindEvents();
    connectSSE();
    await refreshState();
    checkHealth(false, true);
    setInterval(() => {
      if (!state.sseConnected) refreshState();
      else if (state.snapshot && isBusy()) scheduleRefresh(400);
    }, 2500);
    setInterval(() => checkHealth(false, true), 30000);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
