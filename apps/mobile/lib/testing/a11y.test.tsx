// The accessibility helper's own test: what passes, and the negative controls the slice's verification names (a
// pressable without a label, a target under 44 pt, body text with allowFontScaling={false}), each of which must throw.
import { render, screen } from '@testing-library/react-native';
import { Pressable, Text, TextInput, View } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import { checkEachTest, expectAccessibleControls, expectAccessibleScreen, expectHeader, expectTextScales, hitArea } from './a11y';

const noop = () => {};
const SLOP = 16;

describe('expectAccessibleControls', () => {
  it('passes labelled controls with a role and a 44 pt target', async () => {
    await render(
      <View>
        <Text accessibilityRole="header">Synthetic title</Text>
        <Pressable accessibilityRole="button" accessibilityLabel="Save" onPress={noop} style={{ minHeight: MIN_TARGET }}>
          <Text>Save</Text>
        </Pressable>
        <Pressable accessibilityRole="link" accessibilityLabel="Profile" onPress={noop} style={{ minHeight: MIN_TARGET }}>
          <Text style={{ fontSize: 15 }}>Profile</Text>
        </Pressable>
        <Text accessibilityRole="link" accessibilityLabel="Terms" onPress={noop} style={{ fontSize: 15, minHeight: MIN_TARGET }}>
          Terms
        </Text>
        <TextInput accessibilityLabel="Name" style={{ minHeight: MIN_TARGET }} />
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Back"
          onPress={noop}
          style={{ minHeight: MIN_TARGET, minWidth: MIN_TARGET }}
        >
          <View />
        </Pressable>
        <View pointerEvents="none" accessibilityRole="button">
          <Text>Status, not a control</Text>
        </View>
      </View>,
    );
    expect(() => expectAccessibleScreen()).not.toThrow();
  });

  it('skips a subtree hidden from assistive technology', async () => {
    await render(
      <View importantForAccessibility="no-hide-descendants">
        <Text onPress={noop}>hidden</Text>
      </View>,
    );
    expect(() => expectAccessibleControls()).not.toThrow();
  });

  it('negative control: a pressable without a label fails', async () => {
    await render(
      <Pressable accessibilityRole="button" onPress={noop} style={{ minHeight: MIN_TARGET }} testID="unlabelled">
        <Text>Save</Text>
      </Pressable>,
    );
    expect(() => expectAccessibleControls()).toThrow(/testID=unlabelled.*no accessibilityLabel/);
  });

  it('negative control: a target under 44 pt fails', async () => {
    await render(
      <Pressable accessibilityRole="button" accessibilityLabel="Save" onPress={noop} style={{ minHeight: MIN_TARGET - 1 }} testID="small">
        <Text>Save</Text>
      </Pressable>,
    );
    expect(() => expectAccessibleControls()).toThrow(/testID=small.*43 pt high, under 44/);
  });

  it('a pressable without a role fails', async () => {
    await render(
      <Pressable accessibilityLabel="Save" onPress={noop} style={{ minHeight: MIN_TARGET }} testID="roleless">
        <Text>Save</Text>
      </Pressable>,
    );
    expect(() => expectAccessibleControls()).toThrow(/testID=roleless.*no role/);
  });

  it('an icon-only control without a width fails', async () => {
    await render(
      <Pressable accessibilityRole="button" accessibilityLabel="Back" onPress={noop} style={{ minHeight: MIN_TARGET }} testID="icon">
        <View />
      </Pressable>,
    );
    expect(() => expectAccessibleControls()).toThrow(/testID=icon.*pt wide, under 44/);
  });

  it('a text link with no slop is under the floor', async () => {
    await render(
      <Text accessibilityRole="link" accessibilityLabel="Profile" onPress={noop} style={{ fontSize: 15 }} testID="link">
        Profile
      </Text>,
    );
    expect(() => expectAccessibleControls()).toThrow(/testID=link/);
  });

  it('a pressable around one line of text is under the floor', async () => {
    await render(
      <Pressable accessibilityRole="link" accessibilityLabel="Profile" onPress={noop} testID="tight">
        <Text style={{ fontSize: 15 }}>Profile</Text>
      </Pressable>,
    );
    expect(() => expectAccessibleControls()).toThrow(/testID=tight.*18 pt high/);
  });

  it('negative control: a link that reaches 44 pt only through hitSlop fails, in a parent without padding', async () => {
    await render(
      <View>
        <Pressable accessibilityRole="link" accessibilityLabel="Profile" onPress={noop} hitSlop={{ top: SLOP, bottom: SLOP }} testID="slop">
          <Text style={{ fontSize: 15 }}>Profile</Text>
        </Pressable>
      </View>,
    );
    expect(() => expectAccessibleControls()).toThrow(/testID=slop.*18 pt high, under 44/);
  });

  it('hitSlop is not counted in a padded parent either: the platform may still clip it or give it to a sibling', async () => {
    await render(
      <View style={{ padding: SLOP }}>
        <Pressable accessibilityRole="link" accessibilityLabel="Profile" onPress={noop} hitSlop={SLOP} testID="padded">
          <Text style={{ fontSize: 15 }}>Profile</Text>
        </Pressable>
      </View>,
    );
    expect(() => expectAccessibleControls()).toThrow(/testID=padded.*18 pt high, under 44/);
  });

  it('a disabled control is still checked', async () => {
    await render(
      <Pressable accessibilityRole="link" accessibilityState={{ disabled: true }} disabled onPress={noop} testID="off">
        <Text>Privacy</Text>
      </Pressable>,
    );
    expect(() => expectAccessibleControls()).toThrow(/testID=off/);
  });
});

describe('hitArea', () => {
  it('adds padding, border and the text line, never the slop', async () => {
    await render(
      <Pressable testID="p" onPress={noop} hitSlop={4} style={{ paddingVertical: 5, borderWidth: 1 }}>
        <Text style={{ fontSize: 10 }}>x</Text>
        <Text style={{ lineHeight: 20 }}>y</Text>
      </Pressable>,
    );
    const node = screen.toJSON() as never;
    expect(hitArea(node).height).toBe(5 + 5 + 1 + 1 + 20);
  });
});

describe('expectTextScales', () => {
  it('passes scalable text', async () => {
    await render(<Text>Body</Text>);
    expect(() => expectTextScales()).not.toThrow();
  });

  it('negative control: body text with allowFontScaling={false} fails', async () => {
    await render(
      <View>
        <Text allowFontScaling={false} testID="fixed">
          Body
        </Text>
      </View>,
    );
    expect(() => expectTextScales()).toThrow(/testID=fixed.*allowFontScaling=\{false\}/);
  });

  it('a clip or a cap fails', async () => {
    await render(
      <View>
        <Text numberOfLines={2} testID="clip">
          Body
        </Text>
        <Text maxFontSizeMultiplier={1.5} testID="cap">
          Body
        </Text>
        <Text adjustsFontSizeToFit testID="shrink">
          Body
        </Text>
      </View>,
    );
    expect(() => expectTextScales()).toThrow(/clip[\s\S]*cap[\s\S]*shrink/);
  });
});

describe('expectHeader', () => {
  it('fails a screen with no header', async () => {
    await render(<Text>Body</Text>);
    expect(() => expectHeader()).toThrow(/no element with accessibilityRole="header"/);
  });

  it('fails an empty header', async () => {
    await render(<View accessibilityRole="header" />);
    expect(() => expectHeader()).toThrow(/empty header/);
  });
});

describe('checkEachTest', () => {
  checkEachTest();
  // Registered after checkEachTest in the same describe: it runs before the testing library's root-level cleanup too,
  // so the rendered tree is still there when the check runs (the order the helper relies on).
  afterEach(() => {
    expect(screen.toJSON()).not.toBeNull();
  });

  it('checks the state a test ends in while it is still rendered', async () => {
    await render(
      <View>
        <Text accessibilityRole="header">Synthetic title</Text>
        <Pressable accessibilityRole="button" accessibilityLabel="Save" onPress={noop} style={{ minHeight: MIN_TARGET }}>
          <Text>Save</Text>
        </Pressable>
      </View>,
    );
    expect(screen.getByText('Save')).toBeTruthy();
  });

  it('asks no header of a test that ends on the Redirect stand-in', async () => {
    await render(<View testID="redirect" />);
    expect(screen.getByTestId('redirect')).toBeTruthy();
  });
});

describe('checkEachTest with nothing rendered', () => {
  checkEachTest();

  it('skips a test that rendered nothing', () => {
    expect(true).toBe(true);
  });
});
