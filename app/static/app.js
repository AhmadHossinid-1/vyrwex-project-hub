/* Trader Telegram Mini App Core Client */
(function() {
  const tg = window.Telegram ? window.Telegram.WebApp : null;

  if (tg) {
    tg.ready();
    tg.expand();
  }

  let currentUser = null;
  let authToken = null;
  let marketList = [];
  let currentSelectedSymbol = 'BTCUSDT';

  // Utility for haptic feedback inside Telegram
  function triggerHaptic(type = 'impact') {
    if (tg && tg.HapticFeedback) {
      if (type === 'impact') tg.HapticFeedback.impactOccurred('medium');
      else if (type === 'success') tg.HapticFeedback.notificationOccurred('success');
      else if (type === 'error') tg.HapticFeedback.notificationOccurred('error');
    }
  }

  function showToast(msg, isError = false) {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = 'toast';
    if (isError) toast.style.borderColor = '#ef4444';
    toast.textContent = msg;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
  }

  async function apiFetch(endpoint, options = {}) {
    const headers = options.headers || {};
    if (authToken) {
      headers['Authorization'] = `Bearer ${authToken}`;
    }
    headers['Content-Type'] = 'application/json';
    try {
      const res = await fetch(endpoint, { ...options, headers });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'خطای سرور' }));
        throw new Error(err.detail || 'خطا در ارتباط با سرور');
      }
      return await res.json();
    } catch (err) {
      throw err;
    }
  }

  async function initAuth() {
    let initData = '';
    let tgId = 999999;
    let firstName = 'کاربر تریدر';
    let username = 'trader';

    if (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) {
      initData = tg.initData || '';
      const u = tg.initDataUnsafe.user;
      tgId = u.id;
      firstName = u.first_name || firstName;
      username = u.username || username;
    }

    try {
      const data = await apiFetch('/api/auth/telegram', {
        method: 'POST',
        body: JSON.stringify({ init_data: initData, telegram_id: tgId, first_name: firstName, username: username })
      });
      authToken = data.access_token;
      currentUser = data;
      document.getElementById('user-display-name').textContent = data.first_name || 'کاربر تریدر';
      updateHeaderBalance(data.demo_balance);
    } catch (e) {
      console.error('Auth error:', e);
    }
  }

  function updateHeaderBalance(amt) {
    document.getElementById('header-balance').textContent = '$' + Number(amt).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  async function fetchMarkets() {
    try {
      marketList = await apiFetch('/api/markets/tickers');
      renderMarketsList();
      renderRibbon();
      populateSymbolSelects();
      updateTerminalSymbolView();
    } catch (e) {
      console.error(e);
    }
  }

  function renderRibbon() {
    const container = document.getElementById('ticker-ribbon');
    container.innerHTML = '';
    marketList.forEach(m => {
      const item = document.createElement('div');
      item.className = 'ribbon-item';
      const isUp = m.change_24h >= 0;
      item.innerHTML = `
        <span class="ribbon-sym">${m.symbol}</span>
        <span class="ribbon-prc">$${m.price.toLocaleString()}</span>
        <span class="ribbon-chg ${isUp ? 'val-up' : 'val-down'}">${isUp ? '+' : ''}${m.change_24h}%</span>
      `;
      item.onclick = () => selectSymbolForTrading(m.symbol);
      container.appendChild(item);
    });
  }

  function renderMarketsList() {
    const list = document.getElementById('markets-list');
    list.innerHTML = '';
    marketList.forEach(m => {
      const isUp = m.change_24h >= 0;
      const row = document.createElement('div');
      row.className = 'market-row';
      row.innerHTML = `
        <div class="market-col-left">
          <span class="market-col-symbol">${m.symbol}</span>
          <span class="market-col-name">${m.name}</span>
        </div>
        <div class="market-col-right">
          <div class="market-col-price">$${m.price.toLocaleString()}</div>
          <span class="market-col-badge ${isUp ? 'badge-up' : 'badge-down'}">${isUp ? '+' : ''}${m.change_24h}%</span>
        </div>
      `;
      row.onclick = () => {
        triggerHaptic();
        selectSymbolForTrading(m.symbol);
        switchTab('tab-trade');
      };
      list.appendChild(row);
    });
  }

  function populateSymbolSelects() {
    const selects = ['trade-symbol-select', 'alert-symbol-select'];
    selects.forEach(id => {
      const el = document.getElementById(id);
      if (!el || el.options.length > 0) return;
      marketList.forEach(m => {
        const opt = document.createElement('option');
        opt.value = m.symbol;
        opt.textContent = `${m.symbol} (${m.name})`;
        el.appendChild(opt);
      });
    });
  }

  function selectSymbolForTrading(sym) {
    currentSelectedSymbol = sym;
    const sel = document.getElementById('trade-symbol-select');
    if (sel) sel.value = sym;
    updateTerminalSymbolView();
  }

  async function updateTerminalSymbolView() {
    const ticker = marketList.find(m => m.symbol === currentSelectedSymbol);
    if (!ticker) return;
    document.getElementById('terminal-current-price').textContent = '$' + ticker.price.toLocaleString();
    document.getElementById('order-unit').textContent = ticker.symbol.replace('USDT', '');

    renderSparkline(ticker.sparkline);
    updateMarginEstimate();

    // Fetch technical analysis
    try {
      const sig = await apiFetch(`/api/markets/signals/${currentSelectedSymbol}`);
      const overallEl = document.getElementById('signal-overall');
      const signalNames = {
        'STRONG_BUY': '🟢 خرید قوی (Strong Buy)',
        'BUY': '🟢 خرید (Buy)',
        'NEUTRAL': '⚪ خنثی (Neutral)',
        'SELL': '🔴 فروش (Sell)',
        'STRONG_SELL': '🔴 فروش قوی (Strong Sell)'
      };
      overallEl.textContent = signalNames[sig.overall_signal] || sig.overall_signal;
      renderIndicatorDetails(sig);
    } catch (e) {
      console.error(e);
    }
  }

  function renderSparkline(points) {
    const svg = document.getElementById('sparkline-svg');
    if (!points || points.length < 2) return;
    const min = Math.min(...points);
    const max = Math.max(...points);
    const range = (max - min) || 1;
    const width = 300;
    const height = 90;

    const coords = points.map((p, idx) => {
      const x = (idx / (points.length - 1)) * width;
      const y = height - ((p - min) / range) * (height - 15) - 5;
      return `${x},${y}`;
    });

    const polyline = `<polyline fill="none" stroke="#38bdf8" stroke-width="2.5" points="${coords.join(' ')}" />`;
    svg.innerHTML = polyline;
  }

  function renderIndicatorDetails(sig) {
    const box = document.getElementById('indicators-box');
    box.innerHTML = `
      <div class="indicator-grid">
        <div class="indicator-cell"><span class="ind-title">شاخص RSI (14)</span><span class="ind-val">${sig.rsi} (${sig.rsi_status})</span></div>
        <div class="indicator-cell"><span class="ind-title">سیگنال MACD</span><span class="ind-val">${sig.macd_signal}</span></div>
        <div class="indicator-cell"><span class="ind-title">میانگین متحرک (MA20)</span><span class="ind-val">$${sig.ma_20}</span></div>
        <div class="indicator-cell"><span class="ind-title">روند کلی (Trend)</span><span class="ind-val">${sig.trend}</span></div>
        <div class="indicator-cell"><span class="ind-title">سطح حمایت (Support)</span><span class="ind-val">$${sig.support}</span></div>
        <div class="indicator-cell"><span class="ind-title">سطح مقاومت (Resistance)</span><span class="ind-val">$${sig.resistance}</span></div>
      </div>
    `;
  }

  function updateMarginEstimate() {
    const ticker = marketList.find(m => m.symbol === currentSelectedSymbol);
    if (!ticker) return;
    const amt = parseFloat(document.getElementById('order-amount').value) || 0;
    const lev = parseInt(document.getElementById('order-leverage').value) || 1;
    const estMargin = (ticker.price * amt) / lev;
    document.getElementById('order-margin-est').textContent = '$' + estMargin.toLocaleString(undefined, { maximumFractionDigits: 2 });
  }

  async function submitOrder(side) {
    triggerHaptic();
    const amt = parseFloat(document.getElementById('order-amount').value);
    const lev = parseInt(document.getElementById('order-leverage').value);
    if (!amt || amt <= 0) {
      showToast('لطفاً حجم معتبر وارد نمایید.', true);
      return;
    }
    try {
      await apiFetch('/api/trading/order', {
        method: 'POST',
        body: JSON.stringify({ symbol: currentSelectedSymbol, side: side, amount: amt, leverage: lev })
      });
      triggerHaptic('success');
      showToast(`پوزیشن ${side === 'BUY' ? 'خرید' : 'فروش'} با اهرم ${lev}x با موفقیت باز شد.`);
      await loadPortfolio();
    } catch (e) {
      triggerHaptic('error');
      showToast(e.message, true);
    }
  }

  async function loadPortfolio() {
    try {
      const p = await apiFetch('/api/trading/portfolio');
      updateHeaderBalance(p.demo_balance);
      document.getElementById('port-equity').textContent = '$' + p.total_equity.toLocaleString();
      const unPnl = document.getElementById('port-unrealized-pnl');
      unPnl.textContent = (p.unrealized_pnl >= 0 ? '+' : '') + '$' + p.unrealized_pnl.toLocaleString();
      unPnl.className = 'metric-val ' + (p.unrealized_pnl >= 0 ? 'val-up' : 'val-down');
      document.getElementById('port-realized-pnl').textContent = '$' + p.realized_pnl_total.toLocaleString();

      const list = document.getElementById('positions-list');
      list.innerHTML = '';
      if (p.positions.length === 0) {
        list.innerHTML = '<div style="text-align: center; color: #94a3b8; padding: 20px;">هیچ پوزیشن بازی وجود ندارد.</div>';
      } else {
        p.positions.forEach(pos => {
          const item = document.createElement('div');
          item.className = 'position-card';
          const isBuy = pos.side === 'BUY';
          const isProf = pos.unrealized_pnl >= 0;
          item.innerHTML = `
            <div class="position-header">
              <span class="pos-sym">${pos.symbol} (${pos.leverage}x)</span>
              <span class="${isBuy ? 'pos-side-buy' : 'pos-side-sell'}">${isBuy ? 'لانگ (BUY)' : 'شورت (SELL)'}</span>
            </div>
            <div class="pos-details">
              <span>ورود: <strong>$${pos.entry_price}</strong></span>
              <span>فعلی: <strong>$${pos.current_price}</strong></span>
              <span>سود/زیان: <strong class="${isProf ? 'val-up' : 'val-down'}">${isProf ? '+' : ''}$${pos.unrealized_pnl} (${pos.pnl_percentage}%)</strong></span>
            </div>
            <button class="btn-close-pos" onclick="window.closePosition(${pos.id})">بستن پوزیشن</button>
          `;
          list.appendChild(item);
        });
      }

      await loadTradeHistory();
    } catch (e) {
      console.error(e);
    }
  }

  window.closePosition = async function(id) {
    triggerHaptic();
    try {
      await apiFetch(`/api/trading/positions/${id}/close`, { method: 'POST' });
      triggerHaptic('success');
      showToast('پوزیشن با موفقیت بسته شد.');
      await loadPortfolio();
    } catch (e) {
      triggerHaptic('error');
      showToast(e.message, true);
    }
  };

  async function loadTradeHistory() {
    try {
      const hist = await apiFetch('/api/trading/history');
      const list = document.getElementById('trades-history-list');
      list.innerHTML = '';
      if (hist.length === 0) {
        list.innerHTML = '<div style="text-align: center; color: #94a3b8; padding: 10px;">هنوز معامله‌ای ثبت نشده است.</div>';
        return;
      }
      hist.slice(0, 5).forEach(t => {
        const row = document.createElement('div');
        row.className = 'alert-item';
        row.innerHTML = `
          <span>${t.symbol} [${t.side}] - $${t.price}</span>
          <span class="${t.realized_pnl >= 0 ? 'val-up' : 'val-down'}">${t.realized_pnl ? (t.realized_pnl >= 0 ? '+' : '') + '$' + t.realized_pnl : '-'}</span>
        `;
        list.appendChild(row);
      });
    } catch (e) {
      console.error(e);
    }
  }

  async function loadAlerts() {
    try {
      const alerts = await apiFetch('/api/alerts');
      const list = document.getElementById('alerts-list');
      list.innerHTML = '';
      if (alerts.length === 0) {
        list.innerHTML = '<div style="text-align: center; color: #94a3b8; padding: 10px;">هیچ هشداری تنظیم نشده است.</div>';
        return;
      }
      alerts.forEach(a => {
        const row = document.createElement('div');
        row.className = 'alert-item';
        row.innerHTML = `
          <span>${a.symbol} ${a.condition === 'ABOVE' ? '🔼 بالاتر از' : '🔽 پایین‌تر از'} $${a.target_price}</span>
          <span class="${a.is_triggered ? 'alert-status-triggered' : ''}">${a.is_triggered ? 'فعال شد ✅' : 'در انتظار ⏳'}</span>
          <button class="btn-subtle" onclick="window.deleteAlert(${a.id})">حذف</button>
        `;
        list.appendChild(row);
      });
    } catch (e) {
      console.error(e);
    }
  }

  window.deleteAlert = async function(id) {
    triggerHaptic();
    try {
      await apiFetch(`/api/alerts/${id}`, { method: 'DELETE' });
      showToast('هشدار با موفقیت حذف شد.');
      await loadAlerts();
    } catch (e) {
      showToast(e.message, true);
    }
  };

  function switchTab(tabId) {
    document.querySelectorAll('.tab-pane').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
    const targetTab = document.getElementById(tabId);
    if (targetTab) targetTab.classList.add('active');
    const btn = document.querySelector(`[data-tab="${tabId}"]`);
    if (btn) btn.classList.add('active');

    if (tabId === 'tab-portfolio') loadPortfolio();
    if (tabId === 'tab-signals') loadAlerts();
  }

  // Event Listeners
  document.querySelectorAll('.nav-item').forEach(btn => {
    btn.addEventListener('click', () => {
      triggerHaptic();
      switchTab(btn.getAttribute('data-tab'));
    });
  });

  document.getElementById('trade-symbol-select').addEventListener('change', (e) => {
    selectSymbolForTrading(e.target.value);
  });

  document.getElementById('order-amount').addEventListener('input', updateMarginEstimate);
  document.getElementById('order-leverage').addEventListener('input', (e) => {
    document.getElementById('leverage-label').textContent = e.target.value + 'x';
    updateMarginEstimate();
  });

  document.querySelectorAll('.btn-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      document.getElementById('order-amount').value = chip.getAttribute('data-amt');
      updateMarginEstimate();
    });
  });

  document.getElementById('btn-order-buy').addEventListener('click', () => submitOrder('BUY'));
  document.getElementById('btn-order-sell').addEventListener('click', () => submitOrder('SELL'));

  document.getElementById('btn-refresh-markets').addEventListener('click', () => {
    triggerHaptic();
    fetchMarkets();
  });

  document.getElementById('btn-reset-balance').addEventListener('click', async () => {
    triggerHaptic();
    if (confirm('آیا مایلید تمام پوزیشن‌ها بسته شده و موجودی به $10,000 ریست شود؟')) {
      await apiFetch('/api/trading/reset-balance', { method: 'POST' });
      showToast('موجودی حساب ریست شد.');
      await loadPortfolio();
    }
  });

  document.getElementById('btn-create-alert').addEventListener('click', async () => {
    triggerHaptic();
    const sym = document.getElementById('alert-symbol-select').value;
    const cond = document.getElementById('alert-condition-select').value;
    const price = parseFloat(document.getElementById('alert-target-price').value);
    if (!price || price <= 0) {
      showToast('لطفاً قیمت هدف معتبر وارد کنید.', true);
      return;
    }
    try {
      await apiFetch('/api/alerts', {
        method: 'POST',
        body: JSON.stringify({ symbol: sym, condition: cond, target_price: price })
      });
      triggerHaptic('success');
      showToast('هشدار قیمتی ثبت شد.');
      document.getElementById('alert-target-price').value = '';
      await loadAlerts();
    } catch (e) {
      showToast(e.message, true);
    }
  });

  // Initial boot
  (async function() {
    await initAuth();
    await fetchMarkets();
    await loadPortfolio();
    // Periodic ticker update
    setInterval(fetchMarkets, 10000);
  })();
})();
