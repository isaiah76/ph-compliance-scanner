import posthog from 'posthog-js';

posthog.init(window.POSTHOG_KEY, {
  api_host: 'https://eu.i.posthog.com',
  persistence: 'localStorage',
  ip: false,
});
window.posthog = posthog;
