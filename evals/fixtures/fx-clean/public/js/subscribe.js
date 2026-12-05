document.getElementById('subscribe').addEventListener('submit', async function (e) {
  e.preventDefault();
  const form = new FormData(e.target);
  await fetch('/api/subscribe', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: form.get('email'), marketingConsent: form.get('marketingConsent') === 'on' }),
  });
  e.target.replaceWith('Check your inbox to confirm.');
});
