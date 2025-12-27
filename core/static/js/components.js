/**
 * UI Components
 */

// Utility functions
function formatNumber(num) {
    if (num >= 1000) return (num / 1000).toFixed(1) + 'k';
    return num.toString();
}

function getTimeAgo(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diffInHours = Math.floor((now - date) / (1000 * 60 * 60));
    
    if (diffInHours < 1) return 'just now';
    if (diffInHours < 24) return `${diffInHours}h ago`;
    const diffInDays = Math.floor(diffInHours / 24);
    if (diffInDays < 7) return `${diffInDays}d ago`;
    return date.toLocaleDateString();
}

function truncate(text, maxLength) {
    if (!text) return '';
    return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
}

// Loader component
function createLoader(size = 'md') {
    const loader = document.createElement('div');
    loader.className = 'flex justify-center items-center';
    const spinner = document.createElement('div');
    spinner.className = size === 'lg' ? 'loader-large' : size === 'sm' ? 'loader-small' : 'loader';
    loader.appendChild(spinner);
    return loader;
}

// Post Card component
function createPostCard(post) {
    const card = document.createElement('div');
    card.className = 'reddit-card p-4 mb-2 animate-fade-in card-hover';
    
    card.innerHTML = `
        <div class="flex">
            <div class="flex flex-col items-center mr-3 pt-1">
                <button class="text-gray-400 hover:text-reddit-orange transition-colors p-1">
                    <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                        <path fill-rule="evenodd" d="M14.707 12.707a1 1 0 01-1.414 0L10 9.414l-3.293 3.293a1 1 0 01-1.414-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 010 1.414z" clip-rule="evenodd" />
                    </svg>
                </button>
                <span class="text-xs font-semibold text-gray-700 py-1">
                    ${formatNumber(post.upvotes || 0)}
                </span>
                <button class="text-gray-400 hover:text-blue-600 transition-colors p-1">
                    <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                        <path fill-rule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clip-rule="evenodd" />
                    </svg>
                </button>
            </div>
            <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2 mb-1 flex-wrap">
                    <a href="https://reddit.com/r/${post.subreddit}" target="_blank" rel="noopener noreferrer" class="text-xs font-bold text-gray-600 hover:underline">
                        r/${post.subreddit}
                    </a>
                    <span class="text-xs text-gray-500">•</span>
                    <span class="text-xs text-gray-500">Posted by u/${post.author}</span>
                    <span class="text-xs text-gray-500">•</span>
                    <span class="text-xs text-gray-500">${getTimeAgo(post.fetched_at)}</span>
                </div>
                <h3 class="text-lg font-medium text-gray-900 mb-2 cursor-pointer hover:text-reddit-orange transition-colors line-clamp-2 post-title" data-post-id="${post.reddit_post_id}">
                    ${post.title}
                </h3>
                ${post.reddit_url ? `
                    <a href="${post.reddit_url}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 text-xs text-reddit-orange hover:text-orange-600 font-medium mb-2 transition-colors">
                        <svg class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                            <path d="M11 3a1 1 0 100 2h2.586l-6.293 6.293a1 1 0 101.414 1.414L15 6.414V9a1 1 0 102 0V4a1 1 0 00-1-1h-5z" />
                            <path d="M5 5a2 2 0 00-2 2v8a2 2 0 002 2h8a2 2 0 002-2v-3a1 1 0 10-2 0v3H5V7h3a1 1 0 000-2H5z" />
                        </svg>
                        Open on Reddit
                    </a>
                ` : ''}
                ${post.body ? `
                    <p class="text-sm text-gray-700 mb-3 line-clamp-3">
                        ${truncate(post.body, 200)}
                    </p>
                ` : ''}
                <div id="keywords-${post.id}" class="mb-2 flex flex-wrap gap-1"></div>
                <div class="flex items-center gap-4 text-xs text-gray-500">
                    <div class="flex items-center gap-1">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                        </svg>
                        <span>${formatNumber(post.comments || 0)} comments</span>
                    </div>
                    <div class="flex items-center gap-1">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                        </svg>
                        <span>Score: ${formatNumber(post.score || 0)}</span>
                    </div>
                    <button class="ml-auto action-btn action-btn-primary view-post-btn" data-post-id="${post.reddit_post_id}">
                        View & Reply →
                    </button>
                </div>
            </div>
        </div>
    `;
    
    // Add click handlers
    const title = card.querySelector('.post-title');
    const viewBtn = card.querySelector('.view-post-btn');
    
    const navigateToPost = () => router.navigate(`/posts/${post.reddit_post_id}`);
    
    if (title) title.addEventListener('click', navigateToPost);
    if (viewBtn) viewBtn.addEventListener('click', navigateToPost);
    
    // Load keywords for this post
    if (post.id) {
        api.getPostKeywords(post.id).then(keywords => {
            const keywordsDiv = card.querySelector(`#keywords-${post.id}`);
            if (keywordsDiv && keywords) {
                const allKeywords = [
                    ...(keywords.matched_action_keywords || []),
                    ...(keywords.matched_intent_phrases || []),
                    ...(keywords.matched_entity_keywords || []),
                    ...(keywords.matched_location_keywords || [])
                ];
                
                if (allKeywords.length > 0) {
                    keywordsDiv.innerHTML = `
                        <div class="text-xs text-gray-600 mb-1 w-full">Matched Keywords:</div>
                        <div class="flex flex-wrap gap-1">
                            ${allKeywords.map(kw => `
                                <span class="px-2 py-1 bg-reddit-orange/10 text-reddit-orange rounded text-xs font-medium">
                                    ${kw}
                                </span>
                            `).join('')}
                        </div>
                        ${keywords.match_summary ? `
                            <div class="text-xs text-gray-500 mt-1">
                                Summary: ${keywords.match_summary}
                            </div>
                        ` : ''}
                    `;
                }
            }
        }).catch(err => {
            // Silently fail if keywords not found
            console.debug(`No keywords for post ${post.id}`);
        });
    }
    
    return card;
}

// Error message component
function createErrorMessage(message) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'mb-4 bg-red-50 border-l-4 border-red-500 text-red-700 p-4 rounded animate-slide-up';
    errorDiv.innerHTML = `
        <div class="flex items-center gap-2">
            <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd" />
            </svg>
            <span>${message}</span>
        </div>
    `;
    return errorDiv;
}

// Export utility functions
window.components = {
    createLoader,
    createPostCard,
    createErrorMessage,
    formatNumber,
    getTimeAgo,
    truncate,
    showNotification,
};

// Simple notification function
function showNotification(message, type = 'success') {
    const colors = {
        success: 'bg-green-500',
        error: 'bg-red-500',
        info: 'bg-blue-500',
    };
    
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 ${colors[type]} text-white rounded-lg shadow-lg p-4 z-50 animate-slide-up`;
    notification.innerHTML = `
        <div class="flex items-center gap-3">
            <span class="text-xl">${type === 'success' ? '✓' : type === 'error' ? '✗' : 'ℹ'}</span>
            <span>${message}</span>
        </div>
    `;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        if (document.body.contains(notification)) {
            notification.remove();
        }
    }, 5000);
}
