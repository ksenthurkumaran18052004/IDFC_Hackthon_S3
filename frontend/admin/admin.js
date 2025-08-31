// Admin Dashboard JavaScript
class AdminDashboard {
    constructor() {
        this.currentSection = 'dashboard';
        this.charts = {};
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadDashboard();
        this.setupCharts();
    }

    setupEventListeners() {
        // Analytics period change
        document.getElementById('analytics-period')?.addEventListener('change', (e) => {
            this.refreshAnalytics();
        });
    }

    showSection(sectionName) {
        // Hide all sections
        document.querySelectorAll('.section').forEach(section => {
            section.style.display = 'none';
        });
        
        // Show selected section
        document.getElementById(`${sectionName}-section`).style.display = 'block';
        
        // Update navigation
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
        event.target.classList.add('active');
        
        this.currentSection = sectionName;
        
        // Load section data
        switch(sectionName) {
            case 'dashboard':
                this.loadDashboard();
                break;
            case 'users':
                this.loadUsers();
                break;
            case 'agents':
                this.loadAgents();
                break;
            case 'tickets':
                this.loadTickets();
                break;
            case 'analytics':
                this.loadAnalytics();
                break;
            case 'knowledge':
                this.loadKnowledgeBase();
                break;
            case 'fraud':
                this.loadFraudAlerts();
                break;
            case 'system':
                this.loadSystemHealth();
                break;
        }
    }

    async loadDashboard() {
        try {
            const response = await fetch('/api/admin/dashboard');
            const data = await response.json();
            
            // Update stats cards with safety checks
            const totalCustomersEl = document.getElementById('total-customers');
            const totalAgentsEl = document.getElementById('total-agents');
            const totalTicketsEl = document.getElementById('total-tickets');
            const activeConversationsEl = document.getElementById('active-conversations');
            
            if (totalCustomersEl) totalCustomersEl.textContent = data.total_customers || '0';
            if (totalAgentsEl) totalAgentsEl.textContent = data.total_agents || '0';
            if (totalTicketsEl) totalTicketsEl.textContent = data.total_tickets || '0';
            if (activeConversationsEl) activeConversationsEl.textContent = data.active_conversations || '0';
            
            // Load recent activity
            // this.loadRecentConversations(); // Temporarily disabled
            // this.loadRecentTickets(); // Temporarily disabled
            
        } catch (error) {
            console.error('Error loading dashboard:', error);
            this.showAlert('Error loading dashboard data', 'danger');
        }
    }

    async loadUsers() {
        try {
            const response = await fetch('/api/auth/users');
            const users = await response.json();
            
            const tbody = document.getElementById('users-table-body');
            if (!tbody) {
                console.warn('Users table body not found');
                return;
            }
            
            tbody.innerHTML = '';
            
            if (!Array.isArray(users)) {
                console.error('Users data is not an array:', users);
                tbody.innerHTML = '<tr><td colspan="6" class="text-center text-danger">Error: Invalid users data</td></tr>';
                return;
            }
            
            users.forEach(user => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${user.first_name || ''} ${user.last_name || ''}</td>
                    <td>${user.email || 'N/A'}</td>
                    <td><span class="badge bg-primary">${user.role || 'Unknown'}</span></td>
                    <td>
                        <span class="badge ${user.is_active ? 'bg-success' : 'bg-danger'}">
                            ${user.is_active ? 'Active' : 'Inactive'}
                        </span>
                    </td>
                    <td>${user.last_login ? new Date(user.last_login).toLocaleDateString() : 'Never'}</td>
                    <td>
                        <button class="btn btn-sm btn-outline-primary" onclick="adminDashboard.toggleUserStatus('${user.id || ''}', ${user.is_active})">
                            ${user.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                    </td>
                `;
                tbody.appendChild(row);
            });
            
        } catch (error) {
            console.error('Error loading users:', error);
            this.showAlert('Error loading users', 'danger');
        }
    }

    async loadAgents() {
        try {
            const response = await fetch('/api/admin/agents/performance');
            const agents = await response.json();
            
            const container = document.getElementById('agents-performance');
            if (!container) {
                console.warn('Agents performance container not found');
                return;
            }
            
            container.innerHTML = '';
            
            if (!Array.isArray(agents)) {
                console.error('Agents data is not an array:', agents);
                container.innerHTML = '<div class="alert alert-danger">Error: Invalid agents data</div>';
                return;
            }
            
            agents.forEach(agent => {
                const agentCard = document.createElement('div');
                agentCard.className = 'card mb-3';
                agentCard.innerHTML = `
                    <div class="card-body">
                        <div class="row">
                            <div class="col-md-3">
                                <h6>${agent.agent_id || 'Unknown'}</h6>
                                <small class="text-muted">${Array.isArray(agent.skills) ? agent.skills.join(', ') : 'No skills'}</small>
                            </div>
                            <div class="col-md-3">
                                <div class="text-center">
                                    <h4 class="text-primary">${agent.tickets_resolved || 0}</h4>
                                    <small>Resolved</small>
                                </div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-center">
                                    <h4 class="text-success">${agent.resolution_rate ? agent.resolution_rate.toFixed(1) : 0}%</h4>
                                    <small>Resolution Rate</small>
                                </div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-center">
                                    <h4 class="text-warning">${agent.avg_resolution_time_minutes || 0}</h4>
                                    <small>Avg Time (min)</small>
                                </div>
                            </div>
                        </div>
                        <div class="mt-3">
                            <span class="badge bg-info">${agent.current_status || 'Unknown'}</span>
                            <span class="badge bg-secondary">${Array.isArray(agent.languages) ? agent.languages.join(', ') : 'No languages'}</span>
                        </div>
                    </div>
                `;
                container.appendChild(agentCard);
            });
            
        } catch (error) {
            console.error('Error loading agents:', error);
            this.showAlert('Error loading agents', 'danger');
        }
    }

    async loadTickets() {
        try {
            const response = await fetch('/api/admin/tickets/overview');
            const data = await response.json();
            
            const container = document.getElementById('ticket-overview');
            container.innerHTML = `
                <div class="row">
                    <div class="col-md-6">
                        <h6>Status Distribution</h6>
                        <div class="mb-2">
                            <span class="badge bg-warning">${data.status_counts.open} Open</span>
                            <span class="badge bg-primary">${data.status_counts.in_progress} In Progress</span>
                            <span class="badge bg-success">${data.status_counts.resolved} Resolved</span>
                            <span class="badge bg-danger">${data.status_counts.escalated} Escalated</span>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <h6>Priority Distribution</h6>
                        <div class="mb-2">
                            <span class="badge bg-success">${data.priority_counts.low} Low</span>
                            <span class="badge bg-warning">${data.priority_counts.medium} Medium</span>
                            <span class="badge bg-danger">${data.priority_counts.high} High</span>
                            <span class="badge bg-dark">${data.priority_counts.urgent} Urgent</span>
                        </div>
                    </div>
                </div>
                <div class="mt-4">
                    <h6>Recent Tickets</h6>
                    <div class="table-responsive">
                        <table class="table table-sm">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>Subject</th>
                                    <th>Customer</th>
                                    <th>Status</th>
                                    <th>Priority</th>
                                </tr>
                            </thead>
                            <tbody>
                                ${data.recent_tickets.map(ticket => `
                                    <tr>
                                        <td>${ticket.ticket_id}</td>
                                        <td>${ticket.subject}</td>
                                        <td>${ticket.customer_name || 'Unknown'}</td>
                                        <td><span class="badge bg-${this.getStatusColor(ticket.status)}">${ticket.status}</span></td>
                                        <td><span class="badge bg-${this.getPriorityColor(ticket.priority)}">${ticket.priority}</span></td>
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>
                </div>
            `;
            
        } catch (error) {
            console.error('Error loading tickets:', error);
            this.showAlert('Error loading tickets', 'danger');
        }
    }

    async loadAnalytics() {
        try {
            const period = document.getElementById('analytics-period').value;
            // Load KPI cards
            await this.loadKpis(period);
            
            // Load performance trends
            const trendsResponse = await fetch(`/api/analytics/performance-trends?days=${period}`);
            const trends = await trendsResponse.json();
            
            const trendsContainer = document.getElementById('performance-trends');
            trendsContainer.innerHTML = '';
            
            trends.forEach(trend => {
                const trendCard = document.createElement('div');
                trendCard.className = 'card mb-3';
                trendCard.innerHTML = `
                    <div class="card-body">
                        <h6>${trend.metric_name}</h6>
                        <div class="row">
                            <div class="col-md-4">
                                <div class="text-center">
                                    <h5 class="text-primary">${trend.current_value}</h5>
                                    <small>Current</small>
                                </div>
                            </div>
                            <div class="col-md-4">
                                <div class="text-center">
                                    <h5 class="text-muted">${trend.previous_value}</h5>
                                    <small>Previous</small>
                                </div>
                            </div>
                            <div class="col-md-4">
                                <div class="text-center">
                                    <h5 class="text-${trend.trend === 'improving' ? 'success' : 'danger'}">
                                        ${trend.change_percentage > 0 ? '+' : ''}${trend.change_percentage}%
                                    </h5>
                                    <small>${trend.trend}</small>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
                trendsContainer.appendChild(trendCard);
            });
            
            // Load multilingual analytics
            const multilingualResponse = await fetch(`/api/analytics/multilingual-support`);
            const multilingual = await multilingualResponse.json();
            
            const multilingualContainer = document.getElementById('multilingual-analytics');
            multilingualContainer.innerHTML = `
                <div class="mb-3">
                    <h6>Language Distribution</h6>
                    ${Object.entries(multilingual.language_distribution).map(([lang, count]) => `
                        <div class="d-flex justify-content-between mb-2">
                            <span>${this.getLanguageName(lang)}</span>
                            <span class="badge bg-primary">${count}</span>
                        </div>
                    `).join('')}
                </div>
                <div class="mb-3">
                    <h6>Language Satisfaction</h6>
                    ${Object.entries(multilingual.language_satisfaction).map(([lang, rating]) => `
                        <div class="d-flex justify-content-between mb-2">
                            <span>${this.getLanguageName(lang)}</span>
                            <span class="badge bg-${rating >= 4 ? 'success' : rating >= 3 ? 'warning' : 'danger'}">${rating}/5</span>
                        </div>
                    `).join('')}
                </div>
            `;
            
        } catch (error) {
            console.error('Error loading analytics:', error);
            this.showAlert('Error loading analytics', 'danger');
        }
    }

    async loadKpis(period) {
        try {
            // Customer Experience KPIs
            const cxRes = await fetch(`/api/analytics/kpis/customer-experience?days=${period}`);
            const cx = await cxRes.json();
            document.getElementById('kpi-csat').textContent = cx.csat?.toFixed ? cx.csat.toFixed(2) : cx.csat;
            document.getElementById('kpi-nps').textContent = `NPS: ${cx.nps}`;
            document.getElementById('kpi-digital').textContent = `Digital Adoption: ${cx.digital_adoption_rate}%`;

            // Operational Efficiency KPIs
            const opRes = await fetch(`/api/analytics/kpis/operational-efficiency?days=${period}`);
            const op = await opRes.json();
            document.getElementById('kpi-aht').textContent = op.aht_minutes;
            document.getElementById('kpi-fcr').textContent = `FCR: ${op.fcr_rate}%`;
            document.getElementById('kpi-cts').textContent = `Cost-to-Serve: $${op.cost_to_serve}`;

            // Compliance & Risk KPIs
            const crRes = await fetch(`/api/analytics/kpis/compliance-risk?days=${period}`);
            const cr = await crRes.json();
            document.getElementById('kpi-privacy').textContent = cr.data_privacy_incidents;
            document.getElementById('kpi-audit').textContent = `Audit Coverage: ${cr.audit_log_coverage}%`;
            document.getElementById('kpi-ethics').textContent = `Ethical AI: ${cr.ethical_ai_compliance}%`;
            document.getElementById('kpi-pii').textContent = `PII in Requests: ${cr.pii_in_requests_rate}%`;
        } catch (e) {
            console.error('Error loading KPIs:', e);
            this.showAlert('Error loading KPIs', 'danger');
        }
    }

    async loadKnowledgeBase() {
        try {
            const response = await fetch('/api/admin/knowledge-base');
            const articles = await response.json();
            
            const container = document.getElementById('knowledge-articles');
            container.innerHTML = '';
            
            articles.forEach(article => {
                const articleCard = document.createElement('div');
                articleCard.className = 'card mb-3';
                articleCard.innerHTML = `
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-start">
                            <div>
                                <h6>${article.title}</h6>
                                <p class="text-muted mb-2">${article.content.substring(0, 150)}...</p>
                                <div class="mb-2">
                                    <span class="badge bg-primary">${article.category}</span>
                                    <span class="badge bg-secondary">${article.subcategory}</span>
                                    <span class="badge bg-info">${article.language}</span>
                                </div>
                                <small class="text-muted">
                                    Created: ${new Date(article.created_at).toLocaleDateString()} | 
                                    Views: ${article.view_count} | 
                                    Helpful: ${article.helpful_count}
                                </small>
                            </div>
                            <div>
                                <button class="btn btn-sm btn-outline-primary" onclick="adminDashboard.editArticle('${article.id}')">
                                    <i class="fas fa-edit"></i>
                                </button>
                                <button class="btn btn-sm btn-outline-danger" onclick="adminDashboard.deleteArticle('${article.id}')">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </div>
                        </div>
                    </div>
                `;
                container.appendChild(articleCard);
            });
            
        } catch (error) {
            console.error('Error loading knowledge base:', error);
            this.showAlert('Error loading knowledge base', 'danger');
        }
    }

    async loadFraudAlerts() {
        try {
            const response = await fetch('/api/admin/fraud-alerts');
            const alerts = await response.json();
            
            const container = document.getElementById('fraud-alerts');
            container.innerHTML = '';
            
            alerts.forEach(alert => {
                const alertCard = document.createElement('div');
                alertCard.className = 'card mb-3 border-danger';
                alertCard.innerHTML = `
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-start">
                            <div>
                                <h6 class="text-danger">${alert.alert_type}</h6>
                                <p class="mb-2">${alert.description}</p>
                                <div class="mb-2">
                                    <span class="badge bg-danger">${alert.severity}</span>
                                    <span class="badge bg-${alert.status === 'open' ? 'warning' : 'success'}">${alert.status}</span>
                                </div>
                                <small class="text-muted">
                                    Customer: ${alert.customer_name || 'Unknown'} | 
                                    Detected: ${new Date(alert.detected_at).toLocaleDateString()}
                                </small>
                            </div>
                            <div>
                                <button class="btn btn-sm btn-outline-primary" onclick="adminDashboard.updateFraudAlert('${alert.id}')">
                                    <i class="fas fa-edit"></i>
                                </button>
                            </div>
                        </div>
                    </div>
                `;
                container.appendChild(alertCard);
            });
            
            // Load fraud stats
            const statsResponse = await fetch('/api/analytics/fraud-detection');
            const stats = await statsResponse.json();
            
            const statsContainer = document.getElementById('fraud-stats');
            statsContainer.innerHTML = `
                <div class="text-center">
                    <h3 class="text-danger">${stats.overview.total_alerts}</h3>
                    <p>Total Alerts</p>
                </div>
                <div class="row text-center">
                    <div class="col-6">
                        <h5 class="text-success">${stats.overview.resolved_alerts}</h5>
                        <small>Resolved</small>
                    </div>
                    <div class="col-6">
                        <h5 class="text-warning">${stats.overview.false_positives}</h5>
                        <small>False Positives</small>
                    </div>
                </div>
                <div class="mt-3">
                    <h6>Detection Accuracy</h6>
                    <div class="progress">
                        <div class="progress-bar bg-success" style="width: ${stats.overview.detection_accuracy}%">
                            ${stats.overview.detection_accuracy}%
                        </div>
                    </div>
                </div>
            `;
            
        } catch (error) {
            console.error('Error loading fraud alerts:', error);
            this.showAlert('Error loading fraud alerts', 'danger');
        }
    }

    async loadSystemHealth() {
        try {
            const response = await fetch('/api/admin/system/health');
            const health = await response.json();
            
            const statusContainer = document.getElementById('system-status');
            statusContainer.innerHTML = `
                <div class="mb-3">
                    <h6>Database Status</h6>
                    <span class="badge bg-${health.database === 'healthy' ? 'success' : 'danger'}">
                        ${health.database.toUpperCase()}
                    </span>
                </div>
                <div class="mb-3">
                    <h6>System Metrics</h6>
                    <div class="row">
                        <div class="col-6">
                            <small>Total Users</small>
                            <h5>${health.metrics.total_users}</h5>
                        </div>
                        <div class="col-6">
                            <small>Active Users</small>
                            <h5>${health.metrics.active_users}</h5>
                        </div>
                    </div>
                    <div class="row">
                        <div class="col-6">
                            <small>Total Customers</small>
                            <h5>${health.metrics.total_customers}</h5>
                        </div>
                        <div class="col-6">
                            <small>Total Conversations</small>
                            <h5>${health.metrics.total_conversations}</h5>
                        </div>
                    </div>
                </div>
                <div>
                    <h6>Recent Activity</h6>
                    <small class="text-muted">Last updated: ${new Date(health.timestamp).toLocaleString()}</small>
                </div>
            `;
            
            const dbContainer = document.getElementById('database-status');
            dbContainer.innerHTML = `
                <div class="text-center">
                    <i class="fas fa-database fa-3x text-${health.database === 'healthy' ? 'success' : 'danger'} mb-3"></i>
                    <h6>Database Connection</h6>
                    <p class="text-${health.database === 'healthy' ? 'success' : 'danger'}">
                        ${health.database === 'healthy' ? 'Connected and operational' : 'Connection failed'}
                    </p>
                </div>
            `;
            
        } catch (error) {
            console.error('Error loading system health:', error);
            this.showAlert('Error loading system health', 'danger');
        }
    }

    setupCharts() {
        // Ticket Status Chart
        const ticketCtx = document.getElementById('ticketStatusChart')?.getContext('2d');
        if (ticketCtx) {
            this.charts.ticketStatus = new Chart(ticketCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Open', 'In Progress', 'Resolved', 'Escalated'],
                    datasets: [{
                        data: [12, 19, 3, 5],
                        backgroundColor: ['#ffc107', '#007bff', '#28a745', '#dc3545']
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            });
        }

        // Satisfaction Chart
        const satisfactionCtx = document.getElementById('satisfactionChart')?.getContext('2d');
        if (satisfactionCtx) {
            this.charts.satisfaction = new Chart(satisfactionCtx, {
                type: 'line',
                data: {
                    labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                    datasets: [{
                        label: 'Customer Satisfaction',
                        data: [4.2, 4.1, 4.3, 4.5, 4.4, 4.6],
                        borderColor: '#28a745',
                        backgroundColor: 'rgba(40, 167, 69, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 5
                        }
                    }
                }
            });
        }
    }

    // Modal functions
    showCreateUserModal() {
        const modal = new bootstrap.Modal(document.getElementById('createUserModal'));
        modal.show();
    }

    showCreateAgentModal() {
        const modal = new bootstrap.Modal(document.getElementById('createAgentModal'));
        modal.show();
    }

    showCreateArticleModal() {
        const modal = new bootstrap.Modal(document.getElementById('createArticleModal'));
        modal.show();
    }

    // CRUD operations
    async createUser() {
        try {
            const form = document.getElementById('createUserForm');
            const formData = new FormData(form);
            const userData = Object.fromEntries(formData.entries());
            
            const response = await fetch('/api/auth/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(userData)
            });
            
            if (response.ok) {
                this.showAlert('User created successfully', 'success');
                bootstrap.Modal.getInstance(document.getElementById('createUserModal')).hide();
                form.reset();
                this.loadUsers();
            } else {
                const error = await response.json();
                this.showAlert(`Error creating user: ${error.detail}`, 'danger');
            }
        } catch (error) {
            console.error('Error creating user:', error);
            this.showAlert('Error creating user', 'danger');
        }
    }

    async createAgent() {
        try {
            const form = document.getElementById('createAgentForm');
            const formData = new FormData(form);
            const agentData = Object.fromEntries(formData.entries());
            
            // Parse skills and languages
            agentData.skills = agentData.skills.split(',').map(s => s.trim());
            agentData.languages = agentData.languages.split(',').map(l => l.trim());
            
            const response = await fetch('/api/agent/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(agentData)
            });
            
            if (response.ok) {
                this.showAlert('Agent created successfully', 'success');
                bootstrap.Modal.getInstance(document.getElementById('createAgentModal')).hide();
                form.reset();
                this.loadAgents();
            } else {
                const error = await response.json();
                this.showAlert(`Error creating agent: ${error.detail}`, 'danger');
            }
        } catch (error) {
            console.error('Error creating agent:', error);
            this.showAlert('Error creating agent', 'danger');
        }
    }

    async createArticle() {
        try {
            const form = document.getElementById('createArticleForm');
            const formData = new FormData(form);
            const articleData = Object.fromEntries(formData.entries());
            
            // Parse tags
            articleData.tags = articleData.tags.split(',').map(t => t.trim());
            
            const response = await fetch('/api/admin/knowledge-base', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(articleData)
            });
            
            if (response.ok) {
                this.showAlert('Article created successfully', 'success');
                bootstrap.Modal.getInstance(document.getElementById('createArticleModal')).hide();
                form.reset();
                this.loadKnowledgeBase();
            } else {
                const error = await response.json();
                this.showAlert(`Error creating article: ${error.detail}`, 'danger');
            }
        } catch (error) {
            console.error('Error creating article:', error);
            this.showAlert('Error creating article', 'danger');
        }
    }

    // Utility functions
    getStatusColor(status) {
        const colors = {
            'open': 'warning',
            'in_progress': 'primary',
            'resolved': 'success',
            'closed': 'secondary',
            'escalated': 'danger'
        };
        return colors[status] || 'secondary';
    }

    getPriorityColor(priority) {
        const colors = {
            'low': 'success',
            'medium': 'warning',
            'high': 'danger',
            'urgent': 'dark'
        };
        return colors[priority] || 'secondary';
    }

    getLanguageName(code) {
        const languages = {
            'en': 'English',
            'hi': 'Hindi',
            'ta': 'Tamil',
            'te': 'Telugu',
            'bn': 'Bengali',
            'mr': 'Marathi',
            'gu': 'Gujarati',
            'kn': 'Kannada',
            'ml': 'Malayalam',
            'pa': 'Punjabi'
        };
        return languages[code] || code;
    }

    showAlert(message, type) {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.querySelector('.main-content').insertBefore(alertDiv, document.querySelector('.main-content').firstChild);
        
        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }

    // Refresh functions
    refreshDashboard() {
        this.loadDashboard();
    }

    refreshTickets() {
        this.loadTickets();
    }

    refreshAnalytics() {
        this.loadAnalytics();
    }

    refreshFraudAlerts() {
        this.loadFraudAlerts();
    }

    refreshSystemHealth() {
        this.loadSystemHealth();
    }

    // Export functions
    exportTickets() {
        // Implementation for exporting tickets to CSV/Excel
        this.showAlert('Export functionality coming soon', 'info');
    }
}

// Initialize admin dashboard
const adminDashboard = new AdminDashboard();

// Global functions for onclick handlers
function showSection(sectionName) {
    adminDashboard.showSection(sectionName);
}

function showCreateUserModal() {
    adminDashboard.showCreateUserModal();
}

function showCreateAgentModal() {
    adminDashboard.showCreateAgentModal();
}

function showCreateArticleModal() {
    adminDashboard.showCreateArticleModal();
}

function createUser() {
    adminDashboard.createUser();
}

function createAgent() {
    adminDashboard.createAgent();
}

function createArticle() {
    adminDashboard.createArticle();
}

function refreshDashboard() {
    adminDashboard.refreshDashboard();
}

function refreshTickets() {
    adminDashboard.refreshTickets();
}

function refreshAnalytics() {
    adminDashboard.refreshAnalytics();
}

function refreshFraudAlerts() {
    adminDashboard.refreshFraudAlerts();
}

function refreshSystemHealth() {
    adminDashboard.refreshSystemHealth();
}

function exportTickets() {
    adminDashboard.exportTickets();
}
