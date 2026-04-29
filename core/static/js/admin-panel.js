const API_BASE = window.location.origin;

document.addEventListener('DOMContentLoaded', () => {
    checkAdminAuth();
    loadKeywords();
    loadConfig();
    setInterval(loadKeywords, 30000);
});

async function checkAdminAuth() {
    try {
        const token = localStorage.getItem('auth_token');
        if (!token) {
            window.location.href = '/';
            return;
        }

        const response = await fetch(`${API_BASE}/api/auth/check`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) {
            window.location.href = '/';
            return;
        }

        const data = await response.json();
        if (data.role !== 'admin') {
            window.location.href = '/';
            return;
        }
    } catch (error) {
        console.error('Auth check failed:', error);
        window.location.href = '/';
    }
}

function switchTab(tabName) {
    document.querySelectorAll('.tab-content').forEach(tab => tab.classList.remove('active'));
    document.querySelectorAll('.admin-tab').forEach(btn => btn.classList.remove('active'));

    const tabElement = document.getElementById(`${tabName}-tab`);
    if (tabElement) tabElement.classList.add('active');
    if (event && event.target) event.target.classList.add('active');

    if (tabName === 'crawl-history') {
        loadCrawlHistory();
    } else if (tabName === 'posts') {
        loadCrawlHistoryForFilter();
        loadPosts();
    } else if (tabName === 'ai-prompts') {
        loadAIPrompts();
    } else if (tabName === 'ai-prompts') {
        loadAIPrompts();
    }
}

async function loadKeywords() {
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/keywords`, {
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            }
        });

        if (!response.ok) {
            if (response.status === 401) {
                showNotification('Session expired. Redirecting to login...', 'error');
                setTimeout(() => window.location.href = '/', 2000);
                return;
            }
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();

        document.getElementById('total-keywords').textContent = data.total || 0;
        document.getElementById('action-count').textContent = data.counts?.action || 0;
        document.getElementById('intent-count').textContent = data.counts?.intent_phrase || 0;
        document.getElementById('entity-count').textContent = data.counts?.entity || 0;
        document.getElementById('location-count').textContent = data.counts?.location || 0;

        document.getElementById('action-badge').textContent = data.counts?.action || 0;
        document.getElementById('intent-badge').textContent = data.counts?.intent_phrase || 0;
        document.getElementById('entity-badge').textContent = data.counts?.entity || 0;
        document.getElementById('location-badge').textContent = data.counts?.location || 0;

        renderKeywordPills('action-keywords', data.keywords.ACTION || []);
        renderKeywordPills('intent-keywords', data.keywords.INTENT_PHRASE || []);
        renderKeywordPills('entity-keywords', data.keywords.ENTITY || []);
        renderKeywordPills('location-keywords', data.keywords.LOCATION || []);

    } catch (error) {
        console.error('Error loading keywords:', error);
        showNotification('Error loading keywords: ' + error.message, 'error');
    }
}

function renderKeywordPills(containerId, keywords) {
    const container = document.getElementById(containerId);
    container.innerHTML = '';

    if (keywords.length === 0) {
        container.innerHTML = '<div class="empty-keywords">No keywords in this category. Add some above!</div>';
        return;
    }

    keywords.forEach(keyword => {
        const pill = document.createElement('div');
        pill.className = `keyword-pill ${keyword.active ? 'active' : 'inactive'}`;
        pill.innerHTML = `
            <span class="pill-text" title="${escapeHtml(keyword.keyword)}">${escapeHtml(keyword.keyword)}</span>
            <div class="pill-actions">
                <button class="pill-btn" onclick="toggleKeyword(${keyword.id}, ${!keyword.active})" title="${keyword.active ? 'Deactivate' : 'Activate'}">
                    ${keyword.active ? '⏸' : '▶'}
                </button>
                <button class="pill-btn delete" onclick="deleteKeyword(${keyword.id})" title="Delete">✕</button>
            </div>
        `;
        container.appendChild(pill);
    });
}

document.getElementById('add-keyword-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const keyword = document.getElementById('new-keyword').value.trim();
    const category = document.getElementById('new-category').value;

    if (!keyword) {
        showNotification('Please enter a keyword', 'error');
        return;
    }

    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/keywords/create`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ keyword, category, active: true, priority: 1 })
        });

        if (!response.ok) {
            if (response.status === 401) {
                showNotification('Session expired. Please login again.', 'error');
                setTimeout(() => window.location.href = '/', 2000);
                return;
            }
            const error = await response.json();
            throw new Error(error.error || 'Failed to create keyword');
        }

        showNotification('Keyword added successfully!', 'success');
        document.getElementById('new-keyword').value = '';
        loadKeywords();

    } catch (error) {
        console.error('Error adding keyword:', error);
        showNotification('Error: ' + error.message, 'error');
    }
});

async function toggleKeyword(keywordId, newActive) {
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/keywords/${keywordId}`, {
            method: 'PUT',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ active: newActive })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to update keyword');
        }

        showNotification(`Keyword ${newActive ? 'activated' : 'deactivated'}!`, 'success');
        loadKeywords();

    } catch (error) {
        console.error('Error updating keyword:', error);
        showNotification('Error: ' + error.message, 'error');
    }
}

async function deleteKeyword(keywordId) {
    if (!confirm('Delete this keyword?')) return;

    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/keywords/${keywordId}/delete`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to delete keyword');
        }

        showNotification('Keyword deleted!', 'success');
        loadKeywords();

    } catch (error) {
        console.error('Error deleting keyword:', error);
        showNotification('Error: ' + error.message, 'error');
    }
}

document.getElementById('filter-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const hoursBack = parseInt(document.getElementById('time-range').value);
    const minScore = parseFloat(document.getElementById('min-score').value);
    const clearExisting = document.getElementById('clear-existing').checked;

    if (!confirm(`Start crawler with:\n- Time Range: ${hoursBack} hours\n- Min Score: ${minScore}\n- Clear Existing: ${clearExisting ? 'Yes' : 'No'}\n\nContinue?`)) {
        return;
    }

    const statusDiv = document.getElementById('filter-status');
    const applyBtn = document.getElementById('apply-filter-btn');

    try {
        applyBtn.disabled = true;
        applyBtn.innerHTML = '<span class="loading"></span> Starting...';

        statusDiv.style.display = 'block';
        statusDiv.className = 'filter-status running';
        statusDiv.innerHTML = '<strong>🔄 Crawler running...</strong><br>This may take several minutes. Please wait.';

        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/filter/apply`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ hours_back: hoursBack, min_score: minScore, clear_existing: clearExisting })
        });

        if (!response.ok) {
            if (response.status === 409) {
                showNotification('Crawler is already running. Please wait.', 'warning');
                applyBtn.disabled = false;
                applyBtn.textContent = '🚀 Start Crawler & Filter Posts';
                return;
            }
            const error = await response.json();
            throw new Error(error.error || 'Failed to start crawler');
        }

        pollFilterStatus();

    } catch (error) {
        console.error('Error:', error);
        statusDiv.className = 'filter-status error';
        statusDiv.innerHTML = `<strong>❌ Error:</strong> ${error.message}`;
        applyBtn.disabled = false;
        applyBtn.textContent = '🚀 Start Crawler & Filter Posts';
    }
});

async function pollFilterStatus() {
    const statusDiv = document.getElementById('filter-status');
    const applyBtn = document.getElementById('apply-filter-btn');

    const interval = setInterval(async () => {
        try {
            const token = localStorage.getItem('auth_token');
            const response = await fetch(`${API_BASE}/api/admin/filter/status`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            
            const data = await response.json();

            if (!data.running) {
                clearInterval(interval);
                applyBtn.disabled = false;
                applyBtn.textContent = '🚀 Start Crawler & Filter Posts';

                if (data.error) {
                    statusDiv.className = 'filter-status error';
                    statusDiv.innerHTML = `<strong>❌ Error:</strong> ${data.error}`;
                } else if (data.last_run) {
                    const result = data.last_run;
                    statusDiv.className = 'filter-status success';
                    statusDiv.innerHTML = `
                        <strong>✅ Crawler completed!</strong><br>
                        Posts fetched: ${result.total_fetched || 0}<br>
                        Posts saved: ${result.total_saved || 0}<br>
                        Score threshold: ${result.min_score_threshold || 50}
                    `;
                }
            }
        } catch (error) {
            console.error('Error checking status:', error);
        }
    }, 2000);
}

document.getElementById('config-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const defaultHours = parseInt(document.getElementById('default-hours').value);
    const defaultMinScore = parseFloat(document.getElementById('default-min-score').value);

    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/config/time-range/update`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ default_hours: defaultHours, min_score: defaultMinScore })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to update configuration');
        }

        showNotification('Configuration saved!', 'success');

    } catch (error) {
        console.error('Error:', error);
        showNotification('Error: ' + error.message, 'error');
    }
});

async function loadConfig() {
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/config/time-range`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        document.getElementById('default-hours').value = data.default_hours || 168;
        document.getElementById('default-min-score').value = data.min_score || 50;

    } catch (error) {
        console.error('Error loading config:', error);
    }
}

async function loadAIPrompts() {
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/ai-prompts`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) {
            throw new Error('Failed to load AI prompts');
        }

        const prompts = await response.json();
        renderAIPrompts(prompts);
    } catch (error) {
        console.error('Error loading AI prompts:', error);
        const container = document.getElementById('ai-prompts-container');
        if (container) {
            container.innerHTML = 
                `<p style="color: #dc3545; padding: 20px;">Error loading AI prompts: ${error.message}</p>`;
        }
    }
}

function renderAIPrompts(prompts) {
    const container = document.getElementById('ai-prompts-container');
    if (!container) return;
    
    const promptTypes = [
        { key: 'dm_system', label: 'DM System Prompt', description: 'System instructions for generating DM replies' },
        { key: 'dm_user', label: 'DM User Prompt Template', description: 'Template for generating DM replies (use {subreddit}, {post_title}, {post_body}, {additional_context})' },
        { key: 'comment_system', label: 'Comment System Prompt', description: 'System instructions for generating comment replies' },
        { key: 'comment_user', label: 'Comment User Prompt Template', description: 'Template for generating comment replies (use {subreddit}, {post_title}, {post_body}, {additional_context})' }
    ];

    let html = '';
    
    promptTypes.forEach(promptType => {
        const prompt = prompts[promptType.key] || { prompt_content: '', description: promptType.description };
        
        html += `
            <div class="section-card" style="margin-bottom: 20px;">
                <h4 style="margin-bottom: 10px; color: #667eea;">${promptType.label}</h4>
                <p style="color: #666; font-size: 0.9em; margin-bottom: 15px;">${promptType.description}</p>
                <form class="ai-prompt-form" data-prompt-type="${promptType.key}">
                    <div class="form-group">
                        <label>Prompt Content:</label>
                        <textarea 
                            class="prompt-textarea" 
                            name="prompt_content" 
                            rows="8" 
                            required
                            style="width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; font-family: monospace; font-size: 0.9em;"
                        >${escapeHtml(prompt.prompt_content || '')}</textarea>
                    </div>
                    <div class="form-group">
                        <label>Description (optional):</label>
                        <input 
                            type="text" 
                            name="description" 
                            value="${escapeHtml(prompt.description || promptType.description)}"
                            style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 5px;"
                        />
                    </div>
                    <button type="submit" class="btn btn-primary">💾 Save ${promptType.label}</button>
                    <span class="save-status" style="margin-left: 10px; color: #28a745; display: none;">✓ Saved!</span>
                </form>
            </div>
        `;
    });

    container.innerHTML = html;

    document.querySelectorAll('.ai-prompt-form').forEach(form => {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            await saveAIPrompt(form);
        });
    });
}

async function saveAIPrompt(form) {
    const formData = new FormData(form);
    const promptType = form.dataset.promptType;
    const promptContent = formData.get('prompt_content');
    const description = formData.get('description');

    const saveBtn = form.querySelector('button[type="submit"]');
    const statusSpan = form.querySelector('.save-status');
    
    saveBtn.disabled = true;
    saveBtn.textContent = '💾 Saving...';
    statusSpan.style.display = 'none';

    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/ai-prompts/update`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                prompt_type: promptType,
                prompt_content: promptContent,
                description: description
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to save prompt');
        }

        statusSpan.style.display = 'inline';
        setTimeout(() => {
            statusSpan.style.display = 'none';
        }, 3000);

        showNotification('AI prompt saved successfully!', 'success');
    } catch (error) {
        console.error('Error saving AI prompt:', error);
        showNotification('Error saving prompt: ' + error.message, 'error');
    } finally {
        saveBtn.disabled = false;
        const label = promptType.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
        saveBtn.textContent = `💾 Save ${label}`;
    }
}

function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed; top: 20px; right: 20px; padding: 15px 20px;
        border-radius: 10px; color: white; font-weight: 500; z-index: 10000;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2); animation: slideIn 0.3s ease-out;
        max-width: 350px;
    `;
    
    const colors = { success: '#27ae60', error: '#e74c3c', info: '#3498db', warning: '#f39c12' };
    notification.style.background = colors[type] || colors.info;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => notification.remove(), 300);
    }, 4000);
}

const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn { from { transform: translateX(400px); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
    @keyframes slideOut { from { transform: translateX(0); opacity: 1; } to { transform: translateX(400px); opacity: 0; } }
`;
document.head.appendChild(style);

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function addLogoutButton() {
    const header = document.querySelector('.admin-header');
    if (header) {
        const logoutBtn = document.createElement('button');
        logoutBtn.className = 'btn btn-danger';
        logoutBtn.style.cssText = 'position: absolute; top: 20px; right: 20px;';
        logoutBtn.textContent = '🚪 Logout';
        logoutBtn.onclick = () => {
            localStorage.clear();
            window.location.href = '/';
        };
        header.appendChild(logoutBtn);
    }
}

document.addEventListener('DOMContentLoaded', addLogoutButton);

let currentPostsPage = 0;
const POSTS_PER_PAGE = 20;

async function loadCrawlHistory() {
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/crawl-history?limit=50`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const data = await response.json();
        renderCrawlHistory(data.crawl_runs || []);

    } catch (error) {
        console.error('Error loading crawl history:', error);
        showNotification('Error loading crawl history', 'error');
    }
}

function renderCrawlHistory(crawlRuns) {
    const container = document.getElementById('crawl-history-list');
    container.innerHTML = '';

    if (crawlRuns.length === 0) {
        container.innerHTML = '<p style="color: #666; padding: 20px; text-align: center;">No crawl runs yet. Run the crawler to get started!</p>';
        return;
    }

    crawlRuns.forEach(run => {
        const item = document.createElement('div');
        item.className = `crawl-item ${run.status}`;
        item.onclick = () => loadCrawlDetails(run.id);
        
        const statusIcon = run.status === 'completed' ? '✅' : run.status === 'failed' ? '❌' : '⏳';
        
        item.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <div style="font-weight: 600; margin-bottom: 5px; font-size: 1.05em;">
                        ${statusIcon} Crawl #${run.id}
                    </div>
                    <div style="font-size: 0.85em; color: #666;">
                        Started: ${new Date(run.started_at).toLocaleString()}<br>
                        ${run.completed_at ? `Completed: ${new Date(run.completed_at).toLocaleString()}<br>` : ''}
                        ${run.hours_back ? `Time Range: ${run.hours_back} hours | ` : ''}
                        ${run.min_score ? `Min Score: ${run.min_score}` : ''}
                    </div>
                </div>
                <div style="text-align: right;">
                    <div style="font-size: 1.5em; font-weight: bold; color: #667eea;">${run.total_saved || 0}</div>
                    <div style="font-size: 0.8em; color: #666;">posts saved</div>
                </div>
            </div>
        `;
        container.appendChild(item);
    });
}

async function loadCrawlDetails(crawlId) {
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/crawl-history/${crawlId}/posts`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const data = await response.json();
        const detailDiv = document.getElementById('crawl-detail');
        const titleDiv = document.getElementById('crawl-detail-title');
        const contentDiv = document.getElementById('crawl-detail-content');
        
        detailDiv.style.display = 'block';
        titleDiv.textContent = `📋 Crawl #${crawlId} - ${data.posts.length} Posts`;
        
        if (data.posts.length === 0) {
            contentDiv.innerHTML = '<p style="text-align: center; color: #666;">No posts found for this crawl</p>';
        } else {
            contentDiv.innerHTML = data.posts.map(post => renderPostItem(post)).join('');
        }

    } catch (error) {
        console.error('Error loading crawl details:', error);
        showNotification('Error loading crawl details', 'error');
    }
}

async function loadPosts() {
    try {
        const token = localStorage.getItem('auth_token');
        const statusFilter = document.getElementById('posts-filter-status').value;
        const crawlFilter = document.getElementById('posts-filter-crawl').value;
        
        let url = `${API_BASE}/api/admin/posts?limit=${POSTS_PER_PAGE}&offset=${currentPostsPage * POSTS_PER_PAGE}`;
        if (statusFilter) url += `&reply_status=${statusFilter}`;
        if (crawlFilter) url += `&crawl_id=${crawlFilter}`;

        const response = await fetch(url, {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const data = await response.json();
        updatePostsStats(data.stats);
        renderPosts(data.posts || []);
        renderPostsPagination(data.total || 0);

    } catch (error) {
        console.error('Error loading posts:', error);
        showNotification('Error loading posts', 'error');
    }
}

function updatePostsStats(stats) {
    document.getElementById('total-posts').textContent = stats.total || 0;
    document.getElementById('dm-count').textContent = stats.send_dm || 0;
    document.getElementById('comment-count').textContent = stats.send_comment || 0;
    document.getElementById('not-interesting-count').textContent = stats.not_interesting || 0;
    document.getElementById('pending-count').textContent = stats.pending || 0;
}

function getStatusClass(replyStatus) {
    switch(replyStatus) {
        case 'send_dm': return 'send-dm';
        case 'send_comment': return 'send-comment';
        case 'not_interesting': return 'not-interesting';
        default: return 'pending';
    }
}

function getStatusLabel(replyStatus) {
    switch(replyStatus) {
        case 'send_dm': return '<span class="status-label green"><span class="status-dot green"></span>Send DM</span>';
        case 'send_comment': return '<span class="status-label yellow"><span class="status-dot yellow"></span>Send Comment</span>';
        case 'not_interesting': return '<span class="status-label red"><span class="status-dot red"></span>Not Interesting</span>';
        default: return '<span class="status-label gray"><span class="status-dot gray"></span>Pending</span>';
    }
}

function renderPostItem(post) {
    const statusClass = getStatusClass(post.reply_status);
    const statusLabel = getStatusLabel(post.reply_status);
    const postUrl = post.reddit_url || `https://reddit.com/r/${post.subreddit}/comments/${post.reddit_post_id}`;
    
    return `
        <div class="post-item ${statusClass}" data-post-id="${post.id}">
            <div class="post-info">
                <div class="post-title">${escapeHtml(post.title)}</div>
                <div class="post-meta">
                    ${statusLabel} &nbsp;•&nbsp; 
                    <strong>r/${post.subreddit}</strong> &nbsp;•&nbsp; 
                    ${new Date(post.created_utc || post.fetched_at).toLocaleString()}
                    ${post.relevance_score ? ` &nbsp;•&nbsp; Score: ${post.relevance_score}` : ''}
                    ${post.replied_at ? `<br>Classified: ${new Date(post.replied_at).toLocaleString()} by ${post.replied_by || 'unknown'}` : ''}
                </div>
                ${(post.reply_status === 'send_dm' || post.reply_status === 'send_comment') ? renderAIReplyBox(post) : ''}
            </div>
            <div class="post-actions">
                <a href="${postUrl}" target="_blank" class="btn btn-secondary" title="View on Reddit">🔗 View</a>
                <button class="btn btn-success" onclick="classifyPost(${post.id}, 'send_dm')" ${post.reply_status === 'send_dm' ? 'disabled' : ''}>🟢 DM</button>
                <button class="btn btn-warning" onclick="classifyPost(${post.id}, 'send_comment')" ${post.reply_status === 'send_comment' ? 'disabled' : ''}>🟡 Comment</button>
                <button class="btn btn-danger" onclick="classifyPost(${post.id}, 'not_interesting')" ${post.reply_status === 'not_interesting' ? 'disabled' : ''}>🔴 Skip</button>
            </div>
        </div>
    `;
}

function renderAIReplyBox(post) {
    const replyType = post.reply_status === 'send_dm' ? 'DM' : 'Comment';
    const placeholder = post.reply_status === 'send_dm' 
        ? generateDMSuggestion(post) 
        : generateCommentSuggestion(post);
    
    return `
        <div class="ai-reply-box">
            <h5>🤖 Suggested ${replyType} (AI-Generated)</h5>
            <textarea id="ai-reply-${post.id}" readonly>${placeholder}</textarea>
            <button class="btn btn-primary copy-btn" onclick="copyAIReply(${post.id})">📋 Copy to Clipboard</button>
        </div>
    `;
}

function generateDMSuggestion(post) {
    return `Hi there!

I noticed your post about "${truncate(post.title, 50)}" and thought I might be able to help.

[CUSTOMIZE YOUR MESSAGE HERE - Add specific value proposition based on the post content]

Would you be open to a quick chat? I'd love to learn more about your situation and see if there's a way I can assist.

Best regards`;
}

function generateCommentSuggestion(post) {
    return `Great question! Based on what you're describing, here are a few thoughts:

[CUSTOMIZE YOUR COMMENT HERE - Add helpful, relevant information]

Feel free to reach out if you'd like to discuss further. Happy to help!`;
}

function truncate(text, maxLen) {
    if (!text) return '';
    return text.length > maxLen ? text.substring(0, maxLen) + '...' : text;
}

function copyAIReply(postId) {
    const textarea = document.getElementById(`ai-reply-${postId}`);
    if (textarea) {
        textarea.select();
        document.execCommand('copy');
        showNotification('Copied to clipboard!', 'success');
    }
}

function renderPosts(posts) {
    const container = document.getElementById('posts-list');
    container.innerHTML = '';

    if (posts.length === 0) {
        container.innerHTML = '<p style="color: #666; padding: 30px; text-align: center;">No posts found. Try adjusting your filters or run the crawler.</p>';
        return;
    }

    container.innerHTML = posts.map(post => renderPostItem(post)).join('');
}

function renderPostsPagination(total) {
    const container = document.getElementById('posts-pagination');
    const totalPages = Math.ceil(total / POSTS_PER_PAGE);
    
    if (totalPages <= 1) {
        container.innerHTML = '';
        return;
    }

    container.innerHTML = `
        <button class="btn btn-primary" onclick="changePostsPage(${currentPostsPage - 1})" ${currentPostsPage === 0 ? 'disabled' : ''}>◀ Previous</button>
        <span>Page ${currentPostsPage + 1} of ${totalPages}</span>
        <button class="btn btn-primary" onclick="changePostsPage(${currentPostsPage + 1})" ${currentPostsPage >= totalPages - 1 ? 'disabled' : ''}>Next ▶</button>
    `;
}

function changePostsPage(page) {
    currentPostsPage = page;
    loadPosts();
}

async function classifyPost(postId, classification) {
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/posts/${postId}/reply-status`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                reply_status: classification,
                replied_by: 'admin'
            })
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const labels = { send_dm: 'Send DM', send_comment: 'Send Comment', not_interesting: 'Not Interesting' };
        showNotification(`Post marked as "${labels[classification]}"`, 'success');
        loadPosts();

    } catch (error) {
        console.error('Error classifying post:', error);
        showNotification('Error classifying post', 'error');
    }
}

async function loadCrawlHistoryForFilter() {
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch(`${API_BASE}/api/admin/crawl-history?limit=100`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) return;

        const data = await response.json();
        const select = document.getElementById('posts-filter-crawl');
        select.innerHTML = '<option value="">All Crawls</option>';
        
        (data.crawl_runs || []).forEach(run => {
            const option = document.createElement('option');
            option.value = run.id;
            option.textContent = `Crawl #${run.id} - ${new Date(run.started_at).toLocaleDateString()} (${run.total_saved || 0} posts)`;
            select.appendChild(option);
        });

    } catch (error) {
        console.error('Error loading crawl history for filter:', error);
    }
}
