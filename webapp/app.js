/**
 * Crystal Lashes - Admin Panel
 * Минималистичное веб-приложение для управления записями
 */

// ===== Configuration =====
const CONFIG = {
    workingHours: { start: 10, end: 20 },
    slotDuration: 60,
    services: {
        'Классическое наращивание': { price: 1500, duration: '2 часа', description: 'Натуральный объём, идеально для первого раза', emoji: '✨' },
        '2D объём (двойной)': { price: 2000, duration: '2.5 часа', description: 'Насыщенный взгляд, эффект подводки', emoji: '💫' },
        '3D объём (тройной)': { price: 2500, duration: '3 часа', description: 'Максимальный объём, выразительный взгляд', emoji: '🔥' },
        'Снятие ресниц': { price: 300, duration: '30 минут', description: 'Безопасное снятие с сохранением своих ресниц', emoji: '🧼' },
        'Коррекция': { price: 1200, duration: '1.5 часа', description: 'Обновление наращенных ресниц', emoji: '✏️' },
        'Ламинирование ресниц': { price: 1800, duration: '1.5 часа', description: 'Подкручивание и укрепление своих ресниц', emoji: '🌟' }
    }
};

// ===== State =====
const state = {
    currentView: 'dashboard',
    workingDays: [],
    appointments: [],
    slots: [],
    selectedDate: null,
    selectedSlots: new Set()
};

// ===== DOM Elements =====
const elements = {
    views: document.querySelectorAll('.view'),
    navItems: document.querySelectorAll('.nav-item'),
    totalDays: document.getElementById('totalDays'),
    totalAppointments: document.getElementById('totalAppointments'),
    availableSlots: document.getElementById('availableSlots'),
    estimatedRevenue: document.getElementById('estimatedRevenue'),
    recentAppointments: document.getElementById('recentAppointments'),
    availableSlotsList: document.getElementById('availableSlotsList'),
    calendarGrid: document.getElementById('calendarGrid'),
    appointmentsTable: document.getElementById('appointmentsTable'),
    servicesGrid: document.getElementById('servicesGrid'),
    addDayModal: document.getElementById('addDayModal'),
    dayDetailsModal: document.getElementById('dayDetailsModal'),
    slotsSelector: document.getElementById('slotsSelector'),
    toastContainer: document.getElementById('toastContainer')
};

// ===== Initialization =====
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initModals();
    initActions();
    loadInitialData();
    renderServices();
});

// ===== Navigation =====
function initNavigation() {
    elements.navItems.forEach(item => {
        item.addEventListener('click', () => {
            const view = item.dataset.view;
            switchView(view);
        });
    });

    document.querySelectorAll('.btn-text[data-view]').forEach(btn => {
        btn.addEventListener('click', () => {
            switchView(btn.dataset.view);
        });
    });
}

function switchView(viewName) {
    state.currentView = viewName;

    elements.views.forEach(v => v.classList.remove('active'));
    document.getElementById(`${viewName}View`).classList.add('active');

    elements.navItems.forEach(item => {
        item.classList.toggle('active', item.dataset.view === viewName);
    });

    if (viewName === 'calendar') {
        renderCalendar();
    } else if (viewName === 'appointments') {
        renderAppointments();
    } else if (viewName === 'dashboard') {
        updateDashboard();
    }
}

const API_BASE = ''; // Пустой - запросы к тому же хосту

// ===== Data Loading =====
async function loadInitialData() {
    await Promise.all([
        loadStats(),
        loadAppointments(),
        loadWorkingDays()
    ]);
    updateDashboard();
}

async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/api/stats`);
        if (response.ok) {
            const stats = await response.json();
            state.stats = stats;
        }
    } catch (e) {
        console.log('API недоступен, используем localStorage');
        loadFromLocalStorage();
    }
}

async function loadAppointments() {
    try {
        const response = await fetch(`${API_BASE}/api/appointments`);
        if (response.ok) {
            state.appointments = await response.json();
        }
    } catch (e) {
        // fallback
    }
}

async function loadWorkingDays() {
    try {
        const response = await fetch(`${API_BASE}/api/working-days`);
        if (response.ok) {
            const days = await response.json();
            state.workingDays = days.map(d => ({
                ...d,
                slots: [] // слоты загружаются отдельно при необходимости
            }));
        }
    } catch (e) {
        // fallback
    }
}

function loadFromLocalStorage() {
    const storedDays = localStorage.getItem('workingDays');
    const storedAppointments = localStorage.getItem('appointments');

    if (storedDays) {
        state.workingDays = JSON.parse(storedDays);
    }
    if (storedAppointments) {
        state.appointments = JSON.parse(storedAppointments);
    }
}

function saveData() {
    localStorage.setItem('workingDays', JSON.stringify(state.workingDays));
    localStorage.setItem('appointments', JSON.stringify(state.appointments));
}

function generateSampleData() {
    const today = new Date();
    for (let i = 0; i < 14; i++) {
        const date = new Date(today);
        date.setDate(today.getDate() + i);
        if (date.getDay() !== 0) {
            const dateStr = date.toISOString().split('T')[0];
            addWorkingDay(dateStr, false);
        }
    }
    saveData();
}

// ===== Dashboard =====
async function updateDashboard() {
    // Загружаем актуальные данные
    await loadStats();
    await loadAppointments();
    await loadWorkingDays();

    // Используем данные из stats API если есть
    const stats = state.stats || {};
    const totalDays = stats.totalDays || state.workingDays.length;
    const totalAppointments = stats.totalAppointments || state.appointments.length;
    const availableSlots = stats.availableSlots || calculateAvailableSlots();
    const estimatedRevenue = stats.estimatedRevenue || (state.appointments.length * 2000);

    animateNumber(elements.totalDays, totalDays);
    animateNumber(elements.totalAppointments, totalAppointments);
    animateNumber(elements.availableSlots, availableSlots);
    elements.estimatedRevenue.textContent = `₽${estimatedRevenue.toLocaleString()}`;

    renderRecentAppointments();
    renderAvailableSlotsList();
}

function calculateAvailableSlots() {
    return state.workingDays.reduce((sum, d) => sum + (d.free_slots || 0), 0);
}

function animateNumber(element, target) {
    const current = parseInt(element.textContent) || 0;
    if (current === target) return;

    const duration = 500;
    const start = performance.now();

    function update(now) {
        const elapsed = now - start;
        const progress = Math.min(elapsed / duration, 1);
        const value = Math.floor(current + (target - current) * progress);
        element.textContent = value;

        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }

    requestAnimationFrame(update);
}

function renderRecentAppointments() {
    const sorted = [...state.appointments]
        .sort((a, b) => new Date(a.date + ' ' + a.time) - new Date(b.date + ' ' + b.time))
        .slice(0, 5);

    if (sorted.length === 0) {
        elements.recentAppointments.innerHTML = '<div class="empty-state">Нет записей</div>';
        return;
    }

    elements.recentAppointments.innerHTML = sorted.map(a => `
        <div class="appointment-item">
            <div class="appointment-time">${a.time || '00:00'}</div>
            <div class="appointment-info">
                <div class="appointment-name">${a.client_name || a.clientName || 'Неизвестно'}</div>
                <div class="appointment-phone">${a.client_phone || a.clientPhone || '-'}</div>
            </div>
            <div class="appointment-status status-confirmed">Подтверждено</div>
        </div>
    `).join('');
}

function renderAvailableSlotsList() {
    const daysWithSlots = state.workingDays
        .filter(d => (d.free_slots || d.free_slots === 0) && d.free_slots > 0)
        .slice(0, 5);

    if (daysWithSlots.length === 0) {
        elements.availableSlotsList.innerHTML = '<div class="empty-state">Нет свободных слотов</div>';
        return;
    }

    elements.availableSlotsList.innerHTML = daysWithSlots.map(d => {
        const freeSlots = d.free_slots || 0;
        const dateObj = new Date(d.date);
        const dateStr = dateObj.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' });

        return `
            <div class="slot-item" onclick="openDayDetails('${d.date}')">
                <div class="slot-time">${dateStr}</div>
                <div class="slot-info">
                    <div class="slot-date">${getDayName(dateObj.getDay())}</div>
                    <div class="slots-count">${freeSlots} свободных слотов</div>
                </div>
            </div>
        `;
    }).join('');
}

// ===== Calendar =====
function renderCalendar() {
    const today = new Date();
    const year = today.getFullYear();
    const month = today.getMonth();

    const firstDay = new Date(year, month, 1);
    const lastDay = new Date(year, month + 1, 0);
    const daysInMonth = lastDay.getDate();
    const startDayOfWeek = firstDay.getDay() || 7;

    let html = '';

    const weekDays = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
    weekDays.forEach(day => {
        html += `<div style="text-align: center; font-size: 12px; color: var(--color-text-muted); font-weight: 500; padding: 10px;">${day}</div>`;
    });

    for (let i = 1; i < startDayOfWeek; i++) {
        html += '<div></div>';
    }

    for (let day = 1; day <= daysInMonth; day++) {
        const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
        const workingDay = state.workingDays.find(d => d.date === dateStr);
        const isToday = today.getDate() === day && today.getMonth() === month;
        const isPast = new Date(dateStr) < new Date(today.toDateString());

        const freeSlots = workingDay ? (workingDay.free_slots || 0) : 0;
        const totalSlots = workingDay ? (workingDay.total_slots || 0) : 0;

        html += `
            <div class="calendar-day ${workingDay ? 'active' : ''} ${isPast ? 'disabled' : ''}"
                 onclick="${isPast ? '' : `openDayDetails('${dateStr}')`}">
                <div class="day-number" style="${isToday ? 'color: var(--color-primary); font-weight: 700;' : ''}">${day}</div>
                ${workingDay ? `<div class="day-slots-indicator">${freeSlots}/${totalSlots}</div>` : ''}
            </div>
        `;
    }

    elements.calendarGrid.innerHTML = html;
}

// ===== Appointments =====
function renderAppointments() {
    const filter = document.getElementById('appointmentFilter')?.value || 'all';
    const today = new Date().toISOString().split('T')[0];

    let filtered = state.appointments;
    if (filter === 'future') {
        filtered = state.appointments.filter(a => a.date >= today);
    } else if (filter === 'today') {
        filtered = state.appointments.filter(a => a.date === today);
    }

    const sorted = filtered.sort((a, b) => new Date(a.date + ' ' + a.time) - new Date(b.date + ' ' + b.time));

    if (sorted.length === 0) {
        elements.appointmentsTable.querySelector('tbody').innerHTML = `
            <tr><td colspan="5" class="empty-cell">Нет записей</td></tr>
        `;
        return;
    }

    elements.appointmentsTable.querySelector('tbody').innerHTML = sorted.map(a => `
        <tr>
            <td>${formatDate(a.date)}</td>
            <td>${a.time || '00:00'}</td>
            <td>${a.client_name || a.clientName || 'Неизвестно'}</td>
            <td>${a.client_phone || a.clientPhone || '-'}</td>
            <td>
                <button class="btn-text" onclick="cancelAppointment(${a.id})">Отменить</button>
            </td>
        </tr>
    `).join('');
}

// ===== Services =====
function renderServices() {
    elements.servicesGrid.innerHTML = Object.entries(CONFIG.services).map(([name, data]) => `
        <div class="service-card">
            <div class="service-emoji">${data.emoji}</div>
            <div class="service-name">${name}</div>
            <div class="service-description">${data.description}</div>
            <div class="service-meta">
                <div class="service-price">₽${data.price.toLocaleString()}</div>
                <div class="service-duration">⏱ ${data.duration}</div>
            </div>
        </div>
    `).join('');
}

// ===== Modals =====
function initModals() {
    document.querySelectorAll('.modal-close, .modal-cancel').forEach(btn => {
        btn.addEventListener('click', closeAllModals);
    });

    document.querySelectorAll('.modal-overlay').forEach(overlay => {
        overlay.addEventListener('click', closeAllModals);
    });

    document.getElementById('addDayBtn')?.addEventListener('click', openAddDayModal);
    document.getElementById('saveDayBtn')?.addEventListener('click', saveWorkingDay);
    document.getElementById('closeDayBtn')?.addEventListener('click', closeWorkingDay);

    generateTimeSlotsSelector();

    document.getElementById('filterDate')?.addEventListener('change', (e) => {
        if (e.target.value) {
            openDayDetails(e.target.value);
        }
    });

    document.getElementById('showAllDays')?.addEventListener('click', () => {
        document.getElementById('filterDate').value = '';
        renderCalendar();
    });

    document.getElementById('appointmentFilter')?.addEventListener('change', renderAppointments);
}

function openAddDayModal() {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    document.getElementById('newDayDate').value = tomorrow.toISOString().split('T')[0];
    elements.addDayModal.classList.add('active');
}

function generateTimeSlotsSelector() {
    const slots = [];
    for (let hour = CONFIG.workingHours.start; hour < CONFIG.workingHours.end; hour++) {
        slots.push(`${String(hour).padStart(2, '0')}:00`);
    }

    elements.slotsSelector.innerHTML = slots.map(time => `
        <div class="slot-checkbox">
            <input type="checkbox" id="slot-${time}" value="${time}" checked>
            <label for="slot-${time}">${time}</label>
        </div>
    `).join('');
}

async function saveWorkingDay() {
    const date = document.getElementById('newDayDate').value;
    if (!date) {
        showToast('Выберите дату', 'error');
        return;
    }

    const selectedSlots = Array.from(elements.slotsSelector.querySelectorAll('input:checked')).map(cb => cb.value);

    if (selectedSlots.length === 0) {
        showToast('Выберите хотя бы один слот', 'error');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/working-days`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ date, timeSlots: selectedSlots })
        });

        if (response.ok) {
            await loadWorkingDays();
            closeAllModals();
            showToast('Рабочий день добавлен');
            await updateDashboard();
            if (state.currentView === 'calendar') renderCalendar();
        } else {
            const data = await response.json();
            showToast(data.error || 'Ошибка добавления', 'error');
        }
    } catch (e) {
        // Fallback - добавляем локально
        addWorkingDay(date, true, selectedSlots);
        saveData();
        closeAllModals();
        showToast('Рабочий день добавлен (локально)');
        updateDashboard();
        if (state.currentView === 'calendar') renderCalendar();
    }
}

function addWorkingDay(date, isNew = true, timeSlots = null) {
    const existing = state.workingDays.find(d => d.date === date);
    if (existing) {
        if (isNew) showToast('Этот день уже существует', 'warning');
        return existing;
    }

    const slots = (timeSlots || generateTimeSlots()).map(time => ({
        id: Date.now() + Math.random(),
        time,
        booked: false
    }));

    const day = {
        id: Date.now(),
        date,
        slots,
        isActive: true
    };

    state.workingDays.push(day);
    state.workingDays.sort((a, b) => new Date(a.date) - new Date(b.date));

    return day;
}

function generateTimeSlots() {
    const slots = [];
    for (let hour = CONFIG.workingHours.start; hour < CONFIG.workingHours.end; hour++) {
        slots.push(`${String(hour).padStart(2, '0')}:00`);
    }
    return slots;
}

async function openDayDetails(dateStr) {
    state.selectedDate = dateStr;
    const day = state.workingDays.find(d => d.date === dateStr);

    document.getElementById('dayDetailsTitle').textContent = formatDate(dateStr);

    const daySlots = document.getElementById('daySlots');
    if (!day) {
        daySlots.innerHTML = `
            <div class="empty-state">
                <p>Рабочий день не добавлен</p>
                <button class="btn btn-primary" style="margin-top: 16px;" onclick="closeDayDetailsAndAdd('${dateStr}')">
                    Добавить этот день
                </button>
            </div>
        `;
    } else {
        // Загружаем слоты с API
        try {
            const response = await fetch(`${API_BASE}/api/slots?date=${dateStr}`);
            const slots = await response.json();

            daySlots.innerHTML = slots.map(slot => {
                return `
                    <div class="day-slot-item">
                        <div class="day-slot-time">${slot.time}</div>
                        <div class="day-slot-status ${slot.is_booked ? 'booked' : 'free'}">
                            ${slot.is_booked ? `Занято: ${slot.client_name || 'Неизвестно'}` : 'Свободно'}
                        </div>
                        ${slot.is_booked ? `<button class="btn-text" onclick="cancelBySlot('${dateStr}', '${slot.time}', ${slot.id})">Отменить</button>` : ''}
                    </div>
                `;
            }).join('');
        } catch (e) {
            daySlots.innerHTML = '<div class="empty-state">Ошибка загрузки слотов</div>';
        }
    }

    elements.dayDetailsModal.classList.add('active');
}

function closeDayDetailsAndAdd(date) {
    closeAllModals();
    document.getElementById('newDayDate').value = date;
    elements.addDayModal.classList.add('active');
}

async function closeWorkingDay() {
    if (!state.selectedDate) return;

    try {
        const response = await fetch(`${API_BASE}/api/working-days/${state.selectedDate}`, {
            method: 'DELETE'
        });

        if (response.ok) {
            await loadWorkingDays();
            closeAllModals();
            showToast('Рабочий день удален');
            await updateDashboard();
            if (state.currentView === 'calendar') renderCalendar();
        } else {
            const data = await response.json();
            showToast(data.error || 'Ошибка удаления', 'error');
        }
    } catch (e) {
        // Fallback - удаляем локально
        const dayIndex = state.workingDays.findIndex(d => d.date === state.selectedDate);
        if (dayIndex > -1) {
            state.workingDays.splice(dayIndex, 1);
            saveData();
            closeAllModals();
            showToast('Рабочий день удален (локально)');
            updateDashboard();
            if (state.currentView === 'calendar') renderCalendar();
        }
    }
}

function closeAllModals() {
    document.querySelectorAll('.modal').forEach(m => m.classList.remove('active'));
}

// ===== Actions =====
function initActions() {
    document.getElementById('refreshBtn')?.addEventListener('click', async () => {
        await updateDashboard();
        showToast('Данные обновлены');
    });
}

async function cancelAppointment(id) {
    try {
        const response = await fetch(`${API_BASE}/api/appointments/${id}`, {
            method: 'DELETE'
        });

        if (response.ok) {
            await loadAppointments();
            renderAppointments();
            await updateDashboard();
            showToast('Запись отменена');
        } else {
            throw new Error('Failed to cancel');
        }
    } catch (e) {
        // Fallback - отменяем локально
        const index = state.appointments.findIndex(a => a.id === id);
        if (index > -1) {
            state.appointments.splice(index, 1);
            saveData();
            renderAppointments();
            updateDashboard();
            showToast('Запись отменена (локально)');
        }
    }
}

async function cancelBySlot(date, time, slotId) {
    // Находим запись по слоту
    const appointment = state.appointments.find(a => a.slot_id === slotId || (a.date === date && a.time === time));
    if (appointment) {
        await cancelAppointment(appointment.id);
        await openDayDetails(date);
    }
}

// ===== Utility Functions =====
function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span>${type === 'success' ? '✓' : type === 'error' ? '✕' : '⚠'}</span>
        <span>${message}</span>
    `;
    elements.toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(20px)';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('ru-RU', {
        day: 'numeric',
        month: 'long',
        weekday: 'short'
    });
}

function getDayName(dayIndex) {
    const days = ['Воскресенье', 'Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота'];
    return days[dayIndex];
}

// ===== Export for debugging =====
window.state = state;
window.addTestAppointment = function() {
    const days = state.workingDays.filter(d => d.slots.some(s => !s.booked));
    if (days.length === 0) {
        showToast('Нет свободных слотов', 'error');
        return;
    }

    const day = days[0];
    const slot = day.slots.find(s => !s.booked);

    const appointment = {
        id: Date.now(),
        userId: Math.floor(Math.random() * 1000000),
        slotId: slot.id,
        clientName: 'Тест Клиент',
        clientPhone: '+7 (999) 123-45-67',
        date: day.date,
        time: slot.time,
        price: 2000
    };

    slot.booked = true;
    state.appointments.push(appointment);
    saveData();
    updateDashboard();
    showToast('Тестовая запись добавлена');
};
