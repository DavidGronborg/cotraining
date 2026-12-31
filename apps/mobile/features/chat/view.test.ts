// The thread view: order across pages, reactions folded onto their message, mine, removed bodies, and what is never
// drawn (an unknown kind, a reaction whose message is not loaded). Every value is synthetic.
import { asTimelinePage, type ChatPage, REACTION_CODES } from '../../lib/api/chat';
import { opaque, timelineMessage, timelinePage, timelineReaction, USER_A, USER_B } from '../../lib/testing/fixtures';
import { threadView } from './view';

const id = (n: number) => `00000000-0000-7000-8000-00000000${String(n).padStart(4, '0')}`;

function page(...items: ReturnType<typeof timelineMessage>[]): ChatPage {
  return asTimelinePage(timelinePage(items, { older: opaque('older') }));
}

describe('threadView', () => {
  it('reads the pages oldest first: the older page before the newest, each in server order', () => {
    const newest = page(timelineMessage({ id: id(3), body: 'three' }), timelineMessage({ id: id(4), body: 'four' }));
    const older = page(timelineMessage({ id: id(1), body: 'one' }), timelineMessage({ id: id(2), body: 'two' }));
    expect(threadView([newest, older], USER_A).map((m) => m.body)).toEqual(['one', 'two', 'three', 'four']);
  });

  it('marks my messages, from the profile id', () => {
    const p = page(timelineMessage({ id: id(1), actor_id: USER_A }), timelineMessage({ id: id(2), actor_id: USER_B }));
    expect(threadView([p], USER_A).map((m) => m.mine)).toEqual([true, false]);
    expect(threadView([p], undefined).map((m) => m.mine)).toEqual([false, false]);
  });

  it('counts reactions per code, and which codes are mine', () => {
    const m = timelineMessage({ id: id(1) });
    const p = page(
      m,
      timelineReaction({ id: id(2), ref_id: m.id, actor_id: USER_A, reaction: 'heart' }),
      timelineReaction({ id: id(3), ref_id: m.id, actor_id: USER_B, reaction: 'heart' }),
      timelineReaction({ id: id(4), ref_id: m.id, actor_id: USER_B, reaction: 'clap' }),
    );
    const [view] = threadView([p], USER_A);
    expect(view.reactions).toEqual({ thumbs_up: 0, strong: 0, clap: 1, heart: 2 });
    expect([...view.myReactions]).toEqual(['heart']);
  });

  it('has a count for every reaction code', () => {
    const [view] = threadView([page(timelineMessage())], USER_A);
    for (const code of REACTION_CODES) expect(view.reactions[code]).toBe(0);
    expect(Object.keys(view.reactions).sort()).toEqual([...REACTION_CODES].sort());
  });

  it('never draws a reaction as a message, and drops one whose message is not loaded', () => {
    const p = page(timelineMessage({ id: id(1) }), timelineReaction({ id: id(2), ref_id: id(99) }));
    const views = threadView([p], USER_A);
    expect(views.map((m) => m.id)).toEqual([id(1)]);
    expect(views[0].reactions.thumbs_up).toBe(0);
  });

  it('skips an item of a kind it does not draw (negative control)', () => {
    const p = page(timelineMessage({ id: id(1) }), timelineMessage({ id: id(2), kind: 'snap', body: 'synthetic-hidden' }));
    const views = threadView([p], USER_A);
    expect(views.map((m) => m.id)).toEqual([id(1)]);
    expect(JSON.stringify(views)).not.toContain('synthetic-hidden');
  });

  it('keeps a removed body as null', () => {
    expect(threadView([page(timelineMessage({ body: null }))], USER_A)[0].body).toBeNull();
  });

  it('keeps an item seen on two pages once', () => {
    const shared = timelineMessage({ id: id(2) });
    const views = threadView([page(shared, timelineMessage({ id: id(3) })), page(timelineMessage({ id: id(1) }), shared)], USER_A);
    expect(views.map((m) => m.id)).toEqual([id(1), id(2), id(3)]);
  });

  it('is empty for no pages', () => {
    expect(threadView([], USER_A)).toEqual([]);
  });
});
