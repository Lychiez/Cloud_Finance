const config = window.CLOUD_FINANCE_CONFIG || {};
const spendingForm = document.getElementById('spending-form');
const descriptionInput = document.getElementById('description-input');
const spendingInput = document.getElementById('spending-input');
const categorySelect = document.getElementById('category-select');
const spendingList = document.getElementById('spending-list');
const totalSpendingAmount = document.getElementById('total-spending-amount');
const topCategories = document.getElementById('top-categories');
const authStatus = document.getElementById('auth-status');
const signInButton = document.getElementById('sign-in-button');
const signOutButton = document.getElementById('sign-out-button');
const financeApp = document.getElementById('finance-app');
const appMessage = document.getElementById('app-message');
const currency = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
const entryDateFormatter = new Intl.DateTimeFormat('en-US', {
    year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC',
});
const TOKEN_KEY = 'cloudFinanceTokens';
const VERIFIER_KEY = 'cloudFinancePkceVerifier';
const STATE_KEY = 'cloudFinanceOAuthState';
let entries = [];
let tokens = null;

function showMessage(message, isError = false) {
    appMessage.textContent = message;
    appMessage.classList.toggle('error', isError);
}

function configIsReady() {
    return Boolean(config.apiUrl && config.cognitoDomain && config.userPoolClientId && config.cognitoRegion);
}

function redirectUri() {
    return config.redirectUri || `${window.location.origin}/`;
}

function cognitoBaseUrl() {
    const domain = String(config.cognitoDomain || '').replace(/^https?:\/\//, '').replace(/\/$/, '');
    return `https://${domain}.auth.${config.cognitoRegion}.amazoncognito.com`;
}

function randomString(length = 64) {
    const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~';
    const bytes = crypto.getRandomValues(new Uint8Array(length));
    return Array.from(bytes, (byte) => alphabet[byte % alphabet.length]).join('');
}

async function sha256Base64Url(value) {
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(value));
    return btoa(String.fromCharCode(...new Uint8Array(digest)))
        .replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

async function beginSignIn() {
    if (!configIsReady()) {
        showMessage('Authentication is not configured. Open the site from the CloudFront WebsiteUrl output of cdk deploy.', true);
        return;
    }
    const verifier = randomString(64);
    const state = randomString(32);
    sessionStorage.setItem(VERIFIER_KEY, verifier);
    sessionStorage.setItem(STATE_KEY, state);
    const challenge = await sha256Base64Url(verifier);
    const url = new URL(`${cognitoBaseUrl()}/oauth2/authorize`);
    url.search = new URLSearchParams({
        client_id: config.userPoolClientId,
        response_type: 'code',
        scope: 'openid email profile',
        redirect_uri: redirectUri(),
        code_challenge_method: 'S256',
        code_challenge: challenge,
        state,
    });
    window.location.assign(url);
}

async function exchangeCode(code, returnedState) {
    const expectedState = sessionStorage.getItem(STATE_KEY);
    const verifier = sessionStorage.getItem(VERIFIER_KEY);
    sessionStorage.removeItem(STATE_KEY);
    sessionStorage.removeItem(VERIFIER_KEY);
    if (!expectedState || returnedState !== expectedState || !verifier) {
        throw new Error('Sign-in state check failed. Please try signing in again.');
    }
    const response = await fetch(`${cognitoBaseUrl()}/oauth2/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({
            grant_type: 'authorization_code',
            client_id: config.userPoolClientId,
            code,
            redirect_uri: redirectUri(),
            code_verifier: verifier,
        }),
    });
    const result = await response.json();
    if (!response.ok || !result.id_token) {
        throw new Error(result.error_description || result.error || 'Could not complete sign-in.');
    }
    result.issued_at = Date.now();
    tokens = result;
    sessionStorage.setItem(TOKEN_KEY, JSON.stringify(result));
    window.history.replaceState({}, document.title, redirectUri());
}

function readStoredTokens() {
    try {
        const stored = JSON.parse(sessionStorage.getItem(TOKEN_KEY) || 'null');
        if (stored?.id_token && stored.expires_in) {
            const expiresAt = Number(stored.issued_at || 0) + Number(stored.expires_in) * 1000;
            if (expiresAt > Date.now()) return stored;
        }
    } catch { /* discard invalid session data */ }
    sessionStorage.removeItem(TOKEN_KEY);
    return null;
}

function signedOut(message = '') {
    tokens = null;
    entries = [];
    sessionStorage.removeItem(TOKEN_KEY);
    financeApp.hidden = true;
    signInButton.hidden = false;
    signOutButton.hidden = true;
    authStatus.textContent = 'You are signed out.';
    totalSpendingAmount.textContent = currency.format(0);
    spendingList.replaceChildren();
    const empty = document.createElement('li');
    empty.id = 'spending-empty';
    empty.textContent = 'No Expenses Entered Yet...';
    spendingList.append(empty);
    topCategories.replaceChildren(Object.assign(document.createElement('p'), { textContent: 'No Records' }));
    if (message) showMessage(message);
}

function signedIn() {
    financeApp.hidden = false;
    signInButton.hidden = true;
    signOutButton.hidden = false;
    authStatus.textContent = 'Signed in';
    showMessage('');
}

async function apiRequest(path, options = {}) {
    const base = String(config.apiUrl).replace(/\/$/, '');
    const response = await fetch(`${base}${path}`, {
        ...options,
        headers: {
            ...(options.body ? { 'Content-Type': 'application/json' } : {}),
            Authorization: tokens.id_token,
            ...options.headers,
        },
    });
    if (response.status === 401 || response.status === 403) {
        signedOut('Your session expired. Please sign in again.');
        throw new Error('Authentication expired.');
    }
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(body.error || 'The request could not be completed.');
    return body;
}

function formatEntryDate(date) {
    if (typeof date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return date || 'Undated';
    const parsed = new Date(`${date}T00:00:00Z`);
    return Number.isNaN(parsed.getTime()) ? date : entryDateFormatter.format(parsed);
}

function entryCreatedAt(entry) {
    // New IDs start with creation time; older UUIDs have no sortable time.
    const match = /^(\d{13})-/.exec(entry.transactionId || '');
    return match ? Number(match[1]) : 0;
}

function renderEntries() {
    entries.sort((a, b) => b.date.localeCompare(a.date)
        || entryCreatedAt(b) - entryCreatedAt(a)
        || b.transactionId.localeCompare(a.transactionId));
    let totalCents = 0;
    const categoryTotals = new Map();
    let currentDate = null;
    let dayList = null;
    spendingList.replaceChildren();

    for (const entry of entries) {
        if (!dayList || entry.date !== currentDate) {
            currentDate = entry.date;
            const dayGroup = document.createElement('li');
            dayGroup.className = 'date-group';
            const heading = document.createElement('h3');
            heading.className = 'date-banner';
            heading.textContent = formatEntryDate(currentDate);
            dayList = document.createElement('ul');
            dayList.className = 'date-transactions';
            dayGroup.prepend(heading, dayList);
            spendingList.append(dayGroup);
        }

        const amountCents = Number(entry.amountCents);
        totalCents += amountCents;
        const category = entry.category || 'Other';
        categoryTotals.set(category, (categoryTotals.get(category) || 0) + amountCents);

        const item = document.createElement('li');
        item.className = 'spending-entry';
        item.dataset.category = category;
        const details = document.createElement('div');
        details.className = 'entry-details';
        const description = document.createElement('span');
        description.className = 'entry-description';
        description.textContent = entry.description || 'Transaction';
        const categoryLabel = document.createElement('span');
        categoryLabel.className = 'entry-category';
        categoryLabel.textContent = category;
        details.append(description, categoryLabel);
        const amount = document.createElement('span');
        amount.className = 'entry-amount';
        amount.textContent = currency.format(amountCents / 100);
        amount.classList.toggle('negative-entry', amountCents < 0);
        const remove = document.createElement('button');
        remove.type = 'button';
        remove.className = 'delete-entry';
        remove.textContent = 'Delete';
        remove.setAttribute('aria-label', `Delete ${entry.description || 'transaction'}`);
        remove.addEventListener('click', () => deleteEntry(entry));
        item.append(details, amount, remove);
        dayList.append(item);
    }

    if (!entries.length) {
        const empty = document.createElement('li');
        empty.id = 'spending-empty';
        empty.textContent = 'No Expenses Entered Yet...';
        spendingList.append(empty);
    }

    totalSpendingAmount.textContent = currency.format(totalCents / 100);
    totalSpendingAmount.classList.toggle('negative-entry', totalCents < 0);
    const topThree = [...categoryTotals.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3);
    topCategories.replaceChildren(...(topThree.length
        ? topThree.map(([category, cents], index) => {
            const item = document.createElement('p');
            item.className = 'top-category';
            item.dataset.category = category;
            const name = document.createElement('span');
            name.className = 'top-category-name';
            name.textContent = category;
            item.append(`${index + 1}. `, name, `: ${currency.format(cents / 100)}`);
            return item;
        })
        : [Object.assign(document.createElement('p'), { textContent: 'No Records' })]));
}

async function loadEntries() {
    const result = await apiRequest('/entries');
    entries = result.entries || [];
    renderEntries();
}

async function deleteEntry(entry) {
    try {
        await apiRequest(`/entries/${encodeURIComponent(entry.date)}/${encodeURIComponent(entry.transactionId)}`, { method: 'DELETE' });
        entries = entries.filter((item) => item.date !== entry.date || item.transactionId !== entry.transactionId);
        renderEntries();
    } catch (error) {
        if (error.message !== 'Authentication expired.') showMessage(error.message, true);
    }
}

async function signOut() {
    sessionStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(STATE_KEY);
    sessionStorage.removeItem(VERIFIER_KEY);
    const url = new URL(`${cognitoBaseUrl()}/logout`);
    url.search = new URLSearchParams({ client_id: config.userPoolClientId, logout_uri: redirectUri() });
    window.location.assign(url);
}

spendingForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const description = descriptionInput.value.trim();
    const amount = Number(spendingInput.value);
    const category = categorySelect.value;
    if (!description || !category || !Number.isFinite(amount) || amount === 0) return;

    const now = new Date();
    const date = now.toISOString().slice(0, 10);
    const entry = {
        date,
        transactionId: `${now.getTime()}-${crypto.randomUUID()}`,
        amount: Math.round(amount * 100) / 100,
        description,
        category,
    };
    try {
        await apiRequest('/entries', { method: 'POST', body: JSON.stringify(entry) });
        entries.push({ ...entry, amountCents: Math.round(entry.amount * 100) });
        renderEntries();
        spendingForm.reset();
        descriptionInput.focus();
        showMessage('Transaction saved.');
    } catch (error) {
        if (error.message !== 'Authentication expired.') showMessage(error.message, true);
    }
});

signInButton.addEventListener('click', beginSignIn);
signOutButton.addEventListener('click', signOut);

(async function initialize() {
    if (!configIsReady()) {
        signedOut('Authentication is not configured. Open the site from the CloudFront WebsiteUrl output of cdk deploy.');
        return;
    }
    const params = new URLSearchParams(window.location.search);
    const code = params.get('code');
    if (params.get('error')) {
        window.history.replaceState({}, document.title, redirectUri());
        signedOut(params.get('error_description') || 'Sign-in was cancelled.');
        return;
    }
    try {
        if (code) await exchangeCode(code, params.get('state'));
        tokens = readStoredTokens();
        if (!tokens) {
            signedOut();
            return;
        }
        signedIn();
        await loadEntries();
    } catch (error) {
        signedOut(error.message || 'Could not restore your sign-in.');
    }
})();
