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
};
