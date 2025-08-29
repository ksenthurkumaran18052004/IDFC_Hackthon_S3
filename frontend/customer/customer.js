// Customer Interface JavaScript
class CustomerInterface {
    constructor() {
        this.currentSection = 'welcome';
        this.customerId = null;
        this.currentConversationId = null;
        this.language = 'en';
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.checkLoginStatus();
    }

    setupEventListeners() {
        // Form submissions
        document.getElementById('loginForm')?.addEventListener('submit', (e) => {
            e.preventDefault();
            this.login();
        });

        document.getElementById('registerForm')?.addEventListener('submit', (e) => {
            e.preventDefault();
            this.register();
        });

        document.getElementById('feedbackForm')?.addEventListener('submit', (e) => {
            e.preventDefault();
            this.submitFeedback();
        });

        // Rating stars
        document.querySelectorAll('.rating-stars i').forEach(star => {
            star.addEventListener('click', (e) => {
                this.setRating(parseInt(e.target.dataset.rating));
            });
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
        
        // Find and activate the corresponding nav link
        const navLink = Array.from(document.querySelectorAll('.nav-link')).find(link => {
            return link.textContent.toLowerCase().includes(sectionName);
        });
        if (navLink) {
            navLink.classList.add('active');
        }
        
        this.currentSection = sectionName;
        
        // Load section data if logged in
        if (this.customerId) {
            switch(sectionName) {
                case 'chat':
                    this.startChat();
                    break;
                case 'tickets':
                    this.loadTickets();
                    break;
                case 'profile':
                    this.loadProfile();
                    break;
                case 'feedback':
                    this.loadFeedback();
                    break;
            }
        }
    }

    async login() {
        try {
            const form = document.getElementById('loginForm');
            const formData = new FormData(form);
            const loginData = Object.fromEntries(formData.entries());
            
            // For demo purposes, accept any customer ID and phone
            if (loginData.customer_id && loginData.phone) {
                this.customerId = loginData.customer_id;
                this.showSection('chat');
                this.showAlert('Login successful!', 'success');
            } else {
                this.showAlert('Please enter valid credentials', 'danger');
            }
        } catch (error) {
            console.error('Login error:', error);
            this.showAlert('Login failed', 'danger');
        }
    }

    async register() {
        try {
            const form = document.getElementById('registerForm');
            const formData = new FormData(form);
            const registerData = Object.fromEntries(formData.entries());
            
            // Parse account numbers
            registerData.account_numbers = registerData.account_numbers.split(',').map(acc => acc.trim());
            
            // For demo purposes, simulate successful registration
            this.customerId = registerData.customer_id;
            this.showSection('chat');
            this.showAlert('Registration successful! Welcome to GenAI Banking CX', 'success');
            
        } catch (error) {
            console.error('Registration error:', error);
            this.showAlert('Registration failed', 'danger');
        }
    }

    async startChat() {
        if (!this.customerId) {
            this.showAlert('Please login first', 'warning');
            return;
        }

        try {
            // Create new conversation
            const response = await fetch('/api/customer/chat/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    customer_id: this.customerId,
                    conversation_type: 'chat'
                })
            });

            if (response.ok) {
                const conversation = await response.json();
                this.currentConversationId = conversation.id;
                this.showAlert('Chat started successfully', 'success');
            } else {
                // For demo, create a mock conversation
                this.currentConversationId = 'demo-conv-' + Date.now();
                this.showAlert('Chat started successfully', 'success');
            }
        } catch (error) {
            console.error('Error starting chat:', error);
            // For demo, create a mock conversation
            this.currentConversationId = 'demo-conv-' + Date.now();
            this.showAlert('Chat started successfully', 'success');
        }
    }

    async sendMessage() {
        const input = document.getElementById('chatInput');
        const message = input.value.trim();
        
        if (!message) return;
        
        if (!this.currentConversationId) {
            await this.startChat();
        }
        
        // Add customer message to chat
        this.addMessageToChat(message, 'customer');
        input.value = '';
        
        // Simulate AI response
        setTimeout(() => {
            const aiResponse = this.generateAIResponse(message);
            this.addMessageToChat(aiResponse, 'ai');
        }, 1000);
    }

    generateAIResponse(message) {
        const lowerMessage = message.toLowerCase();
        
        // Simple response logic for demo
        if (lowerMessage.includes('balance') || lowerMessage.includes('account')) {
            return "Your current account balance is ₹25,000. You can check detailed statements in the mobile app or visit any branch.";
        } else if (lowerMessage.includes('transfer') || lowerMessage.includes('send money')) {
            return "To transfer money, you can use our mobile app, internet banking, or visit any branch. For immediate transfers, use UPI or IMPS.";
        } else if (lowerMessage.includes('card') || lowerMessage.includes('debit') || lowerMessage.includes('credit')) {
            return "For card-related issues, please call our 24/7 helpline at 1800-XXX-XXXX or visit any branch. You can also block your card through the mobile app.";
        } else if (lowerMessage.includes('loan') || lowerMessage.includes('borrow')) {
            return "We offer various loan products including personal loans, home loans, and business loans. Please visit any branch or call our loan department for detailed information.";
        } else if (lowerMessage.includes('investment') || lowerMessage.includes('savings')) {
            return "We offer multiple investment options including fixed deposits, mutual funds, and government schemes. Our investment advisors can help you choose the best option.";
        } else {
            return "Thank you for your message. I'm here to help with all your banking needs. Please let me know if you have any specific questions about our services.";
        }
    }

    addMessageToChat(message, sender) {
        const container = document.getElementById('chatContainer');
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;
        
        const time = new Date().toLocaleTimeString();
        messageDiv.innerHTML = `
            <div class="message-content">
                <div>${message}</div>
                <div class="message-time">${time}</div>
            </div>
        `;
        
        container.appendChild(messageDiv);
        container.scrollTop = container.scrollHeight;
    }

    sendQuickMessage(message) {
        document.getElementById('chatInput').value = message;
        this.sendMessage();
    }

    handleChatKeyPress(event) {
        if (event.key === 'Enter') {
            this.sendMessage();
        }
    }

    async loadTickets() {
        if (!this.customerId) {
            this.showAlert('Please login first', 'warning');
            return;
        }

        const container = document.getElementById('tickets-list');
        container.innerHTML = '<div class="text-center">Loading tickets...</div>';
        
        try {
            // For demo, show sample tickets
            const sampleTickets = [
                {
                    ticket_id: 'TKT-20241201-001',
                    subject: 'Account Statement Request',
                    status: 'resolved',
                    priority: 'medium',
                    created_at: '2024-12-01T10:00:00Z'
                },
                {
                    ticket_id: 'TKT-20241201-002',
                    subject: 'Debit Card Issue',
                    status: 'in_progress',
                    priority: 'high',
                    created_at: '2024-12-01T14:30:00Z'
                }
            ];
            
            this.displayTickets(sampleTickets);
            
        } catch (error) {
            console.error('Error loading tickets:', error);
            container.innerHTML = '<div class="text-center text-danger">Error loading tickets</div>';
        }
    }

    displayTickets(tickets) {
        const container = document.getElementById('tickets-list');
        
        if (tickets.length === 0) {
            container.innerHTML = '<div class="text-center text-muted">No tickets found</div>';
            return;
        }
        
        container.innerHTML = tickets.map(ticket => `
            <div class="card ticket-card mb-3">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <h6 class="mb-1">${ticket.subject}</h6>
                            <small class="text-muted">Ticket ID: ${ticket.ticket_id}</small>
                        </div>
                        <div class="text-end">
                            <span class="status-badge status-${ticket.status}">${ticket.status.replace('_', ' ')}</span>
                            <span class="priority-badge priority-${ticket.priority}">${ticket.priority}</span>
                        </div>
                    </div>
                    <div class="mt-2">
                        <small class="text-muted">Created: ${new Date(ticket.created_at).toLocaleDateString()}</small>
                    </div>
                </div>
            </div>
        `).join('');
    }

    async loadProfile() {
        if (!this.customerId) {
            this.showAlert('Please login first', 'warning');
            return;
        }

        const container = document.getElementById('profile-info');
        container.innerHTML = '<div class="text-center">Loading profile...</div>';
        
        try {
            // For demo, show sample profile
            const profile = {
                customer_id: this.customerId,
                first_name: 'John',
                last_name: 'Doe',
                email: 'john.doe@email.com',
                phone: '+91 98765 43210',
                preferred_language: 'en',
                account_numbers: ['1234567890', '0987654321']
            };
            
            container.innerHTML = `
                <div class="row">
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label fw-bold">Customer ID</label>
                            <p>${profile.customer_id}</p>
                        </div>
                        <div class="mb-3">
                            <label class="form-label fw-bold">Name</label>
                            <p>${profile.first_name} ${profile.last_name}</p>
                        </div>
                        <div class="mb-3">
                            <label class="form-label fw-bold">Email</label>
                            <p>${profile.email}</p>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="mb-3">
                            <label class="form-label fw-bold">Phone</label>
                            <p>${profile.phone}</p>
                        </div>
                        <div class="mb-3">
                            <label class="form-label fw-bold">Preferred Language</label>
                            <p>${this.getLanguageName(profile.preferred_language)}</p>
                        </div>
                        <div class="mb-3">
                            <label class="form-label fw-bold">Account Numbers</label>
                            <p>${profile.account_numbers.join(', ')}</p>
                        </div>
                    </div>
                </div>
            `;
            
        } catch (error) {
            console.error('Error loading profile:', error);
            container.innerHTML = '<div class="text-center text-danger">Error loading profile</div>';
        }
    }

    async loadFeedback() {
        if (!this.customerId) {
            this.showAlert('Please login first', 'warning');
            return;
        }

        const container = document.getElementById('recent-activity');
        container.innerHTML = '<div class="text-center">Loading feedback...</div>';
        
        try {
            // For demo, show sample feedback
            const feedback = [
                {
                    rating: 5,
                    comment: 'Excellent AI support, very helpful!',
                    category: 'AI Support',
                    created_at: '2024-12-01T16:00:00Z'
                },
                {
                    rating: 4,
                    comment: 'Good service, but could be faster',
                    category: 'Service Quality',
                    created_at: '2024-11-30T12:00:00Z'
                }
            ];
            
            container.innerHTML = feedback.map(fb => `
                <div class="mb-3 p-3 border rounded">
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <div>
                            ${'★'.repeat(fb.rating)}${'☆'.repeat(5-fb.rating)}
                        </div>
                        <small class="text-muted">${new Date(fb.created_at).toLocaleDateString()}</small>
                    </div>
                    <p class="mb-1">${fb.comment}</p>
                    <span class="badge bg-secondary">${fb.category}</span>
                </div>
            `).join('');
            
        } catch (error) {
            console.error('Error loading feedback:', error);
            container.innerHTML = '<div class="text-center text-danger">Error loading feedback</div>';
        }
    }

    setRating(rating) {
        document.getElementById('ratingInput').value = rating;
        
        // Update star display
        document.querySelectorAll('.rating-stars i').forEach((star, index) => {
            if (index < rating) {
                star.classList.add('text-warning');
            } else {
                star.classList.remove('text-warning');
            }
        });
    }

    async submitFeedback() {
        if (!this.customerId) {
            this.showAlert('Please login first', 'warning');
            return;
        }

        const form = document.getElementById('feedbackForm');
        const formData = new FormData(form);
        const feedbackData = Object.fromEntries(formData.entries());
        
        if (!feedbackData.rating) {
            this.showAlert('Please select a rating', 'warning');
            return;
        }
        
        try {
            // For demo, simulate feedback submission
            this.showAlert('Feedback submitted successfully! Thank you for your input.', 'success');
            form.reset();
            
            // Reset stars
            document.querySelectorAll('.rating-stars i').forEach(star => {
                star.classList.remove('text-warning');
            });
            
        } catch (error) {
            console.error('Error submitting feedback:', error);
            this.showAlert('Error submitting feedback', 'danger');
        }
    }

    changeLanguage(langCode) {
        this.language = langCode;
        
        // Update active language button
        document.querySelectorAll('.language-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        event.target.classList.add('active');
        
        // For demo, show language change message
        this.showAlert(`Language changed to ${this.getLanguageName(langCode)}`, 'info');
        
        // In a real implementation, you would translate the interface
        // and send language preference to the backend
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

    showCreateTicketModal() {
        if (!this.customerId) {
            this.showAlert('Please login first', 'warning');
            return;
        }
        
        const modal = new bootstrap.Modal(document.getElementById('createTicketModal'));
        modal.show();
    }

    async createTicket() {
        if (!this.customerId) {
            this.showAlert('Please login first', 'warning');
            return;
        }

        const form = document.getElementById('createTicketForm');
        const formData = new FormData(form);
        const ticketData = Object.fromEntries(formData.entries());
        
        try {
            // For demo, simulate ticket creation
            this.showAlert('Support ticket created successfully! We will get back to you soon.', 'success');
            
            // Close modal
            bootstrap.Modal.getInstance(document.getElementById('createTicketModal')).hide();
            form.reset();
            
            // Refresh tickets list
            this.loadTickets();
            
        } catch (error) {
            console.error('Error creating ticket:', error);
            this.showAlert('Error creating ticket', 'danger');
        }
    }

    checkLoginStatus() {
        // Check if user is already logged in (e.g., from localStorage)
        const savedCustomerId = localStorage.getItem('customerId');
        if (savedCustomerId) {
            this.customerId = savedCustomerId;
            this.showSection('chat');
        }
    }

    showAlert(message, type) {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(alertDiv);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    }
}

// Initialize customer interface
const customerInterface = new CustomerInterface();

// Global functions for onclick handlers
function showSection(sectionName) {
    customerInterface.showSection(sectionName);
}

function sendMessage() {
    customerInterface.sendMessage();
}

function sendQuickMessage(message) {
    customerInterface.sendQuickMessage(message);
}

function handleChatKeyPress(event) {
    customerInterface.handleChatKeyPress(event);
}

function changeLanguage(langCode) {
    customerInterface.changeLanguage(langCode);
}

function showCreateTicketModal() {
    customerInterface.showCreateTicketModal();
}

function createTicket() {
    customerInterface.createTicket();
}
