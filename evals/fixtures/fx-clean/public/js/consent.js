CookieConsent.run({
  categories: {
    necessary: { enabled: true, readOnly: true },
    analytics: { enabled: false },
  },
  onChange: function ({ changedCategories }) {
    if (changedCategories.includes('analytics') && !CookieConsent.acceptedCategory('analytics')) {
      window.posthog && window.posthog.opt_out_capturing();
    }
  },
  language: {
    default: 'en',
    translations: {
      en: {
        consentModal: {
          title: 'Cookies on Kanto Events',
          description: 'We would like to use analytics cookies to see which events people view. They are off unless you allow them.',
          acceptAllBtn: 'Accept analytics',
          acceptNecessaryBtn: 'Reject all',
          showPreferencesBtn: 'Manage preferences',
        },
        preferencesModal: {
          title: 'Cookie preferences',
          acceptAllBtn: 'Accept all',
          acceptNecessaryBtn: 'Reject all',
          savePreferencesBtn: 'Save preferences',
          sections: [
            { title: 'Necessary', description: 'Needed for the site to work.', linkedCategory: 'necessary' },
            { title: 'Analytics', description: 'PostHog (EU), to count event page views.', linkedCategory: 'analytics' },
          ],
        },
      },
    },
  },
});
