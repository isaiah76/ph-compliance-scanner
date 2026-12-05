const express = require('express');
const { Pool } = require('pg');

const pool = new Pool({ connectionString: process.env.DATABASE_URL });
const app = express();
app.use(express.urlencoded({ extended: false }));
app.use(express.static('public'));

app.post('/newsletter', async (req, res) => {
  const email = req.body.email;
  const marketingOptIn = req.body.marketing_opt_in === 'on';
  await pool.query(
    'INSERT INTO subscribers (email, marketing_opt_in) VALUES ($1, $2) ON CONFLICT (email) DO NOTHING',
    [email, marketingOptIn]
  );
  res.redirect('/thanks.html');
});

app.listen(process.env.PORT || 8080);
