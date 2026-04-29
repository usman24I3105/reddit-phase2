const API_BASE_URL = window.location.origin;

class ApiClient {
    constructor() {
        this.baseURL = API_BASE_URL;
    }

    async request(endpoint, options = {}) {
        const token = localStorage.getItem('auth_token');
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const config = {
            ...options,
            headers,
        };

        try {
            const response = await fetch(`${this.baseURL}${endpoint}`, config);
            
            if (response.status === 401) {
                localStorage.removeItem('auth_token');
                localStorage.removeItem('worker_id');
                window.location.href = '/#/login';
                throw new Error('Unauthorized');
            }

            if (!response.ok) {
                const error = await response.json().catch(() => ({ detail: 'Request failed' }));
                throw new Error(error.detail || `HTTP ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API request failed:', error);
            throw error;
        }
    }

    async login(email, password) {
        const response = await fetch(`${this.baseURL}/api/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email, password }),
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({ error: 'Login failed' }));
            throw new Error(error.error || error.detail || `HTTP ${response.status}`);
        }

        return await response.json();
    }

    async checkAuth() {
        return this.request('/api/auth/check');
    }

    async getPosts(status = null, subreddit = null, limit = null, crawl_id = null) {
        const params = new URLSearchParams();
        if (status) params.append('status', status);
        if (subreddit) params.append('subreddit', subreddit);
        if (limit) params.append('limit', limit);
        if (crawl_id) params.append('crawl_id', crawl_id);

        const query = params.toString();
        return this.request(`/api/posts${query ? '?' + query : ''}`);
    }

    async getCrawlHistory(limit = 50) {
        return this.request(`/api/crawl-history?limit=${limit}`);
    }

    async assignPost(postId, workerId) {
        return this.request(`/api/posts/${postId}/assign`, {
            method: 'POST',
            body: JSON.stringify({ worker_id: workerId }),
        });
    }

    async replyToPost(postId, commentText, workerId) {
        return this.request(`/api/posts/${postId}/reply`, {
            method: 'POST',
            body: JSON.stringify({
                comment_text: commentText,
                worker_id: workerId,
            }),
        });
    }

    async getComments(postId, limit = 50, fetchFromReddit = false) {
        const params = new URLSearchParams();
        params.append('limit', limit);
        params.append('fetch_from_reddit', fetchFromReddit ? 'true' : 'false');
        const url = `/api/posts/${postId}/comments?${params.toString()}`;
        console.log(`API: Fetching comments from ${url}`);
        return this.request(url);
    }

    async triggerCrawler(hoursBack = null, daysBack = null, customStart = null) {
        return this.request('/api/crawler/trigger', {
            method: 'POST',
            body: JSON.stringify({
                hours_back: hoursBack,
                days_back: daysBack,
                custom_start: customStart,
            }),
        });
    }

    async runCrawler(timeWindowHours = 12, subreddits = null, limitPerSubreddit = null) {
        return this.request('/api/crawler/run', {
            method: 'POST',
            body: JSON.stringify({
                time_window_hours: timeWindowHours,
                subreddits: subreddits,
                limit_per_subreddit: limitPerSubreddit,
            }),
        });
    }

    async getCrawlerStatus() {
        return this.request('/api/crawler/status');
    }

    async applyRuntimeFilter(keywords) {
        return this.request('/api/posts/apply-filter', {
            method: 'POST',
            body: JSON.stringify({
                keywords: keywords,
            }),
        });
    }

    async getPostKeywords(postId) {
        return this.request(`/api/analytics/posts/${postId}/keywords`);
    }

    async classifyPost(postId, classification, workerId) {
        return this.request(`/api/posts/${postId}/classify`, {
            method: 'POST',
            body: JSON.stringify({
                classification: classification,
                worker_id: workerId,
            }),
        });
    }

    async generateAIReply(postId, classification) {
        return this.request(`/api/posts/${postId}/generate-reply`, {
            method: 'POST',
            body: JSON.stringify({
                classification: classification,
            }),
        });
    }
}

const api = new ApiClient();






