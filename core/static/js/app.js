/**
 * Main Application
 */

// Page implementations
const pages = {
    login: () => {
        const app = document.getElementById('app');
        app.innerHTML = `
            <div class="min-h-screen flex items-center justify-center bg-gradient-reddit py-12 px-4">
                <div class="max-w-md w-full space-y-8 animate-fade-in">
                    <div class="text-center">
                        <div class="flex justify-center mb-4">
                            <div class="w-16 h-16 bg-white rounded-full flex items-center justify-center shadow-lg">
                                <span class="text-reddit-orange font-bold text-2xl">R</span>
                            </div>
                        </div>
                        <h2 class="text-4xl font-extrabold text-white mb-2">Worker Dashboard</h2>
                        <p class="text-orange-100 text-sm">Sign in to manage Reddit posts</p>
                    </div>
                    <div class="bg-white rounded-lg shadow-2xl p-8 animate-slide-up">
                        <form id="login-form" class="space-y-6">
                            <div id="login-error"></div>
                            <div class="space-y-4">
                                <div>
                                    <label for="email" class="block text-sm font-medium text-gray-700 mb-2">
                                        Email address
                                    </label>
                                    <input
                                        id="email"
                                        name="email"
                                        type="email"
                                        required
                                        class="w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-reddit-orange"
                                        placeholder="Enter your email"
                                    />
                                </div>
                                <div>
                                    <label for="password" class="block text-sm font-medium text-gray-700 mb-2">
                                        Password
                                    </label>
                                    <input
                                        id="password"
                                        name="password"
                                        type="password"
                                        required
                                        class="w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-reddit-orange"
                                        placeholder="Enter your password"
                                    />
                                </div>
                            </div>
                            <div>
                                <button
                                    type="submit"
                                    id="login-submit"
                                    class="w-full reddit-button reddit-button-primary btn-lg disabled:opacity-50 disabled:cursor-not-allowed"
                                >
                                    <span id="login-text">Sign in</span>
                                </button>
                            </div>
                            <div class="text-center">
                                <p class="text-xs text-gray-500">Use any email and password for development</p>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        `;

        const form = document.getElementById('login-form');
        const errorDiv = document.getElementById('login-error');
        const submitBtn = document.getElementById('login-submit');
        const loginText = document.getElementById('login-text');

        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            errorDiv.innerHTML = '';
            submitBtn.disabled = true;
            loginText.textContent = 'Signing in...';

            try {
                const email = document.getElementById('email').value;
                const password = document.getElementById('password').value;
                const result = await api.login(email, password);
                auth.login(result.token, result.worker_id);
                router.navigate('/dashboard');
            } catch (err) {
                errorDiv.appendChild(components.createErrorMessage(
                    err.message || 'Login failed. Please try again.'
                ));
            } finally {
                submitBtn.disabled = false;
                loginText.textContent = 'Sign in';
            }
        });
    },

    dashboard: () => {
        const app = document.getElementById('app');
        app.innerHTML = `
            <div class="min-h-screen bg-reddit-light">
                <header class="header">
                    <div class="header-content">
                        <div class="header-inner">
                            <div class="flex items-center gap-4">
                                <div class="flex items-center gap-2 cursor-pointer" onclick="router.navigate('/dashboard')">
                                    <div class="w-8 h-8 bg-reddit-orange rounded-full flex items-center justify-center">
                                        <span class="text-white font-bold text-sm">R</span>
                                    </div>
                                    <span class="text-xl font-bold text-gray-900 hidden sm:inline">Worker Dashboard</span>
                                </div>
                            </div>
                            <div class="flex items-center gap-3">
                                <div class="hidden sm:flex items-center gap-2 text-sm text-gray-600">
                                    <span class="font-medium">u/${auth.getWorkerId() || 'worker'}</span>
                                </div>
                                <button id="refresh-btn" class="icon-btn" title="Refresh">
                                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                                    </svg>
                                </button>
                                <button id="logout-btn" class="reddit-button reddit-button-secondary">
                                    Logout
                                </button>
                            </div>
                        </div>
                    </div>
                </header>
                <main class="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                    <div class="mb-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                        <div class="flex items-center gap-4">
                            <div class="flex gap-2">
                                <button id="filter-all" class="filter-btn active">
                                    All (<span id="count-all">0</span>)
                                </button>
                                <button id="filter-pending" class="filter-btn">
                                    Pending (<span id="count-pending">0</span>)
                                </button>
                                <button id="filter-in-progress" class="filter-btn">
                                    In Progress (<span id="count-in-progress">0</span>)
                                </button>
                            </div>
                            <button id="trigger-crawler-btn" class="reddit-button reddit-button-primary">
                                🔍 Run Crawler
                            </button>
                        </div>
                        <div id="refreshing-indicator" class="hidden flex items-center gap-2 text-sm text-gray-600">
                            <div class="w-4 h-4 border-2 border-reddit-orange border-t-transparent rounded-full animate-spin"></div>
                            <span>Refreshing...</span>
                        </div>
                    </div>
                    <div id="error-container"></div>
                    <div id="posts-container">
                        <div class="flex justify-center items-center py-20">
                            <div class="loader-large"></div>
                        </div>
                    </div>
                </main>
            </div>
        `;

        let currentFilter = 'all';
        let posts = [];

        const updateFilterButtons = () => {
            document.querySelectorAll('[id^="filter-"]').forEach(btn => {
                const filter = btn.id.replace('filter-', '').replace('-', '_');
                if (filter === currentFilter) {
                    btn.className = 'filter-btn active';
                } else {
                    btn.className = 'filter-btn';
                }
            });
        };

        const updateCounts = () => {
            const allCount = posts.length;
            const pendingCount = posts.filter(p => p.status === 'pending').length;
            const inProgressCount = posts.filter(p => p.status === 'in_progress').length;
            
            document.getElementById('count-all').textContent = allCount;
            document.getElementById('count-pending').textContent = pendingCount;
            document.getElementById('count-in-progress').textContent = inProgressCount;
        };

        const renderPosts = () => {
            const container = document.getElementById('posts-container');
            const filtered = currentFilter === 'all' 
                ? posts 
                : posts.filter(p => p.status === currentFilter.replace('-', '_'));
            
            if (filtered.length === 0) {
                container.innerHTML = `
                    <div class="empty-state animate-fade-in">
                        <svg class="w-16 h-16 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4" />
                        </svg>
                        <p class="text-gray-500 text-lg font-medium mb-2">No posts available</p>
                        <p class="text-gray-400 text-sm mb-4">
                            ${currentFilter === 'all' ? 'Check back later or refresh to see new posts' : `No ${currentFilter.replace('_', ' ')} posts at the moment`}
                        </p>
                        <button id="empty-refresh" class="reddit-button reddit-button-primary">
                            🔄 Refresh
                        </button>
                    </div>
                `;
                document.getElementById('empty-refresh')?.addEventListener('click', fetchPosts);
                return;
            }

            container.innerHTML = '<div class="space-y-2 animate-fade-in"></div>';
            const postsDiv = container.querySelector('div');
            
            filtered.forEach((post, index) => {
                const card = components.createPostCard(post);
                card.style.animationDelay = `${index * 0.05}s`;
                postsDiv.appendChild(card);
            });
        };

        // Fetch posts function
        const fetchPosts = async () => {
            const container = document.getElementById('posts-container');
            const errorContainer = document.getElementById('error-container');
            const refreshingIndicator = document.getElementById('refreshing-indicator');
            
            errorContainer.innerHTML = '';
            refreshingIndicator.classList.remove('hidden');
            container.innerHTML = '<div class="flex justify-center items-center py-20"><div class="loader-large"></div></div>';

            try {
                const status = currentFilter === 'all' ? null : currentFilter.replace('-', '_');
                posts = await api.getPosts(status);
                updateCounts();
                renderPosts();
            } catch (err) {
                errorContainer.appendChild(components.createErrorMessage(
                    err.message || 'Failed to load posts. Please try again.'
                ));
                container.innerHTML = '';
            } finally {
                refreshingIndicator.classList.add('hidden');
            }
        };


        // Filter buttons
        document.getElementById('filter-all').addEventListener('click', () => {
            currentFilter = 'all';
            updateFilterButtons();
            renderPosts();
        });

        document.getElementById('filter-pending').addEventListener('click', () => {
            currentFilter = 'pending';
            updateFilterButtons();
            fetchPosts();
        });

        document.getElementById('filter-in-progress').addEventListener('click', () => {
            currentFilter = 'in_progress';
            updateFilterButtons();
            fetchPosts();
        });

        // Refresh button
        document.getElementById('refresh-btn').addEventListener('click', fetchPosts);

        // Logout button
        document.getElementById('logout-btn').addEventListener('click', () => {
            auth.logout();
            router.navigate('/login');
        });

        // Crawler trigger button - simple backend call
        document.getElementById('trigger-crawler-btn').addEventListener('click', async () => {
            const btn = document.getElementById('trigger-crawler-btn');
            btn.disabled = true;
            btn.textContent = '⏳ Starting...';
            
            try {
                const result = await api.triggerCrawler(12); // Default 12 hours
                components.showNotification('Crawler started! Posts will appear shortly.', 'success');
                
                // Auto-refresh after 10 seconds
                setTimeout(() => {
                    fetchPosts();
                }, 10000);
            } catch (err) {
                components.showNotification('Failed to start crawler: ' + err.message, 'error');
            } finally {
                btn.disabled = false;
                btn.textContent = '🔍 Run Crawler';
            }
        });

        // Store fetchPosts globally for refresh
        window.fetchPosts = fetchPosts;

        // Initial load
        fetchPosts();
    },

    postDetail: (params) => {
        const { postId } = params;
        const app = document.getElementById('app');
        
        app.innerHTML = `
            <div class="min-h-screen bg-reddit-light">
                <header class="header">
                    <div class="header-content" style="max-width: 56rem;">
                        <div class="header-inner">
                            <button onclick="router.navigate('/dashboard')" class="action-btn action-btn-secondary">
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
                                </svg>
                                <span>Back to Dashboard</span>
                            </button>
                        </div>
                    </div>
                </header>
                <main class="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                    <div id="error-container"></div>
                    <div id="post-container">
                        <div class="flex justify-center items-center py-20">
                            <div class="loader-large"></div>
                        </div>
                    </div>
                </main>
            </div>
        `;

        let post = null;
        let comments = [];
        let showComments = false;

        const fetchPost = async () => {
            const container = document.getElementById('post-container');
            const errorContainer = document.getElementById('error-container');
            
            try {
                // Try to find post in different statuses
                let foundPost = null;
                try {
                    const pending = await api.getPosts('pending', null, 1000);
                    foundPost = pending.find(p => p.reddit_post_id === postId);
                } catch (e) {}
                
                if (!foundPost) {
                    try {
                        const all = await api.getPosts(null, null, 1000);
                        foundPost = all.find(p => p.reddit_post_id === postId);
                    } catch (e) {}
                }
                
                if (!foundPost) {
                    try {
                        const inProgress = await api.getPosts('in_progress', null, 1000);
                        foundPost = inProgress.find(p => p.reddit_post_id === postId);
                    } catch (e) {}
                }
                
                if (!foundPost) {
                    try {
                        const replied = await api.getPosts('replied', null, 1000);
                        foundPost = replied.find(p => p.reddit_post_id === postId);
                    } catch (e) {}
                }

                if (!foundPost) {
                    container.innerHTML = `
                        <div class="bg-white rounded-lg shadow-lg p-8 max-w-md w-full animate-fade-in">
                            <p class="text-gray-600 mb-4 text-center">Post not found</p>
                            <button onclick="router.navigate('/dashboard')" class="w-full reddit-button reddit-button-primary">
                                Back to Dashboard
                            </button>
                        </div>
                    `;
                    return;
                }

                post = foundPost;
                renderPost();
            } catch (err) {
                errorContainer.appendChild(components.createErrorMessage(
                    err.message || 'Failed to load post. Please try again.'
                ));
                container.innerHTML = '';
            }
        };

        const fetchComments = async (fetchFromReddit = false) => {
            const commentsContainer = document.getElementById('comments-list');
            const loadBtn = document.getElementById('load-comments-btn');
            const refreshBtn = document.getElementById('refresh-comments-btn');
            const refreshIconBtn = document.getElementById('refresh-comments-icon-btn');
            
            // Show loading state
            if (loadBtn) {
                loadBtn.disabled = true;
                loadBtn.innerHTML = '<div class="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin"></div> Loading...';
            }
            if (refreshBtn) {
                refreshBtn.disabled = true;
                refreshBtn.innerHTML = '<div class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div> Refreshing...';
            }
            if (refreshIconBtn) {
                refreshIconBtn.disabled = true;
                refreshIconBtn.classList.add('animate-spin');
            }
            
            // Show loading in comments container
            if (showComments && commentsContainer) {
                commentsContainer.innerHTML = '<div class="flex justify-center py-8"><div class="loader"></div></div>';
            }
            
            try {
                console.log(`Fetching comments for post ${postId}, fetchFromReddit: ${fetchFromReddit}`);
                comments = await api.getComments(postId, 50, fetchFromReddit);
                console.log(`Received ${comments.length} comments:`, comments);
                
                if (!Array.isArray(comments)) {
                    console.error('Comments is not an array:', comments);
                    throw new Error('Invalid response format: comments is not an array');
                }
                
                showComments = true;
                renderComments();
                // Update the last updated time if the element exists
                const lastUpdated = document.querySelector('.comments-last-updated');
                if (lastUpdated) {
                    lastUpdated.textContent = `Last updated: ${new Date().toLocaleTimeString()}`;
                }
            } catch (err) {
                console.error('Failed to fetch comments:', err);
                console.error('Error details:', {
                    message: err.message,
                    stack: err.stack,
                    postId: postId,
                    fetchFromReddit: fetchFromReddit
                });
                const errorMessage = err.message || 'Failed to load comments. Please try again.';
                if (commentsContainer) {
                    commentsContainer.innerHTML = `
                        <div class="text-center py-8">
                            <div class="mb-2 text-red-500 font-medium">${errorMessage}</div>
                            <div class="text-xs text-gray-500 mb-3">Check browser console for details</div>
                            <button id="retry-comments-btn" class="action-btn action-btn-secondary mt-2">
                                <svg class="w-4 h-4 inline" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                                </svg>
                                Try Again
                            </button>
                        </div>
                    `;
                    // Re-attach event listener for retry button
                    const retryBtn = document.getElementById('retry-comments-btn');
                    if (retryBtn) {
                        retryBtn.addEventListener('click', () => fetchComments(fetchFromReddit));
                    }
                }
            } finally {
                if (loadBtn) {
                    loadBtn.disabled = false;
                    loadBtn.innerHTML = `
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                        </svg>
                        Load Comments
                    `;
                }
                if (refreshBtn) {
                    refreshBtn.disabled = false;
                    refreshBtn.innerHTML = `
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                        </svg>
                        Refresh from Reddit
                    `;
                }
                if (refreshIconBtn) {
                    refreshIconBtn.disabled = false;
                    refreshIconBtn.classList.remove('animate-spin');
                }
            }
        };

        const renderComments = () => {
            const container = document.getElementById('comments-list');
            if (!container) return;

            if (comments.length === 0) {
                container.innerHTML = '<div class="text-center py-8 text-gray-500"><p>No comments found</p></div>';
                return;
            }

            container.innerHTML = comments.map(comment => `
                <div class="comment-card rounded-lg p-4 border border-gray-200">
                    <div class="flex items-start justify-between mb-2">
                        <div class="flex items-center gap-2">
                            <span class="text-xs font-semibold text-gray-700">u/${comment.author}</span>
                            ${comment.upvotes > 0 ? `<span class="text-xs text-gray-500">• ${components.formatNumber(comment.upvotes)} upvotes</span>` : ''}
                        </div>
                        ${comment.reddit_url ? `
                            <a href="${comment.reddit_url}" target="_blank" rel="noopener noreferrer" class="icon-btn" title="Open on Reddit">
                                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                                    <path d="M11 3a1 1 0 100 2h2.586l-6.293 6.293a1 1 0 101.414 1.414L15 6.414V9a1 1 0 102 0V4a1 1 0 00-1-1h-5z" />
                                    <path d="M5 5a2 2 0 00-2 2v8a2 2 0 002 2h8a2 2 0 002-2v-3a1 1 0 10-2 0v3H5V7h3a1 1 0 000-2H5z" />
                                </svg>
                            </a>
                        ` : ''}
                    </div>
                    <p class="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">${comment.body || ''}</p>
                    ${comment.created_utc ? `<p class="text-xs text-gray-500 mt-2">${components.getTimeAgo(comment.created_utc)}</p>` : ''}
                </div>
            `).join('');
        };

        const renderPost = () => {
            if (!post) return;

            const container = document.getElementById('post-container');
            const workerId = auth.getWorkerId();
            const canReply = post.status === 'in_progress' && post.assigned_to === workerId;
            const isAssigned = post.assigned_to === workerId;

            container.innerHTML = `
                <div class="reddit-card p-6 animate-fade-in">
                    <div class="flex gap-4">
                        <div class="flex flex-col items-center pt-1">
                            <button class="text-gray-400 hover:text-reddit-orange transition-colors p-1">
                                <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
                                    <path fill-rule="evenodd" d="M14.707 12.707a1 1 0 01-1.414 0L10 9.414l-3.293 3.293a1 1 0 01-1.414-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 010 1.414z" clip-rule="evenodd" />
                                </svg>
                            </button>
                            <span class="text-sm font-bold text-gray-700 py-2">${components.formatNumber(post.upvotes || 0)}</span>
                            <button class="text-gray-400 hover:text-blue-600 transition-colors p-1">
                                <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
                                    <path fill-rule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clip-rule="evenodd" />
                                </svg>
                            </button>
                        </div>
                        <div class="flex-1">
                            <div class="flex items-center gap-2 mb-2 flex-wrap">
                                <a href="https://reddit.com/r/${post.subreddit}" target="_blank" rel="noopener noreferrer" class="text-xs font-bold text-gray-600 hover:underline">
                                    r/${post.subreddit}
                                </a>
                                <span class="text-xs text-gray-500">•</span>
                                <span class="text-xs text-gray-500">Posted by u/${post.author}</span>
                                <span class="text-xs text-gray-500">•</span>
                                <span class="text-xs text-gray-500">${components.getTimeAgo(post.fetched_at)}</span>
                            </div>
                            <h1 class="text-2xl font-semibold text-gray-900 mb-4 leading-tight">${post.title}</h1>
                            ${post.body ? `
                                <div class="mb-6">
                                    <div class="prose max-w-none text-gray-700 whitespace-pre-wrap leading-relaxed">${post.body}</div>
                                </div>
                            ` : ''}
                            <div class="flex items-center gap-4 mb-6 text-sm text-gray-500">
                                <div class="flex items-center gap-1">
                                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                                    </svg>
                                    <span>${components.formatNumber(post.comments || 0)} comments</span>
                                </div>
                                <div class="flex items-center gap-1">
                                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                                    </svg>
                                    <span>Score: ${components.formatNumber(post.score || 0)}</span>
                                </div>
                            </div>
                            <div class="flex items-center gap-2 mb-6 flex-wrap">
                                <span class="badge ${post.status === 'pending' ? 'badge-pending' : post.status === 'in_progress' ? 'badge-in-progress' : 'badge-replied'}">
                                    ${post.status === 'pending' ? '⏳ Pending' : post.status === 'in_progress' ? '🔄 In Progress' : '✅ Replied'}
                                </span>
                                ${post.assigned_to ? `
                                    <span class="badge" style="background-color: #e0e7ff; color: #3730a3;">
                                        👤 ${post.assigned_to}
                                    </span>
                                ` : ''}
                            </div>
                            ${post.reddit_url ? `
                                <div class="mb-6">
                                    <a href="${post.reddit_url}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-2 text-reddit-orange hover:text-orange-600 font-medium text-sm transition-colors">
                                        <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                                            <path d="M11 3a1 1 0 100 2h2.586l-6.293 6.293a1 1 0 101.414 1.414L15 6.414V9a1 1 0 102 0V4a1 1 0 00-1-1h-5z" />
                                            <path d="M5 5a2 2 0 00-2 2v8a2 2 0 002 2h8a2 2 0 002-2v-3a1 1 0 10-2 0v3H5V7h3a1 1 0 000-2H5z" />
                                        </svg>
                                        View on Reddit
                                    </a>
                                </div>
                            ` : ''}
                            <div class="mb-6">
                                <div class="flex items-center justify-between mb-3">
                                    <div class="flex items-center gap-3">
                                        <h2 class="text-lg font-semibold text-gray-900">Comments (${post.comments || 0})</h2>
                                        ${showComments ? `
                                            <button id="refresh-comments-icon-btn" class="icon-btn" title="Refresh comments from Reddit">
                                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                                                </svg>
                                            </button>
                                        ` : ''}
                                    </div>
                                    <div class="flex gap-2">
                                        ${!showComments ? `
                                            <button id="load-comments-btn" class="action-btn action-btn-secondary">
                                                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                                                </svg>
                                                Load Comments
                                            </button>
                                        ` : `
                                            <button id="refresh-comments-btn" class="action-btn action-btn-primary">
                                                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                                                </svg>
                                                Refresh from Reddit
                                            </button>
                                        `}
                                    </div>
                                </div>
                                ${showComments ? `
                                    <div class="mb-3 flex items-center gap-2 text-xs text-gray-500 comments-last-updated">
                                        <span>Last updated: ${new Date().toLocaleTimeString()}</span>
                                    </div>
                                ` : ''}
                                <div id="comments-list" class="space-y-3">
                                    ${showComments ? '' : ''}
                                </div>
                            </div>
                            <div class="flex gap-3 pt-4 border-t border-gray-200">
                                ${!isAssigned && post.status === 'pending' ? `
                                    <button id="assign-btn" class="reddit-button reddit-button-primary">
                                        📌 Assign to Me
                                    </button>
                                ` : ''}
                                ${canReply ? `
                                    <button id="reply-btn" class="reddit-button btn-success">
                                        💬 Write Reply
                                    </button>
                                ` : ''}
                                ${!canReply && isAssigned ? `
                                    <p class="text-sm text-gray-500 flex items-center">Please assign this post to yourself first</p>
                                ` : ''}
                            </div>
                        </div>
                    </div>
                </div>
            `;

            // Event listeners
            if (document.getElementById('assign-btn')) {
                document.getElementById('assign-btn').addEventListener('click', async () => {
                    const btn = document.getElementById('assign-btn');
                    btn.disabled = true;
                    btn.textContent = 'Assigning...';
                    try {
                        await api.assignPost(postId, workerId);
                        await fetchPost(); // Refresh post
                    } catch (err) {
                        alert(err.message || 'Failed to assign post');
                    } finally {
                        btn.disabled = false;
                        btn.textContent = '📌 Assign to Me';
                    }
                });
            }

            if (document.getElementById('reply-btn')) {
                document.getElementById('reply-btn').addEventListener('click', () => {
                    renderReplyForm();
                });
            }

            if (document.getElementById('load-comments-btn')) {
                document.getElementById('load-comments-btn').addEventListener('click', () => fetchComments(false));
            }

            if (document.getElementById('refresh-comments-btn')) {
                document.getElementById('refresh-comments-btn').addEventListener('click', () => fetchComments(true));
            }

            if (document.getElementById('refresh-comments-icon-btn')) {
                document.getElementById('refresh-comments-icon-btn').addEventListener('click', () => fetchComments(true));
            }

            if (showComments) {
                renderComments();
            }
        };

        const renderReplyForm = () => {
            const container = document.getElementById('post-container');
            container.innerHTML = `
                <div class="reddit-card p-6 animate-fade-in">
                    <div class="flex items-center gap-3 mb-6">
                        <div class="w-10 h-10 bg-reddit-orange rounded-full flex items-center justify-center">
                            <svg class="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                            </svg>
                        </div>
                        <div>
                            <h3 class="text-xl font-semibold text-gray-900">Write Your Reply</h3>
                            <p class="text-sm text-gray-500">Your reply will be posted to Reddit</p>
                        </div>
                    </div>
                    <div id="reply-error"></div>
                    <form id="reply-form">
                        <div class="mb-4">
                            <label for="comment" class="block text-sm font-medium text-gray-700 mb-2">Your Reply</label>
                            <textarea id="comment" rows="10" maxlength="10000" class="w-full px-4 py-3 border border-gray-300 rounded-lg shadow-sm focus:outline-none focus:ring-2 focus:ring-reddit-orange" placeholder="Write your reply here... You can use Markdown formatting."></textarea>
                            <div class="mt-2 flex justify-between text-xs text-gray-500">
                                <span id="char-count">0 / 10,000 characters</span>
                                <span id="char-remaining"></span>
                            </div>
                        </div>
                        <div class="mb-6 p-3 bg-gray-50 rounded-lg text-xs text-gray-600">
                            <p class="font-medium mb-1">Formatting tips:</p>
                            <ul class="list-disc list-inside space-y-1">
                                <li>Use **bold** for <strong>bold text</strong></li>
                                <li>Use *italic* for <em>italic text</em></li>
                                <li>Use &gt; for quotes</li>
                            </ul>
                        </div>
                        <div class="flex gap-3">
                            <button type="submit" id="submit-reply" class="flex-1 reddit-button reddit-button-primary disabled:opacity-50 disabled:cursor-not-allowed">
                                <span id="submit-text">Submit Reply</span>
                            </button>
                            <button type="button" id="cancel-reply" class="reddit-button reddit-button-secondary">
                                Cancel
                            </button>
                        </div>
                    </form>
                </div>
            `;

            const form = document.getElementById('reply-form');
            const textarea = document.getElementById('comment');
            const charCount = document.getElementById('char-count');
            const charRemaining = document.getElementById('char-remaining');
            const submitBtn = document.getElementById('submit-reply');
            const submitText = document.getElementById('submit-text');
            const errorDiv = document.getElementById('reply-error');

            textarea.addEventListener('input', () => {
                const len = textarea.value.length;
                charCount.textContent = `${len.toLocaleString()} / 10,000 characters`;
                if (len > 9900) {
                    charRemaining.textContent = `${10000 - len} characters remaining`;
                    charRemaining.className = 'mt-2 flex justify-between text-xs text-red-600 font-medium';
                } else {
                    charRemaining.textContent = '';
                }
                submitBtn.disabled = !textarea.value.trim();
            });

            form.addEventListener('submit', async (e) => {
                e.preventDefault();
                errorDiv.innerHTML = '';
                submitBtn.disabled = true;
                submitText.innerHTML = '<div class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div><span>Submitting...</span>';

                try {
                    const commentText = textarea.value;
                    if (!commentText.trim()) {
                        throw new Error('Please enter a reply');
                    }
                    if (commentText.length > 10000) {
                        throw new Error('Reply must be less than 10,000 characters');
                    }
                    await api.replyToPost(postId, commentText, auth.getWorkerId());
                    router.navigate('/dashboard');
                } catch (err) {
                    errorDiv.appendChild(components.createErrorMessage(
                        err.message || 'Failed to submit reply. Please try again.'
                    ));
                } finally {
                    submitBtn.disabled = false;
                    submitText.textContent = 'Submit Reply';
                }
            });

            document.getElementById('cancel-reply').addEventListener('click', () => {
                renderPost();
            });
        };

        fetchPost();
    },
};

// Initialize router
router.register('/login', pages.login);
router.register('/dashboard', pages.dashboard);
router.register('/posts/:postId', pages.postDetail);

// Check authentication on route change
const originalHandleRoute = router.handleRoute.bind(router);
router.handleRoute = function() {
    const hash = window.location.hash.slice(1) || '/dashboard';
    const path = hash.split('?')[0];
    
    if (path !== '/login' && !auth.isAuthenticated) {
        router.navigate('/login');
        return;
    }
    if (path === '/login' && auth.isAuthenticated) {
        router.navigate('/dashboard');
        return;
    }
    originalHandleRoute();
};

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    const loadingScreen = document.getElementById('loading-screen');
    if (loadingScreen) {
        loadingScreen.remove();
    }
    // Handle initial route - if no hash, default to dashboard
    if (!window.location.hash || window.location.hash === '#') {
        window.location.hash = '#/dashboard';
    }
    router.handleRoute();
});

