const API = '';

function setMsg(el, text, type) {
  if (!el) return;
  el.textContent = text;
  el.className = 'msg ' + (type || '');
}

function escapeHtml(s) {
  if (s == null) return '';
  const div = document.createElement('div');
  div.textContent = s;
  return div.innerHTML;
}

// ----- Feedback page -----
const feedbackList = document.getElementById('feedbackList');
const feedbackLoadMsg = document.getElementById('feedbackLoadMsg');
const resetAllBtn = document.getElementById('resetAllBtn');
const resetAllMsg = document.getElementById('resetAllMsg');

async function loadFeedback() {
  if (!feedbackList || !feedbackLoadMsg) return;
  try {
    const res = await fetch(API + '/feedback?limit=50');
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    feedbackLoadMsg.textContent = '';
    if (!data.length) {
      feedbackList.innerHTML = '<li>No feedback yet.</li>';
      return;
    }
    feedbackList.innerHTML = data.map((f) => `
      <li>
        <div class="meta">${f.ts || ''}</div>
        <div class="q"><strong>Q:</strong> ${escapeHtml(f.question)}</div>
        <div class="q"><strong>A:</strong> ${escapeHtml((f.answer || '').slice(0, 200))}${(f.answer || '').length > 200 ? '…' : ''}</div>
        <span class="rating">★ ${f.rating}/5</span>
        ${f.comment ? '<div class="q">' + escapeHtml(f.comment) + '</div>' : ''}
        <button type="button" class="btn-delete" data-id="${escapeHtml(f.id || '')}" title="Delete">Delete</button>
      </li>
    `).join('');
    feedbackList.querySelectorAll('.btn-delete').forEach((btn) => {
      btn.addEventListener('click', () => deleteFeedback(btn.dataset.id));
    });
  } catch (e) {
    feedbackLoadMsg.textContent = 'Error: ' + e.message;
    feedbackLoadMsg.className = 'msg error';
  }
}

async function deleteFeedback(id) {
  if (!id || !confirm('Delete this feedback?')) return;
  try {
    const res = await fetch(API + '/feedback/' + encodeURIComponent(id), { method: 'DELETE' });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || res.statusText);
    }
    loadFeedback();
  } catch (e) {
    if (feedbackLoadMsg) {
      feedbackLoadMsg.textContent = 'Error: ' + e.message;
      feedbackLoadMsg.className = 'msg error';
    }
  }
}

if (feedbackList) loadFeedback();

if (resetAllBtn && resetAllMsg) {
  resetAllBtn.addEventListener('click', async () => {
    if (!confirm('Clear ALL memory, documents and feedback? This cannot be undone.')) return;
    resetAllBtn.disabled = true;
    setMsg(resetAllMsg, 'Clearing memory…');
    try {
      const res = await fetch(API + '/admin/reset', { method: 'POST' });
      const data = await res.json();
      if (!res.ok || !data.ok) throw new Error(data.message || data.detail || res.statusText);
      setMsg(resetAllMsg, 'All memory cleared.', 'success');
      if (feedbackList) feedbackList.innerHTML = '';
      if (feedbackLoadMsg) {
        feedbackLoadMsg.textContent = 'No feedback yet.';
        feedbackLoadMsg.className = 'msg';
      }
    } catch (e) {
      setMsg(resetAllMsg, 'Error: ' + e.message, 'error');
    } finally {
      resetAllBtn.disabled = false;
    }
  });
}

// ----- Train page -----
const trainDocs = document.getElementById('trainDocs');
const trainSource = document.getElementById('trainSource');
const trainBtn = document.getElementById('trainBtn');
const trainMsg = document.getElementById('trainMsg');
const trainFiles = document.getElementById('trainFiles');
const trainUploadSource = document.getElementById('trainUploadSource');
const trainUploadBtn = document.getElementById('trainUploadBtn');
const trainUploadMsg = document.getElementById('trainUploadMsg');

if (trainUploadBtn && trainUploadMsg && trainFiles) {
  trainUploadBtn.addEventListener('click', async () => {
    const files = trainFiles.files;
    if (!files || !files.length) {
      setMsg(trainUploadMsg, 'Select at least one file.', 'error');
      return;
    }
    trainUploadBtn.disabled = true;
    setMsg(trainUploadMsg, 'Uploading and training…');
    try {
      const form = new FormData();
      for (let i = 0; i < files.length; i++) {
        form.append('files', files[i]);
      }
      const src = (trainUploadSource && trainUploadSource.value.trim()) || '';
      if (src) form.append('source', src);
      const res = await fetch(API + '/train/upload', {
        method: 'POST',
        body: form,
      });
      const data = await res.json();
      if (!res.ok) {
        const d = data.detail || res.statusText;
        throw new Error(Array.isArray(d) ? d.map(e => e.msg || '').filter(Boolean).join(', ') || res.statusText : d);
      }
      setMsg(trainUploadMsg, 'Added ' + data.added_count + ' chunk(s) from ' + files.length + ' file(s).', 'success');
      trainFiles.value = '';
    } catch (e) {
      setMsg(trainUploadMsg, 'Error: ' + e.message, 'error');
    } finally {
      trainUploadBtn.disabled = false;
    }
  });
}

if (trainBtn && trainMsg) {
  trainBtn.addEventListener('click', async () => {
    const text = (trainDocs && trainDocs.value.trim()) || '';
    if (!text) {
      setMsg(trainMsg, 'Enter some documents.', 'error');
      return;
    }
    const documents = text.split(/\n+/).map((t) => t.trim()).filter(Boolean);
    if (!documents.length) {
      setMsg(trainMsg, 'Enter at least one document.', 'error');
      return;
    }
    trainBtn.disabled = true;
    setMsg(trainMsg, 'Training…');
    try {
      const body = { documents };
      const src = (trainSource && trainSource.value.trim()) || '';
      if (src) body.metadata = { source: src };
      const res = await fetch(API + '/train', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || res.statusText);
      setMsg(trainMsg, 'Added ' + data.added_count + ' chunk(s).', 'success');
      if (trainDocs) trainDocs.value = '';
    } catch (e) {
      setMsg(trainMsg, 'Error: ' + e.message, 'error');
    } finally {
      trainBtn.disabled = false;
    }
  });
}

// Get documents (list stored docs)
const getDocumentsBtn = document.getElementById('getDocumentsBtn');
const documentsMsg = document.getElementById('documentsMsg');
const documentsList = document.getElementById('documentsList');

if (getDocumentsBtn && documentsMsg && documentsList) {
  getDocumentsBtn.addEventListener('click', async () => {
    getDocumentsBtn.disabled = true;
    setMsg(documentsMsg, 'Loading…');
    documentsList.innerHTML = '';
    try {
      const res = await fetch(API + '/train?limit=50');
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || res.statusText);
      setMsg(documentsMsg, '');
      const count = (data.count ?? 0) || (data.documents && data.documents.length) || 0;
      const docs = data.documents || [];
      if (!docs.length) {
        documentsList.innerHTML = '<p class="muted">No documents in store.</p>';
        return;
      }
      documentsList.innerHTML = '<p class="muted">' + count + ' document(s).</p><ul class="doc-items">' +
        docs.map((d) => {
          const preview = (d.content || '').slice(0, 150);
          const meta = d.metadata && typeof d.metadata === 'object' ? JSON.stringify(d.metadata) : '';
          return '<li><span class="doc-id">' + escapeHtml(d.id || '') + '</span>' +
            (meta ? ' <span class="doc-meta">' + escapeHtml(meta) + '</span>' : '') +
            '<div class="doc-preview">' + escapeHtml(preview) + (d.content && d.content.length > 150 ? '…' : '') + '</div>' +
            '<button type="button" class="btn-delete doc-delete" data-id="' + escapeHtml(d.id || '') + '" title="Delete">Delete</button></li>';
        }).join('') + '</ul>';
      documentsList.querySelectorAll('.doc-delete').forEach((btn) => {
        btn.addEventListener('click', () => deleteDocumentById(btn.dataset.id, btn));
      });
    } catch (e) {
      setMsg(documentsMsg, 'Error: ' + e.message, 'error');
    } finally {
      getDocumentsBtn.disabled = false;
    }
  });
}

async function deleteDocumentById(id, deleteBtn) {
  if (!id || !documentsList) return;
  if (!confirm('Delete this document?')) return;
  try {
    const res = await fetch(API + '/train/' + encodeURIComponent(id), { method: 'DELETE' });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || res.statusText);
    if (documentsMsg) setMsg(documentsMsg, 'Document deleted.', 'success');
    const row = deleteBtn && deleteBtn.closest ? deleteBtn.closest('li') : null;
    if (row) row.remove();
    const countEl = documentsList.querySelector('.muted');
    if (countEl && countEl.textContent.match(/^\d+/)) {
      const n = Math.max(0, parseInt(countEl.textContent, 10) - 1);
      countEl.textContent = n + ' document(s).';
      if (n === 0) documentsList.innerHTML = '<p class="muted">No documents in store.</p>';
    }
  } catch (e) {
    if (documentsMsg) setMsg(documentsMsg, 'Error: ' + e.message, 'error');
  }
}
