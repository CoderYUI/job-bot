/**
 * Java Job Tracker — Frontend Application Controller
 * Handles Supabase Authentication, Database Queries, Realtime Search & Filtering,
 * Metrics computation, Table rendering, Modal preview, and Pagination.
 */

// Application State
const state = {
    supabase: null,
    currentUser: null,
    currentPage: 1,
    pageSize: 25,
    totalCount: 0,
    searchQuery: '',
    selectedSource: '',
    selectedLocation: '',
    selectedExperience: '',
    selectedSort: 'posted_desc',
    cachedJobs: [],
};

// DOM Elements
const elements = {
    connectionStatus: document.getElementById('connectionStatus'),
    authContainer: document.getElementById('authContainer'),
    configWarningBanner: document.getElementById('configWarningBanner'),
    authView: document.getElementById('authView'),
    dashboardView: document.getElementById('dashboardView'),
    loginForm: document.getElementById('loginForm'),
    loginEmail: document.getElementById('loginEmail'),
    loginPassword: document.getElementById('loginPassword'),
    loginError: document.getElementById('loginError'),
    loginButton: document.getElementById('loginButton'),
    
    // Metrics
    metricTotalJobs: document.getElementById('metricTotalJobs'),
    metricNewToday: document.getElementById('metricNewToday'),
    metricFresherCount: document.getElementById('metricFresherCount'),
    
    // Controls
    searchInput: document.getElementById('searchInput'),
    sourceFilter: document.getElementById('sourceFilter'),
    locationFilter: document.getElementById('locationFilter'),
    experienceFilter: document.getElementById('experienceFilter'),
    sortFilter: document.getElementById('sortFilter'),
    resetFiltersBtn: document.getElementById('resetFiltersBtn'),
    refreshJobsBtn: document.getElementById('refreshJobsBtn'),
    emptyResetBtn: document.getElementById('emptyResetBtn'),
    
    // Table & States
    resultsCount: document.getElementById('resultsCount'),
    jobsTableBody: document.getElementById('jobsTableBody'),
    emptyState: document.getElementById('emptyState'),
    loadingState: document.getElementById('loadingState'),
    
    // Pagination
    paginationInfo: document.getElementById('paginationInfo'),
    currentPageIndicator: document.getElementById('currentPageIndicator'),
    prevPageBtn: document.getElementById('prevPageBtn'),
    nextPageBtn: document.getElementById('nextPageBtn'),
    
    // Modal
    jobModal: document.getElementById('jobModal'),
    modalSourceBadge: document.getElementById('modalSourceBadge'),
    modalJobTitle: document.getElementById('modalJobTitle'),
    modalMeta: document.getElementById('modalMeta'),
    modalRelevance: document.getElementById('modalRelevance'),
    modalPosted: document.getElementById('modalPosted'),
    modalDiscovered: document.getElementById('modalDiscovered'),
    modalDescription: document.getElementById('modalDescription'),
    modalApplyBtn: document.getElementById('modalApplyBtn'),
    closeModalBtn: document.getElementById('closeModalBtn'),
    modalDismissBtn: document.getElementById('modalDismissBtn'),
};

/**
 * Initialize Supabase Client and Check Auth
 */
function initApp() {
    // Check if configuration is populated
    if (!SUPABASE_URL || SUPABASE_URL === "YOUR_SUPABASE_URL" || !SUPABASE_PUBLISHABLE_KEY || SUPABASE_PUBLISHABLE_KEY === "YOUR_PUBLISHABLE_KEY") {
        updateConnectionStatus('error', 'Config Missing');
        elements.configWarningBanner.classList.remove('hidden');
        renderUnauthenticatedView();
        return;
    }

    try {
        // Initialize Supabase official client from CDN
        state.supabase = window.supabase.createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY);
        updateConnectionStatus('connecting', 'Connecting...');

        // Listen for Auth changes
        state.supabase.auth.onAuthStateChange((event, session) => {
            if (session && session.user) {
                state.currentUser = session.user;
                updateConnectionStatus('connected', 'Connected');
                renderAuthenticatedView();
                fetchMetrics();
                fetchJobs();
            } else {
                state.currentUser = null;
                updateConnectionStatus('connected', 'Supabase Connected');
                renderUnauthenticatedView();
                fetchMetrics();
                fetchJobs();
            }
        });

        // Check active session
        state.supabase.auth.getSession().then(({ data: { session } }) => {
            if (session && session.user) {
                state.currentUser = session.user;
                updateConnectionStatus('connected', 'Connected');
                renderAuthenticatedView();
            } else {
                renderUnauthenticatedView();
            }
            fetchMetrics();
            fetchJobs();
        });

    } catch (err) {
        console.error("Initialization error:", err);
        updateConnectionStatus('error', 'Init Failed');
    }

    attachEventListeners();
}

/**
 * Update connection status badge in header
 */
function updateConnectionStatus(type, text) {
    elements.connectionStatus.className = `status-badge ${type}`;
    elements.connectionStatus.querySelector('.status-text').textContent = text;
}

/**
 * Render Navbar and Auth Views
 */
function renderAuthenticatedView() {
    elements.authView.classList.add('hidden');
    elements.dashboardView.classList.remove('hidden');

    elements.authContainer.innerHTML = `
        <span class="user-badge">👤 ${escapeHtml(state.currentUser.email)}</span>
        <button id="logoutBtn" class="btn btn-outline btn-sm">Sign Out</button>
    `;

    document.getElementById('logoutBtn')?.addEventListener('click', handleLogout);
}

function renderUnauthenticatedView() {
    // Always keep dashboard view visible so jobs and metrics are immediately accessible!
    elements.dashboardView.classList.remove('hidden');
    elements.authView.classList.add('hidden');

    elements.authContainer.innerHTML = `
        <button id="navLoginBtn" class="btn btn-outline btn-sm">Sign In</button>
    `;

    document.getElementById('navLoginBtn')?.addEventListener('click', () => {
        elements.authView.classList.toggle('hidden');
        if (!elements.authView.classList.contains('hidden')) {
            elements.authView.scrollIntoView({ behavior: 'smooth' });
        }
    });
}

/**
 * Handle Supabase Login
 */
async function handleLogin(e) {
    e.preventDefault();
    const email = elements.loginEmail.value.trim();
    const password = elements.loginPassword.value.trim();

    if (!email || !password) return;

    elements.loginButton.disabled = true;
    elements.loginButton.textContent = 'Signing in...';
    elements.loginError.classList.add('hidden');

    try {
        const { data, error } = await state.supabase.auth.signInWithPassword({
            email,
            password,
        });

        if (error) {
            elements.loginError.textContent = error.message || 'Invalid email or password.';
            elements.loginError.classList.remove('hidden');
        } else {
            elements.loginForm.reset();
        }
    } catch (err) {
        elements.loginError.textContent = 'Connection failed. Please check network or config.';
        elements.loginError.classList.remove('hidden');
    } finally {
        elements.loginButton.disabled = false;
        elements.loginButton.textContent = 'Sign In to Dashboard';
    }
}

/**
 * Handle Logout
 */
async function handleLogout() {
    if (state.supabase) {
        await state.supabase.auth.signOut();
    }
}

/**
 * Fetch Aggregated Metrics
 */
async function fetchMetrics() {
    if (!state.supabase) return;

    try {
        // 1. Total Stored Jobs
        const { count: total, error: totalErr } = await state.supabase
            .from('jobs')
            .select('*', { count: 'exact', head: true });
        if (!totalErr && total !== null) {
            elements.metricTotalJobs.textContent = total.toLocaleString();
        }

        // 2. Discovered Today (Past 24 Hours)
        const oneDayAgo = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
        const { count: newToday, error: todayErr } = await state.supabase
            .from('jobs')
            .select('*', { count: 'exact', head: true })
            .gte('discovered_at', oneDayAgo);
        if (!todayErr && newToday !== null) {
            elements.metricNewToday.textContent = `+${newToday.toLocaleString()}`;
        }

        // 3. Fresher Friendly
        const { count: freshers, error: fresherErr } = await state.supabase
            .from('jobs')
            .select('*', { count: 'exact', head: true })
            .eq('is_fresher_friendly', true);
        if (!fresherErr && freshers !== null) {
            elements.metricFresherCount.textContent = freshers.toLocaleString();
        }
    } catch (err) {
        console.warn('Metrics query warning:', err);
    }
}

/**
 * Fetch Jobs with Filtering, Sorting, and Pagination
 */
async function fetchJobs() {
    if (!state.supabase) return;

    // Show loading state
    elements.loadingState.classList.remove('hidden');
    elements.emptyState.classList.add('hidden');
    elements.jobsTableBody.innerHTML = '';
    elements.resultsCount.textContent = 'Loading jobs...';

    const from = (state.currentPage - 1) * state.pageSize;
    const to = from + state.pageSize - 1;

    try {
        let query = state.supabase
            .from('jobs')
            .select('*', { count: 'exact' });

        // Search Filter (Company or Title)
        if (state.searchQuery) {
            query = query.or(`job_title.ilike.%${state.searchQuery}%,company.ilike.%${state.searchQuery}%,description.ilike.%${state.searchQuery}%`);
        }

        // Source Filter
        if (state.selectedSource) {
            query = query.eq('source', state.selectedSource);
        }

        // Location Filter
        if (state.selectedLocation) {
            query = query.ilike('location', `%${state.selectedLocation}%`);
        }

        // Experience Filter
        if (state.selectedExperience === 'fresher') {
            query = query.eq('is_fresher_friendly', true);
        } else if (state.selectedExperience === '0-1') {
            query = query.ilike('experience', '%0-1%');
        } else if (state.selectedExperience === '0-2') {
            query = query.ilike('experience', '%0-2%');
        } else if (state.selectedExperience === 'internship') {
            query = query.ilike('job_title', '%intern%');
        }

        // Sorting
        if (state.selectedSort === 'posted_desc') {
            query = query.order('posted_at', { ascending: false, nullsFirst: false });
        } else if (state.selectedSort === 'discovered_desc') {
            query = query.order('discovered_at', { ascending: false });
        } else if (state.selectedSort === 'relevance_desc') {
            query = query.order('relevance_score', { ascending: false });
        }

        // Range Pagination
        query = query.range(from, to);

        const { data, count, error } = await query;

        elements.loadingState.classList.add('hidden');

        if (error) {
            console.error('Jobs fetch error:', error);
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

/**
 * Render Jobs in HTML Table
 */
function renderJobsTable(jobs) {
    if (!jobs || jobs.length === 0) {
        elements.emptyState.classList.remove('hidden');
        elements.resultsCount.textContent = '0 jobs found';
        elements.jobsTableBody.innerHTML = '';
        return;
    }

    elements.emptyState.classList.add('hidden');
    elements.resultsCount.textContent = `Found ${state.totalCount.toLocaleString()} job${state.totalCount === 1 ? '' : 's'}`;

    const rowsHtml = jobs.map((job, index) => {
        const title = escapeHtml(job.job_title);
        const company = escapeHtml(job.company || 'Company');
        const location = escapeHtml(job.location || 'India');
        const exp = escapeHtml(job.experience || '0–2 Years');
        const source = escapeHtml(job.source || 'Portal');
        const relevance = job.relevance_score || 0;
        const postedFormatted = formatDate(job.posted_at);
        const discoveredFormatted = formatRelativeDate(job.discovered_at);
        const jobUrl = encodeURI(job.job_url || '#');

        const scoreClass = relevance >= 70 ? 'score-high' : '';
        const fresherTag = job.is_fresher_friendly ? '<span class="tag-pill tag-fresher">Fresher Friendly</span>' : '';
        const javaTag = '<span class="tag-pill tag-java">Java</span>';

        return `
            <tr data-job-index="${index}">
                <td>
                    <div class="role-title" onclick="openJobModal(${index})">${title}</div>
                    <div class="tags-row">
                        ${fresherTag}
                        ${javaTag}
                    </div>
                </td>
                <td class="company-cell">${company}</td>
                <td class="location-cell">${location}</td>
                <td class="exp-cell">${exp}</td>
                <td><span class="source-badge">${source}</span></td>
                <td><span class="score-badge ${scoreClass}">${relevance}%</span></td>
                <td class="date-cell">
                    <div class="date-posted">Posted: ${postedFormatted}</div>
                    <div>Found: ${discoveredFormatted}</div>
                </td>
                <td class="action-cell">
                    <a href="${jobUrl}" target="_blank" rel="noopener noreferrer" class="btn-apply-table">
                        Apply ↗
                    </a>
                </td>
            </tr>
        `;
    }).join('');

    elements.jobsTableBody.innerHTML = rowsHtml;
}

/**
 * Open Job Details Modal
 */
window.openJobModal = function(index) {
    const job = state.cachedJobs[index];
    if (!job) return;

    elements.modalJobTitle.textContent = job.job_title;
    elements.modalMeta.textContent = `${job.company || 'Company'} · ${job.location || 'India'} · ${job.experience || '0–2 Years'}`;
    elements.modalSourceBadge.textContent = job.source || 'Portal';
    elements.modalRelevance.textContent = `${job.relevance_score || 0}%`;
    elements.modalPosted.textContent = formatDate(job.posted_at);
    elements.modalDiscovered.textContent = formatDate(job.discovered_at);
    elements.modalDescription.textContent = job.description || 'No detailed description provided by portal.';
    elements.modalApplyBtn.href = job.job_url || '#';

    elements.jobModal.classList.remove('hidden');
};

function closeJobModal() {
    elements.jobModal.classList.add('hidden');
}

/**
 * Update Pagination Controls
 */
function updatePagination(from, to, total) {
    const actualTo = Math.min(to + 1, total);
    const actualFrom = total > 0 ? from + 1 : 0;
    const totalPages = Math.ceil(total / state.pageSize) || 1;

    elements.paginationInfo.textContent = `Showing ${actualFrom}-${actualTo} of ${total.toLocaleString()} jobs`;
    elements.currentPageIndicator.textContent = `Page ${state.currentPage} of ${totalPages}`;

    elements.prevPageBtn.disabled = state.currentPage <= 1;
    elements.nextPageBtn.disabled = state.currentPage >= totalPages;
}

/**
 * Event Listeners Registration
 */
function attachEventListeners() {
    // Auth
    elements.loginForm.addEventListener('submit', handleLogin);

    // Search input debouncing
    let searchDebounce;
    elements.searchInput.addEventListener('input', (e) => {
        clearTimeout(searchDebounce);
        searchDebounce = setTimeout(() => {
            state.searchQuery = e.target.value.trim();
            state.currentPage = 1;
            fetchJobs();
        }, 350);
    });

    // Filters
    elements.sourceFilter.addEventListener('change', (e) => {
        state.selectedSource = e.target.value;
        state.currentPage = 1;
        fetchJobs();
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

    // Reset Buttons
    const resetHandler = () => {
        elements.searchInput.value = '';
        elements.sourceFilter.value = '';
        elements.locationFilter.value = '';
        elements.experienceFilter.value = '';
        elements.sortFilter.value = 'posted_desc';

        state.searchQuery = '';
        state.selectedSource = '';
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

    // Pagination
    elements.prevPageBtn.addEventListener('click', () => {
        if (state.currentPage > 1) {
            state.currentPage--;
            fetchJobs();
            window.scrollTo({ top: 350, behavior: 'smooth' });
        }
    });

    elements.nextPageBtn.addEventListener('click', () => {
        const totalPages = Math.ceil(state.totalCount / state.pageSize);
        if (state.currentPage < totalPages) {
            state.currentPage++;
            fetchJobs();
            window.scrollTo({ top: 350, behavior: 'smooth' });
        }
    });

    // Modal
    elements.closeModalBtn.addEventListener('click', closeJobModal);
    elements.modalDismissBtn.addEventListener('click', closeJobModal);
    elements.jobModal.addEventListener('click', (e) => {
        if (e.target === elements.jobModal) closeJobModal();
    });
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') closeJobModal();
    });
}

/**
 * Utility Helpers
 */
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
        return d.toLocaleDateString('en-IN', {
            day: 'numeric',
            month: 'short',
            year: 'numeric'
        });
    } catch {
        return 'Recently';
    }
}

function formatRelativeDate(dateStr) {
    if (!dateStr) return 'Just now';
    try {
        const d = new Date(dateStr);
        const diffMs = Date.now() - d.getTime();
        const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
        if (diffHours < 1) return 'Just now';
        if (diffHours < 24) return `${diffHours}h ago`;
        const diffDays = Math.floor(diffHours / 24);
        return `${diffDays}d ago`;
    } catch {
        return 'Recently';
    }
}

// Start application on DOM ready
document.addEventListener('DOMContentLoaded', initApp);

