// The landing and invite-placeholder copy in Danish and English. One typed catalogue per locale, so a key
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
  inviteBody: string;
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
    inviteBody: 'Invitationslinks er ikke åbne endnu. Åbn linket igen, når du har fået appen.',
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
    inviteBody: 'Invite links are not live yet. Open the link again once you have the app.',
  },
};
