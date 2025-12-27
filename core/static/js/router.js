/**
 * Simple Client-Side Router
 */
class Router {
    constructor() {
        this.routes = {};
        this.currentRoute = null;
        this.init();
    }

    init() {
        // Listen for hash changes
        window.addEventListener('hashchange', () => this.handleRoute());
        // Handle initial route
        this.handleRoute();
    }

    register(path, handler) {
        this.routes[path] = handler;
    }

    navigate(path) {
        window.location.hash = path;
    }

    handleRoute() {
        let hash = window.location.hash.slice(1);
        if (!hash || hash === '/') {
            hash = '/dashboard';
        }
        const path = hash.split('?')[0]; // Remove query params
        
        // Check for exact match first
        if (this.routes[path]) {
            this.currentRoute = path;
            this.routes[path]();
            return;
        }

        // Check for parameterized routes
        for (const route in this.routes) {
            const routePattern = route.replace(/:\w+/g, '([^/]+)');
            const regex = new RegExp(`^${routePattern}$`);
            const match = path.match(regex);
            
            if (match) {
                this.currentRoute = route;
                const params = this.extractParams(route, path);
                this.routes[route](params);
                return;
            }
        }

        // Default to dashboard if not found
        this.navigate('/dashboard');
    }

    extractParams(route, hash) {
        const routeParts = route.split('/');
        const hashParts = hash.split('/');
        const params = {};
        
        routeParts.forEach((part, index) => {
            if (part.startsWith(':')) {
                const paramName = part.slice(1);
                params[paramName] = hashParts[index];
            }
        });
        
        return params;
    }

    getCurrentRoute() {
        return this.currentRoute;
    }
}

// Export singleton instance
const router = new Router();

