/**
 * Java Job Tracker — Frontend Controller
 */

const state = {
    supabase: null,
    currentUser: null,
    currentPage: 1,
    pageSize: 25,
    totalCount: 0,
    searchQuery: '',
    selectedLocation: '',
    selectedExperience: '',
    selectedSort: 'posted_desc',
    cachedJobs: [],
};

const elements = {
    connectionStatus: document.getElementById('connectionStatus'),
    themeToggle: document.getElementById('themeToggle'),
    authContainer: document.getElementById('authContainer'),
    configWarningBanner: document.getElementById('configWarningBanner'),
    authView: document.getElementById('authView'),
    dashboardView: document.getElementById('dashboardView'),
    loginForm: document.getElementById('loginForm'),
    loginEmail: document.getElementById('loginEmail'),
    loginPassword: document.getElementById('loginPassword'),
    loginError: document.getElementById('loginError'),
    loginButton: document.getElementById('loginButton'),

    metricTotalJobs: document.getElementById('metricTotalJobs'),
    metricNewToday: document.getElementById('metricNewToday'),
    metricFresherCount: document.getElementById('metricFresherCount'),

    searchInput: document.getElementById('searchInput'),
    locationFilter: document.getElementById('locationFilter'),
    experienceFilter: document.getElementById('experienceFilter'),
    sortFilter: document.getElementById('sortFilter'),
    resetFiltersBtn: document.getElementById('resetFiltersBtn'),
    refreshJobsBtn: document.getElementById('refreshJobsBtn'),
    emptyResetBtn: document.getElementById('emptyResetBtn'),

    resultsCount: document.getElementById('resultsCount'),
    jobsTableBody: document.getElementById('jobsTableBody'),
    emptyState: document.getElementById('emptyState'),
    loadingState: document.getElementById('loadingState'),

    paginationInfo: document.getElementById('paginationInfo'),
    currentPageIndicator: document.getElementById('currentPageIndicator'),
    prevPageBtn: document.getElementById('prevPageBtn'),
    nextPageBtn: document.getElementById('nextPageBtn'),

    jobModal: document.getElementById('jobModal'),
    modalSourceBadge: document.getElementById('modalSourceBadge'),
    modalJobTitle: document.getElementById('modalJobTitle'),
    modalMeta: document.getElementById('modalMeta'),
    modalPosted: document.getElementById('modalPosted'),
    modalDiscovered: document.getElementById('modalDiscovered'),
    modalDescription: document.getElementById('modalDescription'),
    modalApplyBtn: document.getElementById('modalApplyBtn'),
    closeModalBtn: document.getElementById('closeModalBtn'),
    modalDismissBtn: document.getElementById('modalDismissBtn'),
};

function initTheme() {
    const root = document.documentElement;
    const saved = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const theme = saved || (prefersDark ? 'dark' : 'light');
    root.dataset.theme = theme;
    updateThemeButton(theme);

    elements.themeToggle?.addEventListener('click', () => {
        const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
        root.dataset.theme = next;
        localStorage.setItem('theme', next);
        updateThemeButton(next);
    });
}

function updateThemeButton(theme) {
    if (elements.themeToggle) {
        elements.themeToggle.textContent = theme === 'dark' ? 'Light' : 'Dark';
    }
}

function initApp() {
    initTheme();

    if (!SUPABASE_URL || SUPABASE_URL.includes('your-project') || !SUPABASE_PUBLISHABLE_KEY || SUPABASE_PUBLISHABLE_KEY.includes('YOUR_')) {
        updateConnectionStatus('danger', 'Config Missing');
        elements.configWarningBanner.classList.remove('hidden');
        renderUnauthenticatedView();
        return;
    }

    try {
        state.supabase = window.supabase.createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY);
        updateConnectionStatus('info', 'Connecting...');

        state.supabase.auth.onAuthStateChange((event, session) => {
            if (session && session.user) {
                state.currentUser = session.user;
                updateConnectionStatus('success', 'Connected');
                renderAuthenticatedView();
            } else {
                state.currentUser = null;
                updateConnectionStatus('success', 'Live');
                renderUnauthenticatedView();
            }
            fetchMetrics();
            fetchJobs();
        });

        state.supabase.auth.getSession().then(({ data: { session } }) => {
            if (session && session.user) {
                state.currentUser = session.user;
                updateConnectionStatus('success', 'Connected');
                renderAuthenticatedView();
            } else {
                updateConnectionStatus('success', 'Live');
                renderUnauthenticatedView();
            }
            fetchMetrics();
            fetchJobs();
        });
    } catch (err) {
        console.error('Initialization error:', err);
        updateConnectionStatus('danger', 'Init Failed');
    }

    attachEventListeners();
}

function updateConnectionStatus(type, text) {
    const liveClass = type === 'success' ? 'ui-status-live' : '';
    elements.connectionStatus.className = `ui-status ui-status-${type} ${liveClass}`.trim();
    elements.connectionStatus.querySelector('.status-text').textContent = text;
}

function renderAuthenticatedView() {
    elements.authView.classList.add('hidden');
    elements.dashboardView.classList.remove('hidden');

    elements.authContainer.innerHTML = `
        <span class="user-badge">${escapeHtml(state.currentUser.email)}</span>
        <button id="logoutBtn" class="ui-button ui-button-secondary btn-compact" type="button">Sign Out</button>
    `;
    document.getElementById('logoutBtn')?.addEventListener('click', handleLogout);
}

function renderUnauthenticatedView() {
    elements.dashboardView.classList.remove('hidden');
    elements.authView.classList.add('hidden');

    elements.authContainer.innerHTML = `
        <button id="navLoginBtn" class="ui-button ui-button-secondary btn-compact" type="button">Sign In</button>
    `;
    document.getElementById('navLoginBtn')?.addEventListener('click', () => {
        elements.authView.classList.toggle('hidden');
    });
}

async function handleLogin(e) {
    e.preventDefault();
    const email = elements.loginEmail.value.trim();
    const password = elements.loginPassword.value.trim();
    if (!email || !password) return;

    elements.loginButton.disabled = true;
    elements.loginButton.textContent = 'Signing in...';
    elements.loginError.classList.add('hidden');

    try {
        const { error } = await state.supabase.auth.signInWithPassword({ email, password });
        if (error) {
            elements.loginError.textContent = error.message || 'Invalid credentials.';
            elements.loginError.classList.remove('hidden');
        } else {
            elements.loginForm.reset();
        }
    } catch {
        elements.loginError.textContent = 'Connection failed.';
        elements.loginError.classList.remove('hidden');
    } finally {
        elements.loginButton.disabled = false;
        elements.loginButton.textContent = 'Sign In';
    }
}

async function handleLogout() {
    if (state.supabase) {
        await state.supabase.auth.signOut();
    }
}

async function fetchMetrics() {
    if (!state.supabase) return;

    try {
        const oneDayAgo = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();

        const [totalRes, todayRes, fresherRes] = await Promise.all([
            state.supabase.from('jobs').select('*', { count: 'exact', head: true }),
            state.supabase.from('jobs').select('*', { count: 'exact', head: true }).gte('discovered_at', oneDayAgo),
            state.supabase.from('jobs').select('*', { count: 'exact', head: true }).eq('is_fresher_friendly', true),
        ]);

        if (!totalRes.error && totalRes.count !== null) {
            elements.metricTotalJobs.textContent = totalRes.count.toLocaleString();
        }
        if (!todayRes.error && todayRes.count !== null) {
            elements.metricNewToday.textContent = `+${todayRes.count.toLocaleString()}`;
        }
        if (!fresherRes.error && fresherRes.count !== null) {
            elements.metricFresherCount.textContent = fresherRes.count.toLocaleString();
        }
    } catch (err) {
        console.warn('Metrics query warning:', err);
    }
}

async function fetchJobs() {
    if (!state.supabase) return;

    elements.loadingState.classList.remove('hidden');
    elements.emptyState.classList.add('hidden');
    elements.jobsTableBody.innerHTML = '';
    elements.resultsCount.textContent = 'Loading jobs...';

    const from = (state.currentPage - 1) * state.pageSize;
    const to = from + state.pageSize - 1;

    try {
        let query = state.supabase.from('jobs').select('*', { count: 'exact' });

        if (state.searchQuery) {
            query = query.or(`job_title.ilike.%${state.searchQuery}%,company.ilike.%${state.searchQuery}%,description.ilike.%${state.searchQuery}%`);
        }
        if (state.selectedLocation) {
            query = query.ilike('location', `%${state.selectedLocation}%`);
        }
        if (state.selectedExperience === 'fresher') {
            query = query.eq('is_fresher_friendly', true);
        } else if (state.selectedExperience === 'internship') {
            query = query.ilike('job_title', '%intern%');
        }

        if (state.selectedSort === 'discovered_desc') {
            query = query.order('discovered_at', { ascending: false });
        } else {
            query = query.order('posted_at', { ascending: false, nullsFirst: false });
        }

        const { data, count, error } = await query.range(from, to);
        elements.loadingState.classList.add('hidden');

        if (error) {
            elements.resultsCount.textContent = `Error: ${error.message}`;
            return;
        }

        state.totalCount = count || 0;
        state.cachedJobs = data || [];
        renderJobsTable(state.cachedJobs);
        updatePagination(from, to, state.totalCount);
    } catch (err) {
        elements.loadingState.classList.add('hidden');
        console.error('Fetch exception:', err);
        elements.resultsCount.textContent = 'Failed to load jobs.';
    }
}

function renderJobsTable(jobs) {
    if (!jobs || jobs.length === 0) {
        elements.emptyState.classList.remove('hidden');
        elements.resultsCount.textContent = '0 jobs found';
        elements.jobsTableBody.innerHTML = '';
        return;
    }

    elements.emptyState.classList.add('hidden');
    elements.resultsCount.textContent = `${state.totalCount.toLocaleString()} job${state.totalCount === 1 ? '' : 's'}`;

    elements.jobsTableBody.innerHTML = jobs.map((job, index) => {
        const title = escapeHtml(job.job_title);
        const company = escapeHtml(job.company || 'Company');
        const location = escapeHtml(job.location || 'India');
        const exp = escapeHtml(job.experience || 'Fresher / 0-1 Yrs');
        const postedFormatted = formatDate(job.posted_at);
        const discoveredFormatted = formatRelativeDate(job.discovered_at);
        const jobUrl = encodeURI(job.job_url || '#');

        const fresherTag = job.is_fresher_friendly ? '<span class="tag-pill tag-fresher">Fresher</span>' : '';
        const javaTag = '<span class="tag-pill tag-java">Java</span>';

        return `
            <tr>
                <td>
                    <div class="role-title" onclick="openJobModal(${index})">${title}</div>
                    <div class="tags-row">${fresherTag}${javaTag}</div>
                </td>
                <td class="company-cell">${company}</td>
                <td class="location-cell">${location}</td>
                <td class="exp-cell">${exp}</td>
                <td class="date-cell">
                    <div class="date-posted">${postedFormatted}</div>
                    <div>Found ${discoveredFormatted}</div>
                </td>
                <td class="align-right">
                    <a href="${jobUrl}" target="_blank" rel="noopener noreferrer" class="apply-link">Apply &rarr;</a>
                </td>
            </tr>
        `;
    }).join('');
}

window.openJobModal = function(index) {
    const job = state.cachedJobs[index];
    if (!job) return;

    elements.modalSourceBadge.textContent = job.source || 'LinkedIn';
    elements.modalJobTitle.textContent = job.job_title;
    elements.modalMeta.textContent = `${job.company || 'Company'} · ${job.location || 'India'} · ${job.experience || 'Fresher / 0-1 Yrs'}`;
    elements.modalPosted.textContent = formatDate(job.posted_at);
    elements.modalDiscovered.textContent = formatDate(job.discovered_at);
    elements.modalDescription.textContent = job.description || 'No description available.';
    elements.modalApplyBtn.href = job.job_url || '#';
    elements.jobModal.classList.remove('hidden');
};

function closeJobModal() {
    elements.jobModal.classList.add('hidden');
}

function updatePagination(from, to, total) {
    const actualTo = Math.min(to + 1, total);
    const actualFrom = total > 0 ? from + 1 : 0;
    const totalPages = Math.ceil(total / state.pageSize) || 1;

    elements.paginationInfo.textContent = `Showing ${actualFrom}-${actualTo} of ${total.toLocaleString()}`;
    elements.currentPageIndicator.textContent = `Page ${state.currentPage} of ${totalPages}`;
    elements.prevPageBtn.disabled = state.currentPage <= 1;
    elements.nextPageBtn.disabled = state.currentPage >= totalPages;
}

function attachEventListeners() {
    elements.loginForm.addEventListener('submit', handleLogin);

    let searchDebounce;
    elements.searchInput.addEventListener('input', (e) => {
        clearTimeout(searchDebounce);
        searchDebounce = setTimeout(() => {
            state.searchQuery = e.target.value.trim();
            state.currentPage = 1;
            fetchJobs();
        }, 350);
    });

    elements.locationFilter.addEventListener('change', (e) => {
        state.selectedLocation = e.target.value;
        state.currentPage = 1;
        fetchJobs();
    });

    elements.experienceFilter.addEventListener('change', (e) => {
        state.selectedExperience = e.target.value;
        state.currentPage = 1;
        fetchJobs();
    });

    elements.sortFilter.addEventListener('change', (e) => {
        state.selectedSort = e.target.value;
        state.currentPage = 1;
        fetchJobs();
    });

    const resetHandler = () => {
        elements.searchInput.value = '';
        elements.locationFilter.value = '';
        elements.experienceFilter.value = '';
        elements.sortFilter.value = 'posted_desc';

        state.searchQuery = '';
        state.selectedLocation = '';
        state.selectedExperience = '';
        state.selectedSort = 'posted_desc';
        state.currentPage = 1;
        fetchJobs();
    };

    elements.resetFiltersBtn.addEventListener('click', resetHandler);
    elements.emptyResetBtn.addEventListener('click', resetHandler);

    elements.refreshJobsBtn.addEventListener('click', () => {
        fetchMetrics();
        fetchJobs();
    });

    elements.prevPageBtn.addEventListener('click', () => {
        if (state.currentPage > 1) {
            state.currentPage--;
            fetchJobs();
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }
    });

    elements.nextPageBtn.addEventListener('click', () => {
        const totalPages = Math.ceil(state.totalCount / state.pageSize);
        if (state.currentPage < totalPages) {
            state.currentPage++;
            fetchJobs();
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }
    });

    elements.closeModalBtn.addEventListener('click', closeJobModal);
    elements.modalDismissBtn.addEventListener('click', closeJobModal);
    elements.jobModal.addEventListener('click', (e) => {
        if (e.target === elements.jobModal) closeJobModal();
    });
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') closeJobModal();
    });
}

function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function formatDate(dateStr) {
    if (!dateStr) return 'Recently';
    try {
        const d = new Date(dateStr);
        if (isNaN(d.getTime())) return 'Recently';
        return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
    } catch {
        return 'Recently';
    }
}

function formatRelativeDate(dateStr) {
    if (!dateStr) return 'just now';
    try {
        const diffHours = Math.floor((Date.now() - new Date(dateStr).getTime()) / (1000 * 60 * 60));
        if (diffHours < 1) return 'just now';
        if (diffHours < 24) return `${diffHours}h ago`;
        return `${Math.floor(diffHours / 24)}d ago`;
    } catch {
        return 'recently';
    }
}

document.addEventListener('DOMContentLoaded', initApp);
