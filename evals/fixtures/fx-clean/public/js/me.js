const token = new URLSearchParams(location.search).get('token');
const api = (path, options) => fetch(`${path}?token=${encodeURIComponent(token)}`, options);
const form = document.getElementById('update');

api('/api/me').then((r) => r.json()).then((me) => {
  document.getElementById('email').textContent = me.email;
  form.marketingConsent.checked = me.marketingConsent;
});

document.getElementById('export').href = `/api/me/export?token=${encodeURIComponent(token)}`;

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const body = { marketingConsent: form.marketingConsent.checked };
  if (form.email.value) body.email = form.email.value;
  await api('/api/me', { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  location.reload();
});

document.getElementById('delete').addEventListener('click', async () => {
  if (!confirm('Delete all your Kanto Events data?')) return;
  await api('/api/me', { method: 'DELETE' });
  location.href = '/unsubscribed.html';
});
