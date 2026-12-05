const cron = require('node-cron');
const db = require('../db');

const UNCONFIRMED_DAYS = 30;

cron.schedule('0 3 * * *', () => {
  const result = db
    .prepare(`DELETE FROM subscribers WHERE confirmed = 0 AND created_at < datetime('now', ?)`)
    .run(`-${UNCONFIRMED_DAYS} days`);
  console.log('retention: removed unconfirmed subscribers', result.changes);
});
