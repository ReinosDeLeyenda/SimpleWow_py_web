(function() {
    if (typeof SW_CFG === 'undefined') return;
    let sessionId = null, pollTimer = null;
    const views = { login: document.getElementById('sw-view-login'), chars: document.getElementById('sw-view-chars'), chat: document.getElementById('sw-view-chat') };
    function showView(name) {
        Object.keys(views).forEach(k => { if (views[k]) views[k].style.display = (k === name ? 'block' : 'none'); });
        document.getElementById('sw-disconnect-btn').style.display = (name === 'login' ? 'none' : 'inline-block');
    }
    function esc(str) { const d = document.createElement('div'); d.textContent = str || ''; return d.innerHTML; }
    async function apiCall(endpoint, method, payload) {
        const form = new URLSearchParams();
        form.append('action', 'simplewow_proxy'); form.append('nonce', SW_CFG.nonce);
        form.append('endpoint', endpoint); form.append('method', method);
        if (payload) form.append('payload', JSON.stringify(payload));
        const res = await fetch(SW_CFG.ajax_url, { method: 'POST', body: form });
        return await res.json();
    }
    async function doLogin() {
        const btn = document.getElementById('sw-btn-connect'), errEl = document.getElementById('sw-login-error');
        const user = document.getElementById('sw-user').value.trim(), password = document.getElementById('sw-pass').value;
        if (!user || !password) { errEl.textContent = 'Introduce tu usuario y contrasena.'; return; }
        errEl.textContent = ''; btn.disabled = true;
        try {
            const resp = await apiCall('/connect', 'POST', { host: SW_CFG.host, port: parseInt(SW_CFG.port, 10), user: user, password: password });
            if (!resp.success) throw new Error(resp.data);
            sessionId = resp.data.session_id; pollTimer = setInterval(pollState, 1000);
        } catch (e) { errEl.textContent = 'Error al conectar.'; btn.disabled = false; }
    }
    async function pollState() {
        if (!sessionId)`return;
        const resp = await apiCall('/state/' + sessionId, 'GET', null);
        if (!resp.success) { resetToLogin('Sesion finalizada.'); return; }
        const st = resp.data;
        if (st.logs && st.logs.length) document.getElementById('sw-logs').textContent = st.logs[st.logs.length - 1].text;
        if (st.state === 'disconnected') { resetToLogin(st.error || 'Desconectado.'); return; }
        if (st.state === 'characters') {
            showView('chars'); const cBox = document.getElementById('sw-chars-list');
            cBox.innerHTML = st.characters.map(c => `<button class="sw-btn-char" data-c="${c.index}" data-name="${esc(c.name)} (Nv. ${c.level})"><strong>${esc(c.name)}</strong><span>Nv. ${c.level} - ${esc(c.race)} ${esc(c.class)}</span></button>`).join('');
            cBox.querySelectorAll('button').forEach(b => b.onclick = () => selectChar(parseInt(b.dataset.c, 10), b.dataset.name));
        }
        if (st.state === 'in_world') {
            showView('chat'); const box = document.getElementById('sw-messages');
            box.innerHTML = (st.chat || []).map(m => `<div class="sw-msg-${esc(m.type)}"><strong>${esc(m.type)}${m.sender ? ' [' + esc(m.sender) + ']' : ''}:</strong> ${esc(m.text)}</div>`).join('');
            box.scrollTop = box.scrollHeight;
        }
    }
    async function selectChar(index, label) { document.getElementById('sw-header-title').textContent = label; await apiCall('/select/character', 'POST', { session_id: sessionId, index }); }
    async function sendMsg() {
        const inp = document.getElementById('sw-msg'), text = inp.value.trim();
        if (!text || !sessionId) return; inp.value = '';
        await apiCall('/chat/send', 'POST', { session_id: sessionId, text, type: document.getElementById('sw-channel').value, target: document.getElementById('sw-target').value });
    }
    function resetToLogin(msg) {
        clearInterval(pollTimer); sessionId = null; document.getElementById('sw-btn-connect').disabled = false;
        if (msg) document.getElementById('sw-login-error').textContent = msg; showView('login');
    }
    document.getElementById('sw-btn-connect').addEventListener('click', doLogin);
    document.getElementById('sw-btn-send').addEventListener('click', sendMsg);
    document.getElementById('sw-msg').addEventListener('keydown', e => { if (e.key === 'Enter') sendMsg(); });
    document.getElementById('sw-disconnect-btn').addEventListener('click', async () => { if (sessionId) await apiCall('/disconnect', 'POST', { session_id: sessionId }); resetToLogin(''); });
})();
