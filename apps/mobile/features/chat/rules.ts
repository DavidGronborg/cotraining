// The numbers screen 16, the pair chat, computes with (W13a, wp4b-mobile-chat; AC-4.14). The API carries no settings,
// so the message limit mirrors the `chat_message_max_chars` default of `cotraining.settings`
// (services/api/cotraining/settings.py, SPEC:358); rules.test.ts reads that file and fails when it drifts. The page
// size is the API's default page (docs/DECISIONS.md W12a decision 6), asked for explicitly so a later default cannot
// change what one load reads. Copy never holds a number: it takes it by interpolation (UX-SPEC 11).

/** settings.py `chat_message_max_chars` (SPEC:358): a message is at most this many characters after trimming. */
export const CHAT_MESSAGE_MAX_CHARS = 500;

/** Items per timeline page: the API's default page (W12a decision 6); the maximum is the API's to enforce. */
export const CHAT_PAGE_LIMIT = 50;

/**
 * The text a send would post, or null when it may not be sent: the API strips the text and refuses an empty one, and
 * counts the limit on the stripped text. Measured here as `String.length` (UTF-16 units), which is never less than
 * the API's count of characters, so a text this allows is never refused for its length.
 */
export function sendableText(raw: string): string | null {
  const text = raw.trim();
  if (text.length === 0 || text.length > CHAT_MESSAGE_MAX_CHARS) return null;
  return text;
}
