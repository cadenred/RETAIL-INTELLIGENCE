const API = (window.API_BASE || 'https://retail-intelligence-api-h05i.onrender.com').replace(/\/$/, '');

let trendChart, productChart, overview;

const $ = id => document.getElementById(id);
const money = n => new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'GBP', maximumFractionDigits: 2 }).format(Number(n || 0));
const number = n => Number(n || 0).toLocaleString('en-GB');
const percent = n => `${(Number(n || 0) * 100).toFixed(2)}%`;
const store = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };

async function get(path, timeoutMs = 30000) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
        const response = await fetch(API + path, {
            method: 'GET',
            headers: { 'Accept': 'application/json' },
            signal: controller.signal
        });
        if (!response.ok) {
            const detail = await response.text();
            throw new Error(`API ${response.status}: ${detail.slice(0, 500)}`);
        }
        return await response.json();
    } catch (error) {
        if (error.name === 'AbortError') {
            throw new Error(`The request to ${path} timed out. The backend may still be processing it.`);
        }
        if (error instanceof TypeError) {
            throw new Error(`Could not reach the API at ${API}. Check the Render service and browser CORS settings.`);
        }
        throw error;
    } finally {
        clearTimeout(timer);
    }
}

/* ---------- screens ---------- */
const VIEWS = {
    overview: ['Overview', 'Sales and customer activity at a glance'],
    sales: ['Sales analytics', 'Which products bring in the most revenue'],
    mining: ['Data mining', 'Buying patterns and customer segments'],
    quality: ['Data quality', 'Where the data comes from and how complete it is']
};

function show() {
    const name = VIEWS[location.hash.slice(1)] ? location.hash.slice(1) : 'overview';
    document.querySelectorAll('.view').forEach(v => v.classList.toggle('active', v.id === 'v-' + name));
    document.querySelectorAll('[data-view]').forEach(a => a.classList.toggle('active', a.dataset.view === name));
    $('title').textContent = VIEWS[name][0];
    $('subtitle').textContent = VIEWS[name][1];
    window.scrollTo(0, 0);
    trendChart?.resize();
    productChart?.resize();
}
addEventListener('hashchange', show);

/* ---------- theme + sidebar ---------- */
function applyTheme(t) {
    document.documentElement.dataset.theme = t;
    $('theme').querySelector('use').setAttribute('href', t === 'dark' ? '#i-sun' : '#i-moon');
    store('theme', t);
    if (overview) drawCharts();
}
$('theme').onclick = () => applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');

$('menu').onclick = () => {
    const closed = document.documentElement.classList.toggle('nav-closed');
    store('nav', closed ? 'closed' : 'open');
    setTimeout(() => { trendChart?.resize(); productChart?.resize(); }, 320);
};

/* ---------- charts ---------- */
const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const gbp = v => '£' + Number(v).toLocaleString('en-GB');

function drawCharts() {
    Chart.defaults.font.family = "'Outfit', system-ui, sans-serif";
    Chart.defaults.color = css('--muted');
    const grid = { color: css('--grid') };
    const accent = css('--accent');

    trendChart?.destroy();
    trendChart = new Chart($('trend'), {
        type: 'line',
        data: {
            labels: overview.monthly_sales.map(x => `${x.month_name} ${x.year}`),
            datasets: [{
                label: 'Revenue (GBP)',
                data: overview.monthly_sales.map(x => x.revenue),
                borderColor: accent, backgroundColor: accent + '26',
                fill: true, tension: 0.35, pointRadius: 3, pointBackgroundColor: accent
            }]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { x: { grid: { display: false } }, y: { grid, ticks: { callback: gbp } } }
        }
    });

    productChart?.destroy();
    productChart = new Chart($('products'), {
        type: 'bar',
        data: {
            labels: overview.top_products.map(x => x.product_name),
            datasets: [{ label: 'Revenue (GBP)', data: overview.top_products.map(x => x.revenue), backgroundColor: accent, borderRadius: 8 }]
        },
        options: {
            indexAxis: 'y', responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { x: { grid, ticks: { callback: gbp } }, y: { grid: { display: false } } }
        }
    });
}

/* ---------- data ---------- */
async function load() {
    try {
        overview = await get('/api/overview');
        const k = overview.kpis;

        $('kpis').innerHTML = [
            ['Revenue (GBP)', money(k.revenue), 'hot'],
            ['Invoices', number(k.invoices)],
            ['Customers', number(k.customers)],
            ['Products', number(k.products)]
        ].map(([label, value, cls]) =>
            `<article class="${cls || ''}"><small>${label}</small><strong>${value}</strong></article>`).join('');

        $('rank').innerHTML = overview.top_products.map(p =>
            `<li><span>${p.product_name}</span><span>${money(p.revenue)}</span></li>`).join('');

        drawCharts();
    } catch (error) {
        console.error(error);
        alert('Could not load dashboard. ' + error.message);
    }
}

async function mine() {
    const button = $('mine');
    const label = button.querySelector('.label');
    label.textContent = 'Analysing… this may take a little while';
    button.disabled = true;

    try {
        // Mining is heavier than dashboard reads; allow up to 3 minutes in the browser.
        const data = await get('/api/mining', 180000);
        const basket = data.market_basket;
        const clustering = data.customer_segmentation;

        $('rules').innerHTML = basket.rules.length
            ? basket.rules.map(r => `
                <tr>
                    <td>${r.antecedents.join(', ')}</td>
                    <td>${r.consequents.join(', ')}</td>
                    <td>${percent(r.support)}</td>
                    <td>${percent(r.confidence)}</td>
                    <td><b>${Number(r.lift).toFixed(2)}</b></td>
                </tr>`).join('')
            : '<tr><td colspan="5">No rules found at the current thresholds.</td></tr>';

        $('basket-info').innerHTML = `
            <span><b>${number(basket.transactions)}</b> transactions</span>
            <span><b>${basket.candidate_products}</b> of ${basket.candidate_limit} candidate products</span>
            <span>Maximum itemset length <b>${basket.max_itemset_length ?? 3}</b></span>
            <span>Min. support <b>${percent(basket.min_support)}</b></span>
            <span>Min. confidence <b>${percent(basket.min_confidence)}</b></span>`;

        $('silhouette').textContent =
            `${number(clustering.customers)} customers in ${clustering.cluster_count} clusters. ` +
            `Silhouette score: ${clustering.silhouette_score ?? 'unavailable'}.`;

        const segments = [...clustering.segments].sort((a, b) => b.total_revenue - a.total_revenue);
        $('segments').innerHTML = segments.map((s, i) => `
            <div class="segment ${i === 0 ? 'hot' : ''}">
                <strong>${s.name}<span class="pill">${number(s.customers)} customers</span></strong>
                <p>${s.description}</p>
                <small>Average recency: ${s.avg_recency_days} days<br>
                Average orders: ${s.avg_orders}<br>
                Average spend: ${money(s.avg_spend)}<br>
                Historical revenue: ${money(s.total_revenue)}</small>
                <p><b>Suggested strategy:</b> ${s.strategy}</p>
            </div>`).join('');

        $('cluster-evaluation').innerHTML = `
            <h4>Cluster-count evaluation</h4>
            <p class="note">Candidate cluster counts compared by silhouette score. Higher means better-defined clusters.</p>
            <div class="table-wrap"><table style="min-width:0">
                <thead><tr><th>Clusters (K)</th><th>Silhouette score</th></tr></thead>
                <tbody>${clustering.candidate_scores.map(c => `
                    <tr><td>${c.k}</td><td>${c.silhouette_score}${c.k === clustering.selected_k ? ' <b>· selected</b>' : ''}</td></tr>`).join('')}
                </tbody>
            </table></div>`;

        $('mining-info').innerHTML = `
            <p><b>Apriori:</b> ${basket.rules.length} association rules returned.</p>
            <p><b>K-means:</b> ${clustering.cluster_count} clusters selected from candidate values.</p>`;
    } catch (error) {
        console.error(error);
        alert('Mining failed: ' + error.message);
    } finally {
        label.textContent = 'Run analysis';
        button.disabled = false;
    }
}


async function quality() {
    try {
        // Allow the quality report up to 3 minutes, like data mining.
        const q = await get('/api/data-quality', 180000);

        const row = (k, v) => `<div><dt>${k}</dt><dd>${v}</dd></div>`;

        $('quality-data').innerHTML = `<dl>
            ${row('Source', q.source_file)}
            ${row('Rows', number(q.rows))}
            ${row('Columns', q.columns.join(', '))}
            ${row('Duplicate invoice/product rows', number(q.duplicate_invoice_product_rows))}
            ${row('Missing values', Object.entries(q.missing_values).map(([k, v]) => `${k}: ${number(v)}`).join(', '))}
            ${row('Currency', 'GBP (£)')}
            ${row('Source period', 'December 2010 – December 2011')}
            ${row('Dataset', 'UCI Online Retail (UK). Findings describe this dataset only.')}
        </dl>`;
    } catch (error) {
        console.error('Data quality error:', error);
        $('quality-data').textContent =
            'Unable to load quality report: ' + error.message;
    }
}


document.querySelectorAll('[data-refresh]').forEach(b => b.onclick = () => { load(); quality(); });
$('mine').onclick = mine;

applyTheme(document.documentElement.dataset.theme);
show();
load();
quality();
