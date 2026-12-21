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
};
