// The pair chat's thread, pure (W13a, wp4b-mobile-chat): the infinite query's pages to the messages screen 16 draws.
// Pages arrive newest first (the first page is the newest, each `older` page is appended after it), and each page is
// oldest first, as the server orders the thread; the view is oldest first. A reaction is folded onto its message by
// `ref_id` and never drawn as a bubble of its own; a reaction whose message is not loaded is dropped. An item the app
// does not draw (`other`) is skipped. An item seen on two pages is kept once. No clock is read and no time is shown.
import { type ChatItem, type ChatPage, REACTION_CODES, type ReactionCode } from '../../lib/api/chat';

export type ThreadMessage = {
  id: string;
  mine: boolean;
  authorId: string;
  /** Null for a message whose author's account was deleted: the screen says it was removed. */
  body: string | null;
  createdAt: string;
  /** How many reactions of each code the message has. */
  reactions: Record<ReactionCode, number>;
  /** The codes I gave this message. */
  myReactions: Set<ReactionCode>;
};

function noReactions(): Record<ReactionCode, number> {
  return Object.fromEntries(REACTION_CODES.map((c) => [c, 0])) as Record<ReactionCode, number>;
}

/** The messages of the loaded pages, oldest first, each with its reactions. `meId` undefined: nothing is mine. */
export function threadView(pages: readonly ChatPage[], meId: string | undefined): ThreadMessage[] {
  const seen = new Set<string>();
  const items: ChatItem[] = [];
  for (const item of [...pages].reverse().flatMap((p) => p.items)) {
    if (seen.has(item.id)) continue;
    seen.add(item.id);
    items.push(item);
  }

  const messages: ThreadMessage[] = [];
  const byId = new Map<string, ThreadMessage>();
  for (const item of items) {
    if (item.kind !== 'message') continue;
    const m: ThreadMessage = {
      id: item.id,
      mine: meId !== undefined && item.actor_id === meId,
      authorId: item.actor_id,
      body: item.body,
      createdAt: item.created_at,
      reactions: noReactions(),
      myReactions: new Set(),
    };
    messages.push(m);
    byId.set(m.id, m);
  }
  for (const item of items) {
    if (item.kind !== 'reaction') continue;
    const target = byId.get(item.ref_id);
    if (target === undefined) continue;
    target.reactions[item.reaction] += 1;
    if (meId !== undefined && item.actor_id === meId) target.myReactions.add(item.reaction);
  }
  return messages;
}
