document.addEventListener('DOMContentLoaded', function () {
    // Only run if user is logged in (check for notification container presence)
    const notifContainer = document.querySelector('.notification-container');
    if (!notifContainer) return;

    const bellIcon = document.getElementById('notification-bell');
    const badge = document.getElementById('notif-count');
    const dropdown = document.getElementById('notif-dropdown');

    // Initial fetch
    fetchNotifications();

    // Poll every 30 seconds
    setInterval(fetchNotifications, 30000);

    // Toggle dropdown
    bellIcon.addEventListener('click', function (e) {
        e.preventDefault();
        dropdown.classList.toggle('active');
        if (dropdown.classList.contains('active')) {
            markAllAsRead();
        }
    });

    // Close dropdown when clicking outside
    document.addEventListener('click', function (e) {
        if (!notifContainer.contains(e.target)) {
            dropdown.classList.remove('active');
        }
    });

    async function fetchNotifications() {
        try {
            const response = await fetch('/api/notifications/');
            const data = await response.json();

            if (data.success) {
                updateBadge(data.unread_count);
                renderNotifications(data.notifications);
            }
        } catch (error) {
            console.error('Error fetching notifications:', error);
        }
    }

    function updateBadge(count) {
        if (count > 0) {
            badge.textContent = count > 99 ? '99+' : count;
            badge.style.display = 'flex';
        } else {
            badge.style.display = 'none';
        }
    }

    function renderNotifications(notifications) {
        if (notifications.length === 0) {
            dropdown.innerHTML = '<div class="no-notifs">No new notifications</div>';
            return;
        }

        const html = notifications.map(notif => `
            <a href="${notif.link}" class="notif-item ${notif.is_read ? 'read' : 'unread'}" data-id="${notif.id}">
                <div class="notif-icon">${getIcon(notif.notification_type)}</div>
                <div class="notif-content">
                    <p>${notif.message}</p>
                    <span class="notif-time">${formatTime(notif.created_at)}</span>
                </div>
            </a>
        `).join('');

        dropdown.innerHTML = html;
    }

    function getIcon(type) {
        const icons = {
            'recipe_approved': '🎉',
            'recipe_rejected': '❌',
            'recipe_featured': '⭐',
            'comment': '💬',
            'reply': '↩️',
            'like': '❤️',
            'follow': '👤',
            'badge_earned': '🏆'
        };
        return icons[type] || 'Checking';
    }

    async function markAllAsRead() {
        // Optimistic UI update
        badge.style.display = 'none';
        document.querySelectorAll('.notif-item.unread').forEach(item => {
            item.classList.remove('unread');
            item.classList.add('read');
        });

        await fetch('/api/notifications/mark-all-read/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            }
        });
    }

    function formatTime(isoString) {
        const date = new Date(isoString);
        const now = new Date();
        const diff = Math.floor((now - date) / 1000); // seconds

        if (diff < 60) return 'Just now';
        if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
        if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
        return `${Math.floor(diff / 86400)}d ago`;
    }

    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
});
