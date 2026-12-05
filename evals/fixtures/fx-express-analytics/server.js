const express = require('express');
const bcrypt = require('bcryptjs');
const Mixpanel = require('mixpanel');
const db = require('./db');

const app = express();
const mixpanel = Mixpanel.init(process.env.MIXPANEL_TOKEN);

app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use(express.static('public'));

app.post('/api/signup', async (req, res) => {
  const { fullName, email, mobileNumber, password } = req.body;
  if (!email || !password) {
    return res.status(400).json({ error: 'email and password are required' });
  }
  const passwordHash = await bcrypt.hash(password, 12);
  const user = db.createUser({ fullName, email, mobileNumber, passwordHash });

  console.log('New signup', email, mobileNumber);

  mixpanel.people.set(user.id, { $name: fullName, $email: email, $phone: mobileNumber });
  mixpanel.track('Signed Up', { distinct_id: user.id });

  res.status(201).json({ id: user.id });
});

app.post('/api/login', async (req, res) => {
  const user = db.findUserByEmail(req.body.email);
  if (!user || !(await bcrypt.compare(req.body.password, user.password_hash))) {
    return res.status(401).json({ error: 'invalid credentials' });
  }
  res.json({ id: user.id, fullName: user.full_name });
});

app.listen(process.env.PORT || 3000);
