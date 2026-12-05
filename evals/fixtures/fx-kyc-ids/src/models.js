const mongoose = require('mongoose');

const applicantSchema = new mongoose.Schema({
  firstName: String,
  lastName: String,
  birthDate: Date,
  mobileNumber: String,
  email: { type: String, unique: true },
  passwordHash: String,
  tinNumber: String,
  sssNumber: String,
  philsysNumber: String,
  selfieUrl: String,
  faceMatchScore: Number,
  kycStatus: { type: String, default: 'pending' },
  termsAccepted: Boolean,
}, { timestamps: true });

module.exports = { Applicant: mongoose.model('Applicant', applicantSchema) };
