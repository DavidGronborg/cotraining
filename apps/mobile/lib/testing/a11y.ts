// Accessibility assertions for screen tests (AC-8.7, UX-SPEC 12; slice wp8-a11y-pass-1). Each walks the host tree a
// React Native Testing Library render produces (`screen.toJSON()`) and throws one error naming every offender, so a
// screen test calls them after each state it renders:
//
// - `expectAccessibleControls()`: every interactive host has an accessible name (`accessibilityLabel`), a role, and a
//   hit area of at least MIN_TARGET (44 pt) high, and wide too when it holds no text.
// - `expectTextScales()`: no text opts out of dynamic type or clips at large sizes.
// - `expectHeader()`: the screen marks at least one header, and every header has words.
//
// jest has no layout engine, so the hit area is computed from style, never measured (docs/DECISIONS.md W8 decisions,
// slice wp8-a11y-pass-1). The rule is conservative on purpose:
// - height = the largest of `height`, `minHeight` and (vertical padding + vertical border + the content line), where the
//   content line is the host's own text line (`lineHeight`, else 1.2 x `fontSize`, default size 14) for a Text or
//   TextInput host, and for a View host the tallest single line of the Text it holds (one line, never a sum: a row of
//   marks or a wrapped label is not counted as taller), so a View control with no text must declare `minHeight`;
// - `hitSlop` is never counted: React Native says the touch area "never extends past the parent view bounds" and an
//   overlapping sibling takes the touch (ViewPropTypes `hitSlop`), and a style-only check cannot see the parent's room,
//   so a control reaches the floor by its own size (`minHeight`, padding), never by slop;
// - width is checked only for a control with no text inside (an icon-only key must declare `minWidth` or `width`); a
//   control with words is assumed wide enough, which a device check confirms (AC-8.7, E8-6).
// A host is interactive when it is a TextInput, carries a press handler (`onPress`, `onClick`, `onLongPress`: a Pressable
// renders a View with `onClick`, a Link or a pressable Text keeps `onPress`) or an interactive role. A host with
// `pointerEvents="none"` (the camera-live pill) and a subtree hidden from assistive technology are skipped. A TextInput
// needs no role: its native role is its own. A disabled control is still checked: it is read and found.
// No copy lives here: the messages are for the test output only.
import { screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';

type Props = Record<string, unknown>;
type HostNode = { type: string; props: Props; children: (HostNode | string)[] | null };
type Root = HostNode | HostNode[] | null;

const INTERACTIVE_ROLES = new Set([
  'button',
  'link',
  'checkbox',
  'radio',
  'switch',
  'tab',
  'togglebutton',
  'menuitem',
  'adjustable',
  'combobox',
]);
const PRESS_HANDLERS = ['onPress', 'onClick', 'onLongPress'] as const;
const TEXT_HOSTS = new Set(['Text', 'TextInput']);
/** React Native's default font size when a style names none. */
const DEFAULT_FONT_SIZE = 14;
/** A text line's height as a multiple of its font size when no `lineHeight` is set. */
const LINE_FACTOR = 1.2;

function isNode(n: unknown): n is HostNode {
  return typeof n === 'object' && n !== null && 'type' in n && 'props' in n;
}

function rootOf(root: Root | undefined): HostNode[] {
  const r = root === undefined ? (screen.toJSON() as Root) : root;
  if (r === null) return [];
  return Array.isArray(r) ? r : [r];
}

function hidden(props: Props): boolean {
  return props.accessibilityElementsHidden === true || props.importantForAccessibility === 'no-hide-descendants';
}

/** Every host element reachable by assistive technology, depth first, in reading order. */
function hosts(root: Root | undefined): HostNode[] {
  const out: HostNode[] = [];
  const visit = (n: HostNode | string) => {
    if (!isNode(n) || hidden(n.props)) return;
    out.push(n);
    (n.children ?? []).forEach(visit);
  };
  rootOf(root).forEach(visit);
  return out;
}

function roleOf(props: Props): string | undefined {
  const role = props.accessibilityRole ?? props.role;
  return typeof role === 'string' && role.length > 0 ? role : undefined;
}

function labelOf(props: Props): string | undefined {
  const label = props.accessibilityLabel ?? props['aria-label'];
  return typeof label === 'string' && label.trim().length > 0 ? label : undefined;
}

function isInteractive(n: HostNode): boolean {
  if (n.props.pointerEvents === 'none') return false;
  if (n.type === 'TextInput') return true;
  if (PRESS_HANDLERS.some((h) => typeof n.props[h] === 'function')) return true;
  const role = roleOf(n.props);
  return role !== undefined && INTERACTIVE_ROLES.has(role);
}

function textOf(n: HostNode | string): string {
  if (!isNode(n)) return n;
  return (n.children ?? []).map(textOf).join('');
}

function hasText(n: HostNode): boolean {
  if (n.type === 'TextInput') return true;
  return textOf(n).trim().length > 0;
}

type Style = Record<string, unknown>;

function styleOf(n: HostNode): Style {
  return (StyleSheet.flatten(n.props.style as never) ?? {}) as Style;
}

function num(v: unknown): number {
  return typeof v === 'number' ? v : 0;
}

function sides(style: Style, axis: 'vertical' | 'horizontal'): number {
  const [a, b] = axis === 'vertical' ? (['Top', 'Bottom'] as const) : (['Left', 'Right'] as const);
  const pad = num(style.padding);
  const padAxis = style[`padding${axis === 'vertical' ? 'Vertical' : 'Horizontal'}`];
  const padOf = (side: string) => {
    const own = style[`padding${side}`];
    if (typeof own === 'number') return own;
    return typeof padAxis === 'number' ? padAxis : pad;
  };
  const border = (side: string) => {
    const own = style[`border${side}Width`];
    return typeof own === 'number' ? own : num(style.borderWidth);
  };
  return padOf(a) + padOf(b) + border(a) + border(b);
}

function lineOf(style: Style): number {
  const fontSize = typeof style.fontSize === 'number' ? style.fontSize : DEFAULT_FONT_SIZE;
  return typeof style.lineHeight === 'number' ? style.lineHeight : LINE_FACTOR * fontSize;
}

/** The tallest single text line inside a View host (0 when it holds no text). */
function textLine(n: HostNode): number {
  let tallest = 0;
  const visit = (c: HostNode | string) => {
    if (!isNode(c)) return;
    if (c.type === 'Text' && textOf(c).trim().length > 0) {
      tallest = Math.max(tallest, lineOf(styleOf(c)));
      return;
    }
    (c.children ?? []).forEach(visit);
  };
  (n.children ?? []).forEach(visit);
  return tallest;
}

/** The computed hit area of a host element, in points (see the rule at the top of this file). */
export function hitArea(n: HostNode): { height: number; width: number } {
  const style = styleOf(n);
  const line = TEXT_HOSTS.has(n.type) ? lineOf(style) : textLine(n);
  const height = Math.max(num(style.height), num(style.minHeight), sides(style, 'vertical') + line);
  const width = Math.max(num(style.width), num(style.minWidth), sides(style, 'horizontal'));
  return { height, width };
}

function explain(n: HostNode, why: string): string {
  const id = typeof n.props.testID === 'string' ? n.props.testID : '-';
  const text = textOf(n).trim().slice(0, 40);
  return `${n.type} testID=${id} role=${roleOf(n.props) ?? '-'} label=${labelOf(n.props) ?? '-'} text="${text}": ${why}`;
}

function fail(title: string, offenders: string[]): void {
  if (offenders.length > 0) throw new Error(`${title}:\n  ${offenders.join('\n  ')}`);
}

/** Every interactive host has a label, a role (a TextInput excepted) and a hit area of at least MIN_TARGET. */
export function expectAccessibleControls(root?: Root): void {
  const offenders: string[] = [];
  for (const n of hosts(root)) {
    if (!isInteractive(n)) continue;
    const why: string[] = [];
    if (labelOf(n.props) === undefined) why.push('no accessibilityLabel');
    if (n.type !== 'TextInput' && roleOf(n.props) === undefined) why.push('no role');
    const area = hitArea(n);
    if (area.height < MIN_TARGET) why.push(`hit area ${area.height} pt high, under ${MIN_TARGET}`);
    if (!hasText(n) && area.width < MIN_TARGET) why.push(`hit area ${area.width} pt wide, under ${MIN_TARGET}`);
    if (why.length > 0) offenders.push(explain(n, why.join('; ')));
  }
  fail('controls without a label, a role or a 44 pt target', offenders);
}

/** No Text or TextInput opts out of dynamic type (`allowFontScaling={false}`, a `maxFontSizeMultiplier` cap,
 * `adjustsFontSizeToFit`) or clips its words at a large size (`numberOfLines`). */
export function expectTextScales(root?: Root): void {
  const offenders: string[] = [];
  for (const n of hosts(root)) {
    if (!TEXT_HOSTS.has(n.type)) continue;
    const p = n.props;
    const why: string[] = [];
    if (p.allowFontScaling === false) why.push('allowFontScaling={false}');
    if (p.maxFontSizeMultiplier !== undefined && p.maxFontSizeMultiplier !== null && p.maxFontSizeMultiplier !== 0) {
      why.push(`maxFontSizeMultiplier=${String(p.maxFontSizeMultiplier)}`);
    }
    if (p.adjustsFontSizeToFit === true) why.push('adjustsFontSizeToFit');
    if (typeof p.numberOfLines === 'number' && p.numberOfLines > 0) why.push(`numberOfLines=${p.numberOfLines}`);
    if (why.length > 0) offenders.push(explain(n, why.join('; ')));
  }
  fail('text that does not scale or wrap', offenders);
}

/** The rendered screen marks at least one header, and each header has words or a label. */
export function expectHeader(root?: Root): void {
  const headers = hosts(root).filter((n) => roleOf(n.props) === 'header');
  if (headers.length === 0) throw new Error('no element with accessibilityRole="header"');
  fail(
    'headers without words',
    headers.filter((n) => labelOf(n.props) === undefined && textOf(n).trim().length === 0).map((n) => explain(n, 'empty header')),
  );
}

/** All three, for a full screen. */
export function expectAccessibleScreen(root?: Root): void {
  expectAccessibleControls(root);
  expectTextScales(root);
  expectHeader(root);
}

/** The rendered tree, or null when nothing was rendered in this test (RNTL's `screen` throws then). */
function renderedOrNull(): Root {
  try {
    return screen.toJSON() as Root;
  } catch {
    return null;
  }
}

/**
 * Check the state every test of the enclosing `describe` ends in. Call it inside a `describe`: a hook registered there
 * runs before React Native Testing Library's own cleanup (a root-level hook), so the last rendered state is still on
 * screen. `header` (default true) also asks for a header, for a full screen; a test that rendered nothing, or a
 * redirect that rendered null, is skipped, and a test that ends on the tests' `Redirect` stand-in (`testID="redirect"`)
 * has left the screen, so it is not asked for a header.
 */
export function checkEachTest({ header = true }: { header?: boolean } = {}): void {
  afterEach(() => {
    const root = renderedOrNull();
    if (root === null || (Array.isArray(root) && root.length === 0)) return;
    expectAccessibleControls(root);
    expectTextScales(root);
    const redirected = hosts(root).some((n) => n.props.testID === 'redirect');
    if (header && !redirected) expectHeader(root);
  });
}
