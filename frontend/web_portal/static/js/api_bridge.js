/**
 * Sana'a University Student Housing — Frontend ↔ Backend REST API Bridge
 * Works in 2 modes:
 * 1. Connected Backend Mode: Communicates with any REST API server via configurable API_BASE_URL.
 * 2. Standalone Static HTML Mode (file:// or Live Server without backend): Prevents blank/405 pages on POST forms
 *    and renders an interactive Arabic confirmation toast so every UI screen can be demonstrated standalone.
 */
(function () {
    'use strict';

    var STORAGE_URL_KEY = 'su_web_api_base_url';
    var STORAGE_TOKEN_KEY = 'su_web_jwt_access';

    var SanaaHousingApi = {
        getBaseUrl: function () {
            return (localStorage.getItem(STORAGE_URL_KEY) || 'http://127.0.0.1:8001/api/v1').replace(/\/+$/, '');
        },
        setBaseUrl: function (url) {
            if (url && url.trim()) {
                localStorage.setItem(STORAGE_URL_KEY, url.trim().replace(/\/+$/, ''));
            }
        },
        getToken: function () {
            return localStorage.getItem(STORAGE_TOKEN_KEY) || '';
        },
        setToken: function (token) {
            if (token) localStorage.setItem(STORAGE_TOKEN_KEY, token);
            else localStorage.removeItem(STORAGE_TOKEN_KEY);
        },
        request: async function (path, options) {
            var opts = options || {};
            var headers = Object.assign({
                'Content-Type': 'application/json; charset=utf-8',
                'Accept': 'application/json'
            }, opts.headers || {});
            var token = this.getToken();
            if (token && opts.authenticated !== false) {
                headers['Authorization'] = 'Bearer ' + token;
            }
            var resp = await fetch(this.getBaseUrl() + path, {
                method: opts.method || 'GET',
                headers: headers,
                body: opts.body ? JSON.stringify(opts.body) : undefined
            });
            var data = await resp.json();
            if (!resp.ok) {
                throw new Error(data.detail || ('خطأ في الاتصال بالخادم (' + resp.status + ')'));
            }
            return data;
        },
        pingHealth: function () {
            return this.request('/health/', { authenticated: false });
        },
        loginStudent: async function (universityId, password) {
            var data = await this.request('/auth/login/', {
                method: 'POST',
                authenticated: false,
                body: { university_id: universityId, password: password }
            });
            if (data.access) this.setToken(data.access);
            return data;
        },
        requestPasswordReset: function (universityId, phone, targetAuthority, note) {
            return this.request('/auth/forgot-password/', {
                method: 'POST',
                authenticated: false,
                body: {
                    university_id: universityId,
                    phone: phone,
                    target_authority: targetAuthority || 'ALL',
                    note: note || ''
                }
            });
        },
        changePassword: function (currentPassword, newPassword, confirmPassword) {
            return this.request('/auth/change-password/', {
                method: 'POST',
                body: {
                    current_password: currentPassword,
                    new_password: newPassword,
                    confirm_password: confirmPassword
                }
            });
        },
        getStudentDashboard: function () {
            return this.request('/student/dashboard/');
        }
    };

    window.SanaaHousingApi = SanaaHousingApi;

    function isStaticHtmlPreview() {
        return window.location.protocol === 'file:' || window.location.pathname.indexOf('/html_pages/') !== -1;
    }

    function showStandaloneToast(msg) {
        var box = document.getElementById('suStandaloneToastBox');
        if (!box) {
            box = document.createElement('div');
            box.id = 'suStandaloneToastBox';
            box.style.cssText = 'position:fixed;bottom:22px;left:22px;z-index:99999;max-width:420px;';
            document.body.appendChild(box);
        }
        var alertEl = document.createElement('div');
        alertEl.className = 'alert alert-success shadow border-success d-flex align-items-center gap-2 py-2 px-3 mb-2';
        alertEl.style.fontSize = '13px';
        alertEl.innerHTML = '<i class="bi bi-check-circle-fill text-success fs-5"></i><div>' + msg + '</div>';
        box.appendChild(alertEl);
        setTimeout(function () {
            if (alertEl.parentNode) alertEl.parentNode.removeChild(alertEl);
        }, 4200);
    }

    document.addEventListener('DOMContentLoaded', function () {
        if (!isStaticHtmlPreview()) return;

        // Add subtle top floating button to return to the Frontend Screens Hub
        var hubBtn = document.createElement('a');
        hubBtn.href = '../../فتح_الواجهات_مباشرة.html';
        hubBtn.className = 'no-print';
        hubBtn.style.cssText = 'position:fixed;bottom:16px;right:16px;z-index:99998;background:#063822;color:#fff;border:2px solid #E5A910;border-radius:50px;padding:7px 15px;font-size:12px;font-weight:700;text-decoration:none;box-shadow:0 6px 18px rgba(0,0,0,0.22);display:inline-flex;align-items:center;gap:6px;';
        hubBtn.innerHTML = '<i class="bi bi-grid-3x3-gap-fill text-warning"></i> فهرس كل الواجهات (Frontend)';
        document.body.appendChild(hubBtn);

        // Prevent file:// or Live-Server 405 errors when testing POST forms without a backend
        document.addEventListener('submit', function (ev) {
            var form = ev.target;
            if (!form || (form.method || '').toUpperCase() !== 'POST') return;
            ev.preventDefault();
            var actionInput = form.querySelector('input[name="action"]');
            var act = actionInput ? actionInput.value : '';
            if (act === 'reset_student_password' || act === 'reset_password' || act === 'approve_password_reset') {
                showStandaloneToast('وضع العرض المستقل (Frontend): تم تغيير كلمة المرور افتراضياً إلى (123456) وإرسال إشعار للطالب بنجاح ✓');
            } else if (act === 'forgot_password') {
                showStandaloneToast('وضع العرض المستقل (Frontend): تم إرسال رسالة طلب تغيير كلمة المرور إلى الجهة المختصة بنجاح ✓');
            } else if (act === 'change_password') {
                showStandaloneToast('وضع العرض المستقل (Frontend): تم تحديث كلمة المرور الشخصية بنجاح ✓');
            } else if (!act && form.querySelector('input[name="username"]')) {
                var uname = (form.querySelector('input[name="username"]').value || '').trim();
                if (uname === '202610001' || uname.indexOf('20') === 0) {
                    window.location.href = 'student_dashboard.html';
                } else if (uname === 'hospital') {
                    window.location.href = 'hospital_portal.html';
                } else if (uname === 'security') {
                    window.location.href = 'security_portal.html';
                } else {
                    window.location.href = 'dashboard.html';
                }
            } else {
                showStandaloneToast('وضع العرض المستقل (Frontend): تم تنفيذ ومعاينة الإجراء في الواجهة بنجاح ✓');
            }
        });
    });
})();
