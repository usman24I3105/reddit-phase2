/**
 * Authentication Management
 */
class AuthManager {
    constructor() {
        this.isAuthenticated = false;
        this.workerId = null;
        this.loadAuthState();
    }

    loadAuthState() {
        const token = localStorage.getItem('auth_token');
        const workerId = localStorage.getItem('worker_id');
        
        if (token && workerId) {
            this.isAuthenticated = true;
            this.workerId = workerId;
        }
    }

    login(token, workerId) {
        localStorage.setItem('auth_token', token);
        localStorage.setItem('worker_id', workerId);
        this.isAuthenticated = true;
        this.workerId = workerId;
    }

    logout() {
        localStorage.removeItem('auth_token');
        localStorage.removeItem('worker_id');
        this.isAuthenticated = false;
        this.workerId = null;
    }

    getWorkerId() {
        return this.workerId || localStorage.getItem('worker_id');
    }
}

// Export singleton instance
const auth = new AuthManager();






