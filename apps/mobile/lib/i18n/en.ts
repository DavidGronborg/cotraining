import type { da } from './da';

// The English catalogue. Typed as the Danish one, so a key missing here fails the typecheck.
export const en: typeof da = {
  home: {
    title: 'CoTraining',
    health: {
      loading: 'Contacting the server …',
      ok: 'The server answers: all is well.',
      error: 'The server cannot be reached right now.',
      retry: 'Try again',
    },
    language: {
      label: 'Language',
      da: 'Dansk',
      en: 'English',
    },
  },
  camera: {
    name: 'Camera live. Your snaps are being taken.',
    state: {
      live: 'Camera live',
      ready: 'Camera ready',
      capturing: 'Snap now',
      off: 'Camera off',
    },
  },
  pact: {
    state: {
      building: 'Band holding',
      at_risk: 'At risk',
      rescued: 'Rescued',
      lost: "Nobody's fault",
      milestone: 'Milestone',
    },
    weeks_one: '{{count}} week',
    weeks_other: '{{count}} weeks',
    hoursLeft_one: '{{count}} hour left',
    hoursLeft_other: '{{count}} hours left',
  },
  cast: {
    label: 'You two',
    you: 'You',
    partner: '{{name}}, your partner',
  },
  nav: {
    back: 'Back',
    tabs: 'Main menu',
  },
  auth: {
    loading: 'One moment …',
    welcome: {
      title: 'Welcome to CoTraining',
      lead: 'Sign in to train together with your partner.',
    },
    provider: {
      apple: 'Apple',
      google: 'Google',
    },
    apple: {
      button: 'Sign in with Apple',
      notConfigured: 'Sign in with Apple is not set up in this build yet.',
      unavailable: 'Sign in with Apple does not work on this device.',
    },
    google: {
      button: 'Sign in with Google',
      notConfigured: 'Sign in with Google is not set up in this build yet.',
    },
    error: {
      failed: "Couldn't sign in with {{provider}}. Retry.",
      unavailable: 'Sign-in is not ready on the server yet. Try again later.',
      expired: 'Your sign-in expired. Sign in again.',
      network: 'The server cannot be reached right now. Check your connection.',
    },
    retry: 'Retry',
    age: {
      title: 'Are you 16 or older?',
      body: 'CoTraining is for people aged 16 and over.',
      confirm: 'I am 16 or older',
      continue: 'Continue',
      back: 'Back',
    },
  },
  devSignIn: {
    link: 'Test sign-in',
    title: 'Test sign-in',
    lead: 'For testing with synthetic accounts only. Turned off before any external release.',
    email: 'Email (@example.test)',
    passphrase: 'Passphrase',
    age: 'The test account is 16 or older',
    submit: 'Sign in',
    back: 'Back',
    banner: 'Test sign-in is on',
    emailDomain: 'Use a synthetic address ending in @example.test.',
    error: {
      off: 'Test sign-in is off on the server.',
      refused: 'The server refused the sign-in, or test sign-in is locked for a while.',
      invalid: 'Check the address and the passphrase.',
      age: 'Confirm that the test account is 16 or older.',
    },
  },
  profile: {
    title: 'Profile',
    displayName: 'Name',
    displayNameEmpty: 'Not set',
    language: 'Language',
    timezone: 'Timezone',
    useDeviceZone: "Use this device's timezone",
    save: 'Save',
    saved: 'Saved.',
    loading: 'Loading the profile …',
    error: {
      timezone: 'That timezone is not known. The saved value is kept.',
      save: "Couldn't save. Try again.",
      load: "Couldn't load the profile.",
    },
    signOut: 'Sign out',
  },
  account: {
    profile: 'Profile',
  },
};
