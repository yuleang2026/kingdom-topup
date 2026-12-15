/* Shared Admin Panel controller parameterized by window.PANEL_MODE ('manual' | 'auto'). */
const BACKEND_URL = window.location.origin.replace(/\/+$/, '');
const PANEL_MODE = window.PANEL_MODE || 'manual';

let cachedDashboard = null;
let pollTimer = null;
let seenAlertKeys = new Set();
let activeEditSlug = null;

function escEl(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined && text !== null) el.textContent = String(text);
  return el;
}

async function checkAuth() {
  const res = await fetch(`${BACKEND_URL}/api/admin/me`);
  const data = await res.json();
  if (data.logged_in) showDashboard();
  else showLogin();
}

function showLogin() {
  clearInterval(pollTimer);
  document.getElementById('loginView').classList.remove('hidden');
  document.getElementById('dashboardView').classList.add('hidden');
  document.getElementById('logoutBtn').classList.add('hidden');
}

function showDashboard() {
  document.getElementById('loginView').classList.add('hidden');
  document.getElementById('dashboardView').classList.remove('hidden');
  document.getElementById('logoutBtn').classList.remove('hidden');
  loadDashboard();
  clearInterval(pollTimer);
  pollTimer = setInterval(loadDashboard, 12000);
}

async function logout() {
  await fetch(`${BACKEND_URL}/api/admin/logout`, { method: 'POST' });
  showLogin();
}

function showAdminTab(tabName) {
  ['orders', 'games', 'design', 'finance', 'settings'].forEach(name => {
    const sec = document.getElementById(`section-${name}`);
    const btn = document.getElementById(`nav-${name}`);
    if (sec) sec.classList.toggle('hidden', name !== tabName);
    if (btn) {
      btn.className = name === tabName
        ? 'px-4 py-2 rounded-xl text-sm font-bold bg-amber-500 text-white shadow'
        : 'px-4 py-2 rounded-xl text-sm font-bold bg-white text-amber-900 border border-amber-200 hover:bg-amber-50';
    }
  });
}

function renderSummary(s) {
  document.getElementById('statMoneyIn').textContent = `$${Number(s.money_in).toFixed(2)}`;
  document.getElementById('statMoneyOut').textContent = `$${Number(s.money_out).toFixed(2)}`;
  const profitEl = document.getElementById('statProfit');
  const net = Number(s.net_profit);
  profitEl.textContent = `${net < 0 ? '-' : ''}$${Math.abs(net).toFixed(2)}`;
  profitEl.className = net >= 0 ? 'text-2xl sm:text-3xl font-bold text-emerald-600 mt-1' : 'text-2xl sm:text-3xl font-bold text-red-600 mt-1';

  const countEl = document.getElementById('statOrdersCount');
  if (countEl) countEl.textContent = `${s.paid_orders} Paid`;

  const alertCount = (s.error_orders || 0) + (s.delayed_orders || 0);
  const alertEl = document.getElementById('statAlerts');
  if (alertEl) {
    alertEl.textContent = alertCount;
    alertEl.className = alertCount > 0 ? 'text-2xl sm:text-3xl font-bold text-red-600 mt-1' : 'text-2xl sm:text-3xl font-bold text-gray-500 mt-1';
  }

  const apiEl = document.getElementById('statApi');
  if (apiEl && cachedDashboard) {
    apiEl.textContent = cachedDashboard.auto_api_configured ? 'Connected ✅' : 'Not Configured ⚠️';
    apiEl.className = cachedDashboard.auto_api_configured ? 'text-base font-bold text-emerald-700 mt-2' : 'text-base font-bold text-orange-600 mt-2';
  }
}

function renderOrders() {
  if (!cachedDashboard) return;
  const filter = document.getElementById('statusFilter').value;
  const query = (document.getElementById('orderSearch')?.value || '').trim().toLowerCase();
  const tbody = document.getElementById('ordersBody');
  const emptyEl = document.getElementById('ordersEmpty');
  tbody.innerHTML = '';

  const filtered = (cachedDashboard.orders || []).filter(o => {
    if (query) {
      const hay = `${o.transaction_id} ${o.player_id} ${o.zone_id} ${o.game} ${o.item_name} ${o.md5_hash}`.toLowerCase();
      if (!hay.includes(query)) return false;
    }
    if (filter === 'ALL') return true;
    if (filter === 'PENDING') return o.status === 'PENDING';
    if (filter === 'DONE') return o.status === 'PAID' && (o.fulfillment_status === 'MANUAL_DONE' || o.fulfillment_status === 'AUTO_SUCCESS');
    if (filter === 'ERROR') return o.status === 'PAID' && (o.fulfillment_status === 'AUTO_FAILED_FALLBACK' || o.fulfillment_status === 'ORDER_ERROR');
    if (filter === 'DELAYED') return o.is_delayed;
    if (filter === 'NEEDS_ACTION') return o.status === 'PAID' && (o.fulfillment_status === 'MANUAL_REQUIRED' || o.fulfillment_status === 'AUTO_FAILED_FALLBACK');
    return true;
  });

  if (filtered.length === 0) {
    emptyEl.classList.remove('hidden');
    return;
  }
  emptyEl.classList.add('hidden');

  filtered.forEach(o => {
    const tr = document.createElement('tr');
    tr.className = o.is_delayed ? 'bg-amber-50/70 hover:bg-amber-100/60' : 'hover:bg-amber-50/50';

    tr.appendChild(escEl('td', 'py-3 px-2 text-xs text-gray-500 whitespace-nowrap', o.created_at_str || ''));
    tr.appendChild(escEl('td', 'py-3 px-2 font-semibold text-amber-900', o.game));
    tr.appendChild(escEl('td', 'py-3 px-2 font-mono text-xs', o.zone_id ? `${o.player_id} (${o.zone_id})` : o.player_id));
    tr.appendChild(escEl('td', 'py-3 px-2', o.item_name));
    tr.appendChild(escEl('td', 'py-3 px-2 font-bold text-amber-700', `$${Number(o.amount).toFixed(2)}`));
    tr.appendChild(escEl('td', 'py-3 px-2 text-xs text-emerald-700 font-semibold', `+$${Number(o.profit_amount || 0).toFixed(2)}`));

    const tdStatus = escEl('td', 'py-3 px-2 text-xs font-bold');
    if (o.status !== 'PAID') {
      tdStatus.textContent = o.status;
      tdStatus.className += ' text-gray-500';
    } else if (o.fulfillment_status === 'AUTO_SUCCESS' || o.fulfillment_status === 'MANUAL_DONE') {
      tdStatus.textContent = o.fulfillment_status === 'AUTO_SUCCESS' ? '⚡ Auto Delivered' : '✅ Done';
      tdStatus.className += ' text-emerald-700';
    } else if (o.fulfillment_status === 'AUTO_FAILED_FALLBACK' || o.fulfillment_status === 'ORDER_ERROR') {
      tdStatus.textContent = `❌ ${o.error_message || o.fulfillment_note || 'Order Error'}`;
      tdStatus.className += ' text-red-600';
    } else if (o.is_delayed) {
      tdStatus.textContent = `⏰ Delayed (${Math.floor((o.age_seconds || 0) / 60)}m)`;
      tdStatus.className += ' text-red-600';
    } else {
      tdStatus.textContent = '⏳ Needs Top-Up';
      tdStatus.className += ' text-orange-600';
    }
    tr.appendChild(tdStatus);

    const tdAction = escEl('td', 'py-3 px-2 whitespace-nowrap space-x-1');
    if (o.status === 'PAID' && o.fulfillment_status !== 'MANUAL_DONE' && o.fulfillment_status !== 'AUTO_SUCCESS') {
      if (PANEL_MODE === 'auto') {
        const retryBtn = escEl('button', 'bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold px-2.5 py-1 rounded-lg', 'Retry API');
        retryBtn.type = 'button';
        retryBtn.onclick = () => retryAutoOrder(o.md5_hash);
        tdAction.appendChild(retryBtn);
      }
      const doneBtn = escEl('button', 'bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold px-2.5 py-1 rounded-lg', 'Mark Done');
      doneBtn.type = 'button';
      doneBtn.onclick = () => markDone(o.md5_hash);
      tdAction.appendChild(doneBtn);

      if (o.fulfillment_status !== 'ORDER_ERROR') {
        const errBtn = escEl('button', 'bg-red-500 hover:bg-red-600 text-white text-xs font-semibold px-2.5 py-1 rounded-lg', 'Error');
        errBtn.type = 'button';
        errBtn.onclick = () => markOrderError(o.md5_hash);
        tdAction.appendChild(errBtn);
      }
    } else {
      tdAction.textContent = '-';
    }
    tr.appendChild(tdAction);
    tbody.appendChild(tr);
  });
}

function renderGamesManager() {
  if (!cachedDashboard) return;
  const listEl = document.getElementById('gamesList');
  if (!listEl) return;
  listEl.innerHTML = '';

  const games = cachedDashboard.games || [];
  games.forEach((g, idx) => {
    const row = escEl('div', 'flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-3 rounded-xl border border-amber-200 bg-white');

    const left = escEl('div', 'flex items-center gap-3');
    const img = document.createElement('img');
    img.src = g.icon;
    img.alt = g.name;
    img.className = 'w-10 h-10 rounded-lg object-contain bg-amber-50';
    left.appendChild(img);

    const info = escEl('div');
    info.appendChild(escEl('p', 'font-bold text-amber-900', g.name));
    info.appendChild(escEl('p', 'text-xs text-gray-500', g.has_packages_in_mode ? `${g.code} • Active in ${PANEL_MODE}` : `${g.code} • No ${PANEL_MODE} packages`));
    left.appendChild(info);

    const right = escEl('div', 'flex flex-wrap items-center gap-2');

    const upBtn = escEl('button', 'px-2.5 py-1 rounded-lg border border-amber-300 text-amber-900 text-xs font-bold hover:bg-amber-50 disabled:opacity-40', '▲');
    upBtn.type = 'button';
    upBtn.disabled = idx === 0;
    upBtn.onclick = () => moveGame(g.slug, 'up');

    const downBtn = escEl('button', 'px-2.5 py-1 rounded-lg border border-amber-300 text-amber-900 text-xs font-bold hover:bg-amber-50 disabled:opacity-40', '▼');
    downBtn.type = 'button';
    downBtn.disabled = idx === games.length - 1;
    downBtn.onclick = () => moveGame(g.slug, 'down');

    const toggleBtn = escEl(
      'button',
      g.enabled
        ? 'px-3 py-1 rounded-lg bg-emerald-600 text-white text-xs font-bold'
        : 'px-3 py-1 rounded-lg bg-gray-300 text-gray-700 text-xs font-bold',
      g.enabled ? 'Enabled' : 'Disabled'
    );
    toggleBtn.type = 'button';
    toggleBtn.onclick = () => toggleGame(g.slug, !g.enabled);

    right.append(upBtn, downBtn, toggleBtn);
    if (g.has_packages_in_mode) {
      const priceBtn = escEl('button', 'px-3 py-1 rounded-lg bg-amber-500 hover:bg-amber-600 text-white text-xs font-bold', 'Edit Prices');
      priceBtn.type = 'button';
      priceBtn.onclick = () => openPriceEditor(g.slug, g.name);
      right.appendChild(priceBtn);
    }

    row.append(left, right);
    listEl.appendChild(row);
  });
}

function renderThemeForm() {
  if (!cachedDashboard || !cachedDashboard.theme) return;
  const t = cachedDashboard.theme;
  document.getElementById('themeStoreName').value = t.store_name || 'KINGDOM TOPUP';
  const logoEl = document.getElementById('themeLogoUrl');
  if (logoEl) logoEl.value = t.logo_url || '';
  const supEl = document.getElementById('themeSupportUrl');
  if (supEl) supEl.value = t.support_url || '';
  const banEl = document.getElementById('themeBannerUrls');
  if (banEl) banEl.value = Array.isArray(t.banner_urls) ? t.banner_urls.join('\n') : '';
  document.getElementById('themePrimary').value = t.primary_color || '#f59e0b';
  document.getElementById('themeAccent').value = t.accent_color || '#fbbf24';
  document.getElementById('themeBg').value = t.bg_color || '#fffbeb';
  document.getElementById('themeCols').value = String(t.grid_cols || 3);
  document.getElementById('themeBanner').checked = t.show_banner !== false;
}

function applyPresetColor(primary, accent, bg) {
  document.getElementById('themePrimary').value = primary;
  document.getElementById('themeAccent').value = accent;
  document.getElementById('themeBg').value = bg;
}

function renderFinanceSection() {
  if (!cachedDashboard) return;
  const s = cachedDashboard.summary;
  document.getElementById('finMoneyIn').textContent = `$${Number(s.money_in).toFixed(2)}`;
  document.getElementById('finOrderCost').textContent = `$${Number(s.order_cost).toFixed(2)}`;
  document.getElementById('finExtraExp').textContent = `$${Number(s.extra_expenses).toFixed(2)}`;
  document.getElementById('finMoneyOut').textContent = `$${Number(s.money_out).toFixed(2)}`;
  document.getElementById('finNetProfit').textContent = `${s.net_profit < 0 ? '-' : ''}$${Math.abs(Number(s.net_profit)).toFixed(2)}`;

  const expList = document.getElementById('expensesBody');
  expList.innerHTML = '';
  (cachedDashboard.expenses || []).forEach(exp => {
    const tr = document.createElement('tr');
    tr.appendChild(escEl('td', 'py-2 px-2 text-xs text-gray-500', exp.created_at_str));
    tr.appendChild(escEl('td', 'py-2 px-2 font-semibold', exp.title));
    tr.appendChild(escEl('td', 'py-2 px-2 text-xs text-gray-600', exp.category));
    tr.appendChild(escEl('td', 'py-2 px-2 font-bold text-red-600', `-$${Number(exp.amount).toFixed(2)}`));
    const tdDel = escEl('td', 'py-2 px-2');
    const delBtn = escEl('button', 'text-xs text-red-600 hover:underline font-semibold', 'Delete');
    delBtn.type = 'button';
    delBtn.onclick = () => deleteExpense(exp.id);
    tdDel.appendChild(delBtn);
    tr.appendChild(tdDel);
    expList.appendChild(tr);
  });

  const dailyBody = document.getElementById('dailyStatsBody');
  if (dailyBody) {
    dailyBody.innerHTML = '';
    (cachedDashboard.daily_stats || []).forEach(d => {
      const tr = document.createElement('tr');
      tr.appendChild(escEl('td', 'py-2 px-2 font-mono text-xs', d.date));
      tr.appendChild(escEl('td', 'py-2 px-2 font-semibold', d.orders));
      tr.appendChild(escEl('td', 'py-2 px-2 text-amber-700 font-bold', `$${Number(d.money_in).toFixed(2)}`));
      tr.appendChild(escEl('td', 'py-2 px-2 text-orange-700', `$${Number(d.cost).toFixed(2)}`));
      tr.appendChild(escEl('td', 'py-2 px-2 text-emerald-700 font-bold', `$${Number(d.profit).toFixed(2)}`));
      dailyBody.appendChild(tr);
    });
  }
}

function renderPromosSection() {
  const tbody = document.getElementById('promosBody');
  if (!tbody || !cachedDashboard) return;
  tbody.innerHTML = '';
  (cachedDashboard.promos || []).forEach(p => {
    const tr = document.createElement('tr');
    tr.appendChild(escEl('td', 'py-2 px-2 font-mono font-bold text-amber-900', p.code));
    const desc = p.discount_type === 'percent' ? `${p.discount_value}% OFF` : `$${Number(p.discount_value).toFixed(2)} OFF`;
    tr.appendChild(escEl('td', 'py-2 px-2 font-semibold', desc));
    const usage = p.max_uses > 0 ? `${p.uses} / ${p.max_uses}` : `${p.uses} / ∞`;
    tr.appendChild(escEl('td', 'py-2 px-2 text-xs', usage));

    const tdAct = escEl('td', 'py-2 px-2 space-x-2');
    const tog = escEl(
      'button',
      p.active ? 'px-2.5 py-1 rounded text-xs font-bold bg-emerald-600 text-white' : 'px-2.5 py-1 rounded text-xs font-bold bg-gray-300 text-gray-700',
      p.active ? 'Active' : 'Paused'
    );
    tog.type = 'button';
    tog.onclick = () => togglePromo(p.code);

    const del = escEl('button', 'text-xs text-red-600 hover:underline font-semibold', 'Delete');
    del.type = 'button';
    del.onclick = () => deletePromo(p.code);

    tdAct.append(tog, del);
    tr.appendChild(tdAct);
    tbody.appendChild(tr);
  });
}

function maybeShowAdminAlertPopup(alerts) {
  if (!alerts) return;
  const errors = alerts.errors || [];
  const delayed = alerts.delayed || [];
  const candidate = errors[0] || delayed[0];
  if (!candidate) return;

  const isErr = errors.length > 0;
  const key = `${candidate.md5_hash}:${candidate.fulfillment_status}:${isErr ? 'err' : 'delay'}`;
  if (seenAlertKeys.has(key)) return;
  seenAlertKeys.add(key);

  const modal = document.getElementById('adminAlertModal');
  if (!modal) return;
  document.getElementById('adminAlertTitle').textContent = isErr
    ? '🚨 Order Error / Crash Alert'
    : '⏰ Delayed Order Alert (> 5 mins)';
  document.getElementById('adminAlertBody').textContent =
    `${candidate.game} • ${candidate.item_name} • Player: ${candidate.player_id}` +
    (candidate.zone_id ? ` (${candidate.zone_id})` : '') +
    ` — ${candidate.error_message || candidate.fulfillment_note || 'Waiting for fulfillment'}`;

  const retryBtn = document.getElementById('adminAlertRetryBtn');
  if (retryBtn) {
    retryBtn.classList.toggle('hidden', PANEL_MODE !== 'auto');
    retryBtn.onclick = async () => {
      modal.classList.add('hidden');
      await retryAutoOrder(candidate.md5_hash);
    };
  }
  document.getElementById('adminAlertDoneBtn').onclick = async () => {
    modal.classList.add('hidden');
    await markDone(candidate.md5_hash);
  };
  document.getElementById('adminAlertErrBtn').onclick = async () => {
    modal.classList.add('hidden');
    await markOrderError(candidate.md5_hash);
  };
  modal.classList.remove('hidden');
}

async function apiAction(url, method = 'POST', body = null) {
  const opts = { method, headers: {} };
  if (body !== null) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(`${BACKEND_URL}${url}`, opts);
  if (res.status === 401) {
    showLogin();
    return null;
  }
  return res;
}

async function markDone(md5Hash) {
  const res = await apiAction(`/api/admin/orders/${encodeURIComponent(md5Hash)}/done`);
  if (res && res.ok) loadDashboard();
}

async function markOrderError(md5Hash) {
  const reason = prompt('Enter error / refund reason:', 'Player ID invalid or refunded');
  if (reason === null) return;
  const res = await apiAction(`/api/admin/orders/${encodeURIComponent(md5Hash)}/error`, 'POST', { note: reason });
  if (res && res.ok) loadDashboard();
}

async function retryAutoOrder(md5Hash) {
  const res = await apiAction(`/api/admin/orders/${encodeURIComponent(md5Hash)}/retry`);
  if (res) {
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) {
      alert('Auto API retry failed: ' + (data.note || data.error || 'Unknown error'));
    }
    loadDashboard();
  }
}

async function toggleGame(slug, enabled) {
  const res = await apiAction('/api/admin/games/toggle', 'POST', { slug, enabled });
  if (res && res.ok) loadDashboard();
}

async function moveGame(slug, direction) {
  const res = await apiAction('/api/admin/games/move', 'POST', { slug, direction });
  if (res && res.ok) loadDashboard();
}

async function saveTheme(e) {
  e.preventDefault();
  const res = await apiAction('/api/admin/theme', 'POST', {
    store_name: document.getElementById('themeStoreName').value,
    logo_url: document.getElementById('themeLogoUrl')?.value || '',
    support_url: document.getElementById('themeSupportUrl')?.value || '',
    banner_urls: document.getElementById('themeBannerUrls')?.value || '',
    primary_color: document.getElementById('themePrimary').value,
    accent_color: document.getElementById('themeAccent').value,
    bg_color: document.getElementById('themeBg').value,
    grid_cols: Number(document.getElementById('themeCols').value),
    show_banner: document.getElementById('themeBanner').checked,
  });
  if (res && res.ok) {
    const msg = document.getElementById('themeSavedMsg');
    msg.classList.remove('hidden');
    setTimeout(() => msg.classList.add('hidden'), 2500);
    loadDashboard();
  }
}

async function createPromo(e) {
  e.preventDefault();
  const res = await apiAction('/api/admin/promos', 'POST', {
    code: document.getElementById('promoCodeInput').value.trim(),
    discount_type: document.getElementById('promoTypeInput').value,
    discount_value: Number(document.getElementById('promoValueInput').value),
    max_uses: Number(document.getElementById('promoMaxUsesInput').value || 0),
  });
  if (res && res.ok) {
    document.getElementById('promoCodeInput').value = '';
    document.getElementById('promoValueInput').value = '';
    document.getElementById('promoMaxUsesInput').value = '';
    loadDashboard();
  } else if (res) {
    const d = await res.json().catch(() => ({}));
    alert(d.error || 'Could not create promo');
  }
}

async function togglePromo(code) {
  const res = await apiAction(`/api/admin/promos/${encodeURIComponent(code)}/toggle`, 'POST');
  if (res && res.ok) loadDashboard();
}

async function deletePromo(code) {
  const res = await apiAction(`/api/admin/promos/${encodeURIComponent(code)}`, 'DELETE');
  if (res && res.ok) loadDashboard();
}

async function testTelegramBot() {
  const out = document.getElementById('telegramTestStatus');
  if (out) {
    out.textContent = 'Sending test...';
    out.className = 'text-xs font-semibold text-amber-700 mt-2';
  }
  const res = await apiAction('/api/admin/test-telegram', 'POST');
  if (!res || !out) return;
  const data = await res.json().catch(() => ({}));
  if (res.ok && data.ok) {
    out.textContent = `✅ ${data.message}`;
    out.className = 'text-xs font-semibold text-emerald-700 mt-2';
  } else {
    out.textContent = `❌ ${data.error || 'Failed to send test alert'}`;
    out.className = 'text-xs font-semibold text-red-600 mt-2';
  }
}

async function changeAdminPassword(e) {
  e.preventDefault();
  const statusEl = document.getElementById('pwChangeStatus');
  const res = await apiAction('/api/admin/change-password', 'POST', {
    current_password: document.getElementById('curPassword').value,
    new_password: document.getElementById('newPassword').value,
  });
  if (!res || !statusEl) return;
  const data = await res.json().catch(() => ({}));
  if (res.ok && data.ok) {
    statusEl.textContent = '✅ Password updated!';
    statusEl.className = 'text-xs font-semibold text-emerald-700';
    document.getElementById('curPassword').value = '';
    document.getElementById('newPassword').value = '';
  } else {
    statusEl.textContent = `❌ ${data.error || 'Failed to update password'}`;
    statusEl.className = 'text-xs font-semibold text-red-600';
  }
  statusEl.classList.remove('hidden');
}

function exportCsvReport() {
  window.location.href = `${BACKEND_URL}/api/admin/export-csv`;
}

async function addExpense(e) {
  e.preventDefault();
  const title = document.getElementById('expTitle').value.trim();
  const amount = Number(document.getElementById('expAmount').value);
  const category = document.getElementById('expCategory').value;
  const res = await apiAction('/api/admin/expenses', 'POST', { title, amount, category });
  if (res && res.ok) {
    document.getElementById('expTitle').value = '';
    document.getElementById('expAmount').value = '';
    loadDashboard();
  }
}

async function deleteExpense(expId) {
  const res = await apiAction(`/api/admin/expenses/${expId}`, 'DELETE');
  if (res && res.ok) loadDashboard();
}

async function openPriceEditor(slug, name) {
  activeEditSlug = slug;
  const res = await apiAction(`/api/admin/packages/${encodeURIComponent(slug)}`, 'GET');
  if (!res || !res.ok) return;
  const data = await res.json();
  document.getElementById('priceModalTitle').textContent = `${name} (${data.mode.toUpperCase()}) Prices`;
  const body = document.getElementById('priceEditorBody');
  body.innerHTML = '';

  (data.packages || []).forEach(pkg => {
    const row = escEl('div', 'grid grid-cols-12 gap-2 items-center py-2 border-b border-amber-100 text-xs');
    row.appendChild(escEl('div', 'col-span-5 font-semibold text-gray-800', pkg.name));

    const sellInput = document.createElement('input');
    sellInput.type = 'number';
    sellInput.step = '0.01';
    sellInput.value = Number(pkg.price).toFixed(2);
    sellInput.className = 'col-span-3 px-2 py-1 border border-amber-300 rounded';

    const costInput = document.createElement('input');
    costInput.type = 'number';
    costInput.step = '0.01';
    costInput.value = Number(pkg.cost || 0).toFixed(2);
    costInput.className = 'col-span-2 px-2 py-1 border border-amber-300 rounded';

    const saveBtn = escEl('button', 'col-span-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-1 rounded', 'Save');
    saveBtn.type = 'button';
    saveBtn.onclick = async () => {
      const r = await apiAction('/api/admin/packages/save', 'POST', {
        slug: activeEditSlug,
        item_code: pkg.code,
        sell_price: Number(sellInput.value),
        cost_price: Number(costInput.value),
      });
      if (r && r.ok) {
        saveBtn.textContent = 'Saved ✓';
        setTimeout(() => { saveBtn.textContent = 'Save'; }, 1200);
      }
    };

    row.append(sellInput, costInput, saveBtn);
    body.appendChild(row);
  });

  document.getElementById('priceModal').classList.remove('hidden');
}

function closePriceModal() {
  document.getElementById('priceModal').classList.add('hidden');
}

async function loadDashboard() {
  const res = await fetch(`${BACKEND_URL}/api/admin/dashboard`);
  if (res.status === 401) return showLogin();
  if (!res.ok) return;
  cachedDashboard = await res.json();
  renderSummary(cachedDashboard.summary);
  renderOrders();
  renderGamesManager();
  renderThemeForm();
  renderFinanceSection();
  renderPromosSection();
  maybeShowAdminAlertPopup(cachedDashboard.alerts);
}

document.addEventListener('DOMContentLoaded', () => {
  const loginForm = document.getElementById('loginForm');
  if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const errEl = document.getElementById('loginError');
      errEl.classList.add('hidden');
      const res = await fetch(`${BACKEND_URL}/api/admin/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: document.getElementById('usernameInput').value.trim(),
          password: document.getElementById('passwordInput').value,
        }),
      });
      if (res.ok) showDashboard();
      else {
        const data = await res.json().catch(() => ({}));
        errEl.textContent = data.error || 'Login failed';
        errEl.classList.remove('hidden');
      }
    });
  }
  const themeForm = document.getElementById('themeForm');
  if (themeForm) themeForm.addEventListener('submit', saveTheme);
  const expForm = document.getElementById('expenseForm');
  if (expForm) expForm.addEventListener('submit', addExpense);
  const promoForm = document.getElementById('promoForm');
  if (promoForm) promoForm.addEventListener('submit', createPromo);
  const pwForm = document.getElementById('passwordForm');
  if (pwForm) pwForm.addEventListener('submit', changeAdminPassword);

  checkAuth();
});
