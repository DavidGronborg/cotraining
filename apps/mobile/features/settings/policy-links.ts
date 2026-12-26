// The policy pages Settings links to (screen 22). They live on the same public host as the invite links
// (`extra.linkDomain`, from COTRAINING_LINK_DOMAIN, docs/DECISIONS.md W5 decision 7): `/privacy` and `/terms`
// in Danish, `/en/privacy` and `/en/terms` in English (W6 decision 6). With no link domain configured there is
// no published page, so there is no link and Settings shows the row as not published. No host is written here.
import Constants from 'expo-constants';

import type { Locale } from '../../lib/i18n';

export type PolicyKind = 'privacy' | 'terms';

function linkDomain(): string | undefined {
  const value: unknown = Constants.expoConfig?.extra?.linkDomain;
  return typeof value === 'string' && value.length > 0 ? value : undefined;
}

/** The page for a policy in a language, or undefined while no link domain is configured. */
export function policyLink(kind: PolicyKind, locale: Locale): string | undefined {
  const domain = linkDomain();
  if (domain === undefined) return undefined;
  const prefix = locale === 'en' ? '/en' : '';
  return `https://${domain}${prefix}/${kind}`;
}
