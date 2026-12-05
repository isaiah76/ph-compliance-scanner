const Database = require('better-sqlite3');
const fs = require('fs');
const path = require('path');

const db = new Database(process.env.DB_PATH || 'app.db');
db.exec(fs.readFileSync(path.join(__dirname, 'schema.sql'), 'utf8'));

function createUser({ fullName, email, mobileNumber, passwordHash }) {
  const info = db
    .prepare('INSERT INTO users (full_name, email, mobile_number, password_hash) VALUES (?, ?, ?, ?)')
    .run(fullName, email, mobileNumber, passwordHash);
  return { id: info.lastInsertRowid };
}

function findUserByEmail(email) {
  return db.prepare('SELECT * FROM users WHERE email = ?').get(email);
}

module.exports = { createUser, findUserByEmail };
