const express = require('express');
const multer = require('multer');
const bcrypt = require('bcrypt');
const mongoose = require('mongoose');
const log = require('./logger');
const { Applicant } = require('./models');
const { compareSelfieToId } = require('./faceVerify');

mongoose.connect(process.env.MONGO_URL);
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 5 * 1024 * 1024 } });
const app = express();
app.use(express.static('web'));

app.post('/api/onboarding', upload.fields([{ name: 'selfie' }, { name: 'idPhoto' }]), async (req, res) => {
  const b = req.body;
  if (b.termsAccepted !== 'true') {
    return res.status(400).json({ error: 'You must accept the terms to continue.' });
  }
  log.info({ tin: b.tinNumber, sss: b.sssNumber, philsys: b.philsysNumber }, 'onboarding started');

  const score = await compareSelfieToId(req.files.selfie[0].buffer, req.files.idPhoto[0].buffer);
  const applicant = await Applicant.create({
    firstName: b.firstName,
    lastName: b.lastName,
    birthDate: b.birthDate,
    mobileNumber: b.mobileNumber,
    email: b.email,
    passwordHash: await bcrypt.hash(b.password, 12),
    tinNumber: b.tinNumber,
    sssNumber: b.sssNumber,
    philsysNumber: b.philsysNumber,
    faceMatchScore: score,
    kycStatus: score > 0.9 ? 'verified' : 'review',
    termsAccepted: true,
  });
  log.info(`applicant ${applicant.id} kyc=${applicant.kycStatus} philsys=${b.philsysNumber}`);
  res.status(201).json({ id: applicant.id, kycStatus: applicant.kycStatus });
});

app.get('/api/me/:id', async (req, res) => {
  const a = await Applicant.findById(req.params.id).select('-passwordHash');
  res.json(a);
});

app.delete('/api/me/:id', async (req, res) => {
  await Applicant.findByIdAndDelete(req.params.id);
  res.status(204).end();
});

app.listen(process.env.PORT || 4000);
