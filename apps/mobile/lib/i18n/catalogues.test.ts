import { da } from './da';
import { en } from './en';
import i18n from './index';

type Tree = { [key: string]: unknown };

function leaves(tree: Tree, prefix = ''): Map<string, unknown> {
  const out = new Map<string, unknown>();
  for (const [k, v] of Object.entries(tree)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v !== null && typeof v === 'object') {
      for (const [ck, cv] of leaves(v as Tree, key)) out.set(ck, cv);
    } else {
      out.set(key, v);
    }
  }
  return out;
}

describe('catalogues (AC-8.6)', () => {
  const daKeys = leaves(da);
  const enKeys = leaves(en);

  it('has the same keys in da and en', () => {
    const missingInEn = [...daKeys.keys()].filter((k) => !enKeys.has(k));
    const missingInDa = [...enKeys.keys()].filter((k) => !daKeys.has(k));
    expect({ missingInEn, missingInDa }).toEqual({ missingInEn: [], missingInDa: [] });
  });

  it('has a non-empty string at every leaf', () => {
    const empty = [...daKeys, ...enKeys]
      .filter(([, v]) => typeof v !== 'string' || v.trim().length === 0)
      .map(([k]) => k);
    expect(empty).toEqual([]);
  });

  it('starts in Danish', () => {
    expect(i18n.language).toBe('da');
  });
});
