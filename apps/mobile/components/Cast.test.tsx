import { act, render, screen } from '@testing-library/react-native';

import { da } from '../lib/i18n/da';
import { en } from '../lib/i18n/en';
import '../lib/i18n';
import { useLocaleStore } from '../lib/i18n/locale-store';
import { Cast } from './Cast';
import { initials, MemberAvatar } from './MemberAvatar';

afterEach(async () => {
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

function hostTypes(): string[] {
  const out: string[] = [];
  const walk = (node: unknown): void => {
    if (Array.isArray(node)) return node.forEach(walk);
    if (node && typeof node === 'object' && 'type' in node) {
      out.push(String((node as { type: unknown }).type));
      walk((node as { children?: unknown }).children);
    }
  };
  walk(screen.toJSON());
  return out;
}

function flatStyle(style: unknown): Record<string, unknown> {
  return [style].flat(Infinity).reduce<Record<string, unknown>>((a, s) => ({ ...a, ...(s as object) }), {});
}

describe('initials', () => {
  it.each([
    ['Jonas', 'J'],
    ['Mette Hansen', 'MH'],
    ['user-synthetic-a', 'US'],
    ['  åse   østergaard  ', 'ÅØ'],
    ['42', '4'],
  ])('%s gives %s', (name, out) => {
    expect(initials(name)).toBe(out);
  });
});

describe('MemberAvatar', () => {
  it('labels you and your partner in da and en', async () => {
    await render(
      <>
        <MemberAvatar name="Jonas" role="you" />
        <MemberAvatar name="Mette" role="partner" />
      </>,
    );
    expect(screen.getByLabelText(da.cast.you)).toBeTruthy();
    expect(screen.getByLabelText('Mette, din partner')).toBeTruthy();
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    expect(screen.getByLabelText(en.cast.you)).toBeTruthy();
    expect(screen.getByLabelText('Mette, your partner')).toBeTruthy();
  });

  it('differs by shape, not colour alone', async () => {
    await render(
      <>
        <MemberAvatar name="Jonas" role="you" />
        <MemberAvatar name="Mette" role="partner" />
      </>,
    );
    const you = flatStyle(screen.getByTestId('avatar-you').props.style);
    const partner = flatStyle(screen.getByTestId('avatar-partner').props.style);
    expect(you.borderRadius).not.toBe(partner.borderRadius);
    expect(you.width).toBe(partner.width);
  });

  it('has a smaller size', async () => {
    await render(<MemberAvatar name="Jonas" role="you" size="sm" />);
    const sm = flatStyle(screen.getByTestId('avatar-you').props.style);
    expect(sm.width).toBeLessThan(48);
  });
});

describe('Cast', () => {
  it('shows both members as initials paired with their names, and no photo', async () => {
    await render(<Cast you={{ name: 'user-synthetic-a' }} partner={{ name: 'user-synthetic-b' }} />);
    expect(screen.getByLabelText(da.cast.label)).toBeTruthy();
    expect(screen.getByText('user-synthetic-a')).toBeTruthy();
    expect(screen.getByText('user-synthetic-b')).toBeTruthy();
    expect(screen.getAllByText('US')).toHaveLength(2);
    expect(hostTypes()).not.toContain('Image');
    expect(hostTypes().length).toBeGreaterThan(0);
  });

  it('takes no image prop', () => {
    // @ts-expect-error a member is a name only: no photo, source or URL.
    const withPhoto = <Cast you={{ name: 'Jonas', photo: 'synthetic.png' }} partner={{ name: 'Mette' }} />;
    // @ts-expect-error the avatar takes no source.
    const withSource = <MemberAvatar name="Jonas" role="you" source={{ uri: 'synthetic.png' }} />;
    expect([withPhoto, withSource]).toHaveLength(2);
  });
});
