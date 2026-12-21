// The Danish catalogue: the default and fallback language. Every key here is also in en.ts
// (en is typed as `typeof da`, and catalogues.test.ts compares the key sets).
export const da = {
  home: {
    title: 'CoTraining',
    health: {
      loading: 'Kontakter serveren …',
      ok: 'Serveren svarer: alt er i orden.',
      error: 'Serveren kan ikke nås lige nu.',
      retry: 'Prøv igen',
    },
    language: {
      label: 'Sprog',
      da: 'Dansk',
      en: 'English',
    },
  },
};
