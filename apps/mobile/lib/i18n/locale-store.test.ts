import { act } from '@testing-library/react-native';

import i18n from './index';
import { useLocaleStore } from './locale-store';

afterEach(async () => {
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('locale store', () => {
  it('starts in Danish', () => {
    expect(useLocaleStore.getState().locale).toBe('da');
  });

  it('switches the store and i18next to English', async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    expect(useLocaleStore.getState().locale).toBe('en');
    expect(i18n.language).toBe('en');
  });
});
