const crypto = require('crypto');
const express = require('express');
const db = require('./db');
const { sendConfirmation } = require('./mailer');
require('./jobs/retention');

const NOTICE_VERSION = '2026-11-01';
const app = express();
app.use(express.json());
app.use(express.static('public'));

const hashToken = (token) => crypto.createHash('sha256').update(String(token)).digest('hex');

function bySubscriberToken(req, res, next) {
  const sub = db.prepare('SELECT * FROM subscribers WHERE token_hash = ?').get(hashToken(req.query.token || ''));
  if (!sub) return res.status(404).json({ error: 'not found' });
  req.subscriber = sub;
  next();
}

app.post('/api/subscribe', async (req, res) => {
  const { email, marketingConsent } = req.body;
  const token = crypto.randomBytes(24).toString('hex');
  const info = db
    .prepare('INSERT INTO subscribers (email, token_hash, marketing_consent) VALUES (?, ?, ?)')
    .run(email, hashToken(token), marketingConsent === true ? 1 : 0);
  db.prepare('INSERT INTO consent_log (subscriber_id, purpose, granted, notice_version) VALUES (?, ?, ?, ?)')
    .run(info.lastInsertRowid, 'marketing', marketingConsent === true ? 1 : 0, NOTICE_VERSION);
  await sendConfirmation(email, token);
  console.log('subscriber created', info.lastInsertRowid);
  res.status(201).json({ ok: true });
});

app.get('/confirm', bySubscriberToken, (req, res) => {
  db.prepare('UPDATE subscribers SET confirmed = 1 WHERE id = ?').run(req.subscriber.id);
  res.redirect('/confirmed.html');
});

app.get('/api/me', bySubscriberToken, (req, res) => {
  const consents = db.prepare('SELECT purpose, granted, notice_version, consented_at FROM consent_log WHERE subscriber_id = ?')
    .all(req.subscriber.id);
  res.json({ email: req.subscriber.email, marketingConsent: !!req.subscriber.marketing_consent, consents });
});

app.get('/api/me/export', bySubscriberToken, (req, res) => {
  const { email, marketing_consent, confirmed, created_at } = req.subscriber;
  const consents = db.prepare('SELECT purpose, granted, notice_version, consented_at FROM consent_log WHERE subscriber_id = ?')
    .all(req.subscriber.id);
  res.attachment('kanto-my-data.json').json({ email, marketing_consent, confirmed, created_at, consents });
});

app.patch('/api/me', bySubscriberToken, (req, res) => {
  const { email, marketingConsent } = req.body;
  if (email) db.prepare('UPDATE subscribers SET email = ? WHERE id = ?').run(email, req.subscriber.id);
  if (typeof marketingConsent === 'boolean') {
    db.prepare('UPDATE subscribers SET marketing_consent = ? WHERE id = ?').run(marketingConsent ? 1 : 0, req.subscriber.id);
    db.prepare('INSERT INTO consent_log (subscriber_id, purpose, granted, notice_version) VALUES (?, ?, ?, ?)')
      .run(req.subscriber.id, 'marketing', marketingConsent ? 1 : 0, NOTICE_VERSION);
  }
  res.json({ ok: true });
});

app.get('/unsubscribe', bySubscriberToken, (req, res) => {
  db.prepare('DELETE FROM subscribers WHERE id = ?').run(req.subscriber.id);
  res.redirect('/unsubscribed.html');
});

app.delete('/api/me', bySubscriberToken, (req, res) => {
  db.prepare('DELETE FROM subscribers WHERE id = ?').run(req.subscriber.id);
  res.status(204).end();
});

app.listen(process.env.PORT || 3000);
