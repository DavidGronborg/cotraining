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
  camera: {
    name: 'Kamera live. Dine snaps bliver taget.',
    state: {
      live: 'Kamera live',
      ready: 'Kamera klar',
      capturing: 'Snap nu',
      off: 'Kamera slukket',
    },
  },
  pact: {
    state: {
      building: 'Båndet holder',
      at_risk: 'I fare',
      rescued: 'Reddet',
      lost: 'Ingens skyld',
      milestone: 'Milepæl',
    },
    weeks_one: '{{count}} uge',
    weeks_other: '{{count}} uger',
    hoursLeft_one: '{{count}} time tilbage',
    hoursLeft_other: '{{count}} timer tilbage',
  },
  cast: {
    label: 'Jer to',
    you: 'Dig',
    partner: '{{name}}, din partner',
  },
  nav: {
    back: 'Tilbage',
    tabs: 'Hovedmenu',
  },
};
