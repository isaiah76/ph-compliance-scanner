const nodemailer = require('nodemailer');

const transport = nodemailer.createTransport({
  host: process.env.SMTP_HOST,
  port: 465,
  secure: true,
  auth: { user: process.env.SMTP_USER, pass: process.env.SMTP_PASS },
});

function sendConfirmation(email, token) {
  const link = `https://kanto.example.ph/confirm?token=${token}`;
  return transport.sendMail({
    from: 'Kanto Events <hello@kanto.example.ph>',
    to: email,
    subject: 'Confirm your Kanto Events reminders',
    text: `Confirm your subscription: ${link}\n\n`
      + `Manage your data, partner emails or delete your data: https://kanto.example.ph/me.html?token=${token}\n`
      + `Unsubscribe: https://kanto.example.ph/unsubscribe?token=${token}`,
  });
}

module.exports = { sendConfirmation };
