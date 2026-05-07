// ── State ─────────────────────────────────────────────────────────────────
let chatHistory = [];
let isStreaming = false;

// ── DOM refs ──────────────────────────────────────────────────────────────
const chatForm     = document.getElementById('chat-form');
const chatInput    = document.getElementById('chat-input');
const chatMessages = document.getElementById('chat-messages');
const sendBtn      = document.getElementById('send-btn');

// ── Chat form submit ──────────────────────────────────────────────────────
chatForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const question = chatInput.value.trim();
  if (!question || isStreaming) return;

  appendMessage('user', question);
  chatHistory.push({ role: 'user', content: question });
  chatInput.value = '';
  setStreaming(true);

  const msgDiv = appendMessage('assistant', '');

  try {
    const response = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, history: chatHistory.slice(0, -1) }),
    });

    if (!response.ok) {
      msgDiv.textContent = `Erro ${response.status}: não foi possível obter resposta do agente.`;
      setStreaming(false);
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let fullResponse = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      const chunk = decoder.decode(value, { stream: true });
      fullResponse += chunk;
      msgDiv.textContent = fullResponse;
      chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    chatHistory.push({ role: 'assistant', content: fullResponse });
  } catch (err) {
    msgDiv.textContent = '⚠️ Erro de conexão: ' + err.message;
  } finally {
    setStreaming(false);
  }
});

// ── Quick prompts ─────────────────────────────────────────────────────────
document.querySelectorAll('.quick-prompt-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    if (isStreaming) return;
    chatInput.value = btn.dataset.prompt;
    chatInput.focus();
  });
});

// ── Helpers ───────────────────────────────────────────────────────────────
function appendMessage(role, content) {
  const div = document.createElement('div');
  div.className = `message ${role}`;
  div.textContent = content;
  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return div;
}

function setStreaming(state) {
  isStreaming = state;
  sendBtn.disabled = state;
  sendBtn.textContent = state ? '...' : 'Enviar';
}

// ── Camera status polling ─────────────────────────────────────────────────
async function pollCameraStatus() {
  try {
    const res = await fetch('/camera/status');
    const data = await res.json();
    const el = document.getElementById('cam-status-badge');
    if (el) {
      el.textContent = data.online ? '● Online' : '● Offline';
      el.className = 'cam-status ' + (data.online ? 'online' : 'offline');
    }
  } catch {
    // ignore
  }
}

setInterval(pollCameraStatus, 10000);
pollCameraStatus();

// ── Events auto-refresh ───────────────────────────────────────────────────
async function refreshEvents() {
  try {
    const res = await fetch('/events?limit=50');
    const events = await res.json();
    const tbody = document.getElementById('events-tbody');
    if (!tbody || !Array.isArray(events)) return;

    if (events.length === 0) {
      tbody.innerHTML = '<tr><td colspan="4" class="no-events">Nenhum evento detectado ainda.</td></tr>';
      return;
    }

    tbody.innerHTML = events.map((e) => {
      const label = e.label || '';
      const cls = `label-${label}`;
      const conf = parseFloat(e.confidence);
      const pct = Math.round(conf * 100);
      const imgCell = e.image_path
        ? `<a href="${sanitizeUrl(e.image_path)}" target="_blank"
              rel="noopener noreferrer"
              onclick="openLightbox(event, '${sanitizeUrl(e.image_path)}')"
              style="color:var(--accent);font-size:0.8rem">ver</a>`
        : '—';
      return `
        <tr>
          <td>${escapeHtml(e.event_time)}</td>
          <td><span class="label-badge ${escapeHtml(cls)} label-default">${escapeHtml(label)}</span></td>
          <td>
            <div class="conf-bar-wrap">
              <div class="conf-bar"><div class="conf-bar-fill" style="width:${pct}%"></div></div>
              <span class="conf-val">${pct}%</span>
            </div>
          </td>
          <td>${imgCell}</td>
        </tr>`;
    }).join('');
  } catch {
    // ignore
  }
}

setInterval(refreshEvents, 8000);

// ── Lightbox ──────────────────────────────────────────────────────────────
function openLightbox(e, url) {
  e.preventDefault();
  const lb = document.getElementById('lightbox');
  const img = document.getElementById('lightbox-img');
  if (lb && img) {
    img.src = sanitizeUrl(url);
    lb.classList.add('active');
  }
}

document.addEventListener('click', (e) => {
  const lb = document.getElementById('lightbox');
  if (lb && e.target === lb) lb.classList.remove('active');
});

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    const lb = document.getElementById('lightbox');
    if (lb) lb.classList.remove('active');
  }
});

// ── Security helpers ──────────────────────────────────────────────────────
function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function sanitizeUrl(url) {
  // Only allow relative paths starting with /static/
  if (typeof url === 'string' && url.startsWith('/static/')) {
    return url;
  }
  return '#';
}
