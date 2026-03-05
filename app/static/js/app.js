const API = '';

const chatMessages = document.getElementById('chatMessages');
const chatWelcome = document.getElementById('chatWelcome');
const chatInput = document.getElementById('chatInput');
const sendBtn = document.getElementById('sendBtn');
const rateModal = document.getElementById('rateModal');
const closeRateModal = document.getElementById('closeRateModal');
const ratingStars = document.getElementById('ratingStars');
const feedbackComment = document.getElementById('feedbackComment');
const submitFeedback = document.getElementById('submitFeedback');
const feedbackMsg = document.getElementById('feedbackMsg');
const sessionList = document.getElementById('sessionList');
const newChatBtn = document.getElementById('newChatBtn');

let lastQuestion = '';
let lastAnswer = '';
let selectedRating = 0;
const feedbackPairs = [];
let sessionId = 'web-' + Math.random().toString(36).slice(2, 10);
const userId = 'guest';

function escapeHtml(s) {
  if (s == null) return '';
  const div = document.createElement('div');
  div.textContent = s;
  return div.innerHTML;
}

function scrollToBottom() {
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function loadSessions() {
  if (!sessionList) return;
  try {
    const res = await fetch(API + '/users/' + encodeURIComponent(userId) + '/sessions');
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
  const sessions = data.sessions || [];
  if (!sessions.length) {
    sessionList.innerHTML = '<li><button type="button" class="session-main-btn" disabled>No old chats</button></li>';
    return;
  }
  sessionList.innerHTML = sessions.map((s) => {
    const sid = s.session_id;
    const preview = (s.last_message || '').split('\n')[0];
    const shortId = sid.length > 12 ? sid.slice(0, 12) + '…' : sid;
    return '<li>' +
      '<button type="button" class="session-main-btn" data-session="' + escapeHtml(sid) + '">' +
      '<span class="session-id">' + escapeHtml(shortId) + '</span>' +
      '</button>' +
      '<button type="button" class="session-delete-btn" data-session="' + escapeHtml(sid) + '" title="Delete chat">×</button>' +
      '</li>';
  }).join('');
  sessionList.querySelectorAll('.session-main-btn[data-session]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const sid = btn.dataset.session;
      if (!sid) return;
      document.querySelectorAll('.session-main-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      switchSession(sid);
    });
  });
  sessionList.querySelectorAll('.session-delete-btn[data-session]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const sid = btn.dataset.session;
      if (!sid) return;
      const li = btn.closest('li');
      deleteSession(sid, li);
    });
  });
  } catch {
    // ignore sidebar errors
  }
}

async function switchSession(newSessionId) {
  sessionId = newSessionId;
  try {
    const res = await fetch(API + '/users/' + encodeURIComponent(userId) + '/conversations?session_id=' + encodeURIComponent(sessionId) + '&last_n=50');
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    if (chatMessages) {
      chatMessages.innerHTML = '';
    }
    if (chatWelcome) chatWelcome.style.display = 'none';
    const turns = data.turns || [];
    turns.forEach((t) => {
      const role = t.role === 'assistant' ? 'assistant' : 'user';
      addMessage(role, t.content || '');
    });
  } catch {
    // ignore errors for now
  }
}

function createSessionListItem(id, title) {
  if (!sessionList) return;
  const li = document.createElement('li');
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'session-main-btn';
  btn.dataset.session = id;
  const previewSpan = document.createElement('span');
  previewSpan.className = 'session-preview';
  previewSpan.textContent = title;
  const idSpan = document.createElement('span');
  idSpan.className = 'session-id';
  const shortId = id.length > 12 ? id.slice(0, 12) + '…' : id;
  idSpan.textContent = shortId;
  btn.appendChild(previewSpan);
  btn.appendChild(idSpan);
  btn.addEventListener('click', () => {
    document.querySelectorAll('.session-main-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    switchSession(id);
  });
  const del = document.createElement('button');
  del.type = 'button';
  del.className = 'session-delete-btn';
  del.dataset.session = id;
  del.title = 'Delete chat';
  del.textContent = '×';
  del.addEventListener('click', () => {
    deleteSession(id, li);
  });
  li.appendChild(btn);
  li.appendChild(del);
  sessionList.insertBefore(li, sessionList.firstChild);
}

function addMessage(role, text, options = {}) {
  if (chatWelcome) chatWelcome.style.display = 'none';
  const div = document.createElement('div');
  div.className = 'chat-msg ' + role;
  const wrap = document.createElement('div');
  wrap.className = 'chat-msg-inner-wrap';
  const avatar = document.createElement('div');
  avatar.className = 'chat-msg-avatar';
  avatar.textContent = role === 'user' ? 'You' : 'AISHAI';
  const content = document.createElement('div');
  content.className = 'chat-msg-content';
  const inner = document.createElement('div');
  inner.className = 'chat-msg-inner';
  inner.textContent = text;
  content.appendChild(inner);
  if (role === 'assistant' && options.question != null && options.answer != null) {
    feedbackPairs.push({ question: options.question, answer: options.answer });
    const idx = feedbackPairs.length - 1;
    const actions = document.createElement('div');
    actions.className = 'chat-msg-actions';
    const rateBtn = document.createElement('button');
    rateBtn.type = 'button';
    rateBtn.className = 'chat-msg-rate';
    rateBtn.textContent = 'Rate this answer';
    rateBtn.dataset.feedbackIndex = idx;
    rateBtn.addEventListener('click', () => {
      lastQuestion = feedbackPairs[idx].question;
      lastAnswer = feedbackPairs[idx].answer;
      selectedRating = 0;
      if (ratingStars) ratingStars.querySelectorAll('button').forEach(b => b.classList.remove('active'));
      if (feedbackComment) feedbackComment.value = '';
      setMsg(feedbackMsg, '');
      openModal();
    });
    actions.appendChild(rateBtn);
    content.appendChild(actions);
  }
  wrap.appendChild(avatar);
  wrap.appendChild(content);
  div.appendChild(wrap);
  chatMessages.appendChild(div);
  scrollToBottom();
  return div;
}

function setMsg(el, text, type) {
  el.textContent = text;
  el.className = 'msg ' + (type || '');
}

async function send() {
  const q = chatInput.value.trim();
  if (!q) return;
  chatInput.value = '';
  chatInput.style.height = 'auto';

  addMessage('user', q);
  const placeholder = document.createElement('div');
  placeholder.className = 'chat-msg assistant chat-loading';
  placeholder.innerHTML = '<div class="chat-msg-inner-wrap"><div class="chat-msg-avatar">AISHAI</div><div class="chat-msg-content"><div class="chat-msg-inner">…</div></div></div>';
  chatMessages.appendChild(placeholder);
  scrollToBottom();

  sendBtn.disabled = true;

  try {
    const res = await fetch(API + '/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question: q,
        user_id: userId,
        session_id: sessionId,
      }),
    });
    const data = await res.json();
    placeholder.remove();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    addMessage('assistant', data.answer, { question: q, answer: data.answer });
  } catch (e) {
    placeholder.remove();
    addMessage('assistant', 'Error: ' + e.message);
  } finally {
    sendBtn.disabled = false;
    scrollToBottom();
  }
}

function openModal() {
  if (rateModal) {
    rateModal.classList.add('modal-open');
    rateModal.setAttribute('aria-hidden', 'false');
  }
}

function closeModal() {
  if (rateModal) {
    rateModal.classList.remove('modal-open');
    rateModal.setAttribute('aria-hidden', 'true');
  }
}

if (ratingStars) {
  ratingStars.querySelectorAll('button').forEach(btn => {
    btn.addEventListener('click', () => {
      selectedRating = parseInt(btn.dataset.r, 10);
      ratingStars.querySelectorAll('button').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    });
  });
}

if (closeRateModal) closeRateModal.addEventListener('click', closeModal);
if (rateModal) {
  rateModal.addEventListener('click', (e) => { if (e.target === rateModal) closeModal(); });
}

async function submitFeedbackClick() {
  if (!lastQuestion || !lastAnswer) {
    setMsg(feedbackMsg, 'Send a message first.', 'error');
    return;
  }
  if (selectedRating < 1 || selectedRating > 5) {
    setMsg(feedbackMsg, 'Select rating 1–5.', 'error');
    return;
  }
  setMsg(feedbackMsg, '');
  try {
    const res = await fetch(API + '/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question: lastQuestion,
        answer: lastAnswer,
        rating: selectedRating,
        comment: feedbackComment ? feedbackComment.value.trim() || null : null,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    setMsg(feedbackMsg, 'Thanks!', 'success');
    setTimeout(closeModal, 800);
  } catch (e) {
    setMsg(feedbackMsg, 'Error: ' + e.message, 'error');
  }
}

sendBtn.addEventListener('click', send);
submitFeedback.addEventListener('click', submitFeedbackClick);

chatInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    send();
  }
});

chatInput.addEventListener('input', () => {
  chatInput.style.height = 'auto';
  chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + 'px';
});

// Load existing sessions for sidebar
loadSessions();

if (newChatBtn) {
  newChatBtn.addEventListener('click', () => {
    sessionId = 'web-' + Math.random().toString(36).slice(2, 10);
    // Clear current messages
    if (chatMessages) {
      chatMessages.innerHTML = '';
    }
    if (chatWelcome) {
      chatWelcome.style.display = 'flex';
    }
    // Update sidebar selection
    if (sessionList) {
      sessionList.querySelectorAll('.session-main-btn').forEach((b) => b.classList.remove('active'));
      createSessionListItem(sessionId, name);
      const firstBtn = sessionList.querySelector('.session-main-btn[data-session]');
      if (firstBtn) firstBtn.classList.add('active');
    }
  });
}

async function deleteSession(id, li) {
  if (!id) return;
  if (!window.confirm('Delete this chat?')) return;
  try {
    const res = await fetch(API + '/users/' + encodeURIComponent(userId) + '/sessions/' + encodeURIComponent(id), {
      method: 'DELETE',
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.ok === false) throw new Error(data.detail || data.message || res.statusText);
    if (li && li.parentNode) {
      li.parentNode.removeChild(li);
    }
    if (id === sessionId) {
      sessionId = 'web-' + Math.random().toString(36).slice(2, 10);
      if (chatMessages) chatMessages.innerHTML = '';
      if (chatWelcome) chatWelcome.style.display = 'flex';
    }
  } catch (e) {
    window.alert('Failed to delete chat: ' + e.message);
  }
}
