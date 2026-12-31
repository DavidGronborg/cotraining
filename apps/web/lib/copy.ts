// The landing and invite-page copy in Danish and English. One typed catalogue per locale, so a key
// missing from either language fails `tsc --noEmit`. Danish is the default, as in the app
// (apps/mobile/lib/i18n/index.ts). No store link and no personal data: the app is in closed beta.

export type Locale = 'da' | 'en';

export const DEFAULT_LOCALE: Locale = 'da';

export type Copy = {
  metaTitle: string;
  metaDescription: string;
  title: string;
  tagline: string;
  points: readonly [string, string, string];
  beta: string;
  switchLabel: string;
  inviteHeading: string;
  inviteLoading: string;
  inviteFrom: string;
  inviteNoName: string;
  inviteReliability: string;
  inviteLengthWeeks: string;
  inviteForfeit: string;
  inviteOpenApp: string;
  inviteLinkLabel: string;
  inviteGetApp: string;
  inviteGetAppNoLink: string;
  inviteInvalid: string;
  inviteBusy: string;
  inviteUnreachable: string;
  inviteSwitchLabel: string;
  // The magic-link fallback page (W14d): shown only when the link opens in a browser, never with the token.
  magicLinkHeading: string;
  magicLinkBody: string;
  magicLinkNotHere: string;
};

export const COPY: Record<Locale, Copy> = {
  da: {
    metaTitle: 'CoTraining',
    metaDescription: 'CoTraining er en app for to træningspartnere, der holder hinanden til ilden.',
    title: 'CoTraining',
    tagline: 'Træn sammen, og hold hinanden til ilden.',
    points: [
      'I indgår en aftale og planlægger jeres træninger.',
      'Under træningen bekræfter appen, at I begge er der.',
      'I godkender hinandens træninger og holder en fælles stime.',
    ],
    beta: 'CoTraining er i lukket beta.',
    switchLabel: 'English',
    inviteHeading: 'Invitation til CoTraining',
    inviteLoading: 'Henter invitationen …',
    inviteFrom: 'Du er inviteret af',
    inviteNoName: 'Du er inviteret til en aftale.',
    inviteReliability: 'Pålidelighed (0 til 100)',
    inviteLengthWeeks: 'Aftalens længde i uger',
    inviteForfeit: 'Konsekvens ved brud',
    inviteOpenApp: 'Åbn i appen',
    inviteLinkLabel: 'Linket til denne invitation:',
    inviteGetApp: 'Hent appen',
    inviteGetAppNoLink: 'CoTraining er i lukket beta. Åbn linket igen, når du har fået appen.',
    inviteInvalid: 'Invitationen findes ikke, er udløbet eller er allerede brugt.',
    inviteBusy: 'Der er travlt lige nu. Prøv igen om lidt.',
    inviteUnreachable: 'Invitationen kan ikke hentes lige nu. Du kan stadig åbne den i appen.',
    inviteSwitchLabel: 'English',
    magicLinkHeading: 'Log ind på CoTraining',
    magicLinkBody: 'Åbn linket fra mailen på den iPhone, hvor du har CoTraining. Så logger appen dig ind.',
    magicLinkNotHere: 'Denne side logger ingen ind. Har du ikke appen endnu, er CoTraining i lukket beta.',
  },
  en: {
    metaTitle: 'CoTraining',
    metaDescription: 'CoTraining is an app for two training partners who keep each other on track.',
    title: 'CoTraining',
    tagline: 'Train together, and keep each other on track.',
    points: [
      'You make a pact and plan your sessions.',
      'During a session the app confirms that you are both there.',
      'You verify each other’s sessions and keep a shared streak.',
    ],
    beta: 'CoTraining is in closed beta.',
    switchLabel: 'Dansk',
    inviteHeading: 'An invitation to CoTraining',
    inviteLoading: 'Loading the invitation …',
    inviteFrom: 'You are invited by',
    inviteNoName: 'You are invited to a pact.',
    inviteReliability: 'Reliability (0 to 100)',
    inviteLengthWeeks: 'Length of the pact in weeks',
    inviteForfeit: 'Forfeit if broken',
    inviteOpenApp: 'Open in the app',
    inviteLinkLabel: 'The link to this invitation:',
    inviteGetApp: 'Get the app',
    inviteGetAppNoLink: 'CoTraining is in closed beta. Open the link again once you have the app.',
    inviteInvalid: 'This invitation does not exist, has expired or has already been used.',
    inviteBusy: 'It is busy right now. Try again in a moment.',
    inviteUnreachable: 'The invitation cannot be loaded right now. You can still open it in the app.',
    inviteSwitchLabel: 'Dansk',
    magicLinkHeading: 'Sign in to CoTraining',
    magicLinkBody: 'Open the link from the email on the iPhone that has CoTraining. The app then signs you in.',
    magicLinkNotHere: 'This page signs no one in. If you do not have the app yet, CoTraining is in closed beta.',
  },
};
