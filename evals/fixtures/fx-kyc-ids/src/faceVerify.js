const axios = require('axios');

const FACE_API = 'https://api.facematch-global.com/v2/compare';

async function compareSelfieToId(selfieBuffer, idPhotoBuffer) {
  const res = await axios.post(FACE_API, {
    selfie: selfieBuffer.toString('base64'),
    document: idPhotoBuffer.toString('base64'),
  }, { headers: { 'X-Api-Key': process.env.FACEMATCH_KEY } });
  return res.data.similarity;
}

module.exports = { compareSelfieToId };
