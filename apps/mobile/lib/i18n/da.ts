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
  auth: {
    loading: 'Et øjeblik …',
    welcome: {
      title: 'Velkommen til CoTraining',
      lead: 'Log ind for at træne sammen med din makker.',
    },
    provider: {
      apple: 'Apple',
      google: 'Google',
    },
    apple: {
      button: 'Log ind med Apple',
      notConfigured: 'Log ind med Apple er ikke sat op i denne version endnu.',
      unavailable: 'Log ind med Apple virker ikke på denne enhed.',
    },
    google: {
      button: 'Log ind med Google',
      notConfigured: 'Log ind med Google er ikke sat op i denne version endnu.',
    },
    error: {
      failed: 'Kunne ikke logge ind med {{provider}}. Prøv igen.',
      unavailable: 'Login er ikke klar på serveren endnu. Prøv igen senere.',
      expired: 'Dit login udløb. Log ind igen.',
      network: 'Serveren kan ikke nås lige nu. Tjek din forbindelse.',
    },
    retry: 'Prøv igen',
    age: {
      title: 'Er du 16 år eller ældre?',
      body: 'CoTraining er for personer på 16 år og derover.',
      confirm: 'Jeg er 16 år eller ældre',
      continue: 'Fortsæt',
      back: 'Tilbage',
    },
  },
  devSignIn: {
    link: 'Test-login',
    title: 'Test-login',
    lead: 'Kun til test med syntetiske konti. Slås fra før enhver ekstern udgivelse.',
    email: 'E-mail (@example.test)',
    passphrase: 'Adgangsfrase',
    age: 'Testkontoen er 16 år eller ældre',
    submit: 'Log ind',
    back: 'Tilbage',
    banner: 'Test-login er slået til',
    emailDomain: 'Brug en syntetisk adresse, der ender på @example.test.',
    error: {
      off: 'Test-login er slået fra på serveren.',
      refused: 'Serveren afviste login, eller test-login er låst et stykke tid.',
      invalid: 'Tjek adressen og adgangsfrasen.',
      age: 'Bekræft at testkontoen er 16 år eller ældre.',
    },
  },
  profile: {
    title: 'Profil',
    displayName: 'Navn',
    displayNameEmpty: 'Ikke angivet',
    language: 'Sprog',
    timezone: 'Tidszone',
    useDeviceZone: 'Brug enhedens tidszone',
    save: 'Gem',
    saved: 'Gemt.',
    loading: 'Henter profilen …',
    error: {
      timezone: 'Tidszonen kendes ikke. Den gemte værdi er beholdt.',
      save: 'Kunne ikke gemme. Prøv igen.',
      load: 'Kunne ikke hente profilen.',
    },
    signOut: 'Log ud',
  },
  account: {
    profile: 'Profil',
  },
};
