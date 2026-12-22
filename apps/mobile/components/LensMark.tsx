// The product's own drawn lens mark (UX-SPEC 11: a lens is a drawn mark, not a lucide icon; no emoji):
// a ring with a centre dot, drawn from Views so no SVG dependency is needed. `filled` fills the lens
// (the capturing state); `struck` draws a diagonal through it (camera off). Decorative: the owner
// carries the words and the accessible name.
import type { ReactElement } from 'react';
import { StyleSheet, View } from 'react-native';

import { edgeSm, space } from '../lib/tokens';
import { ROUND } from './metrics';

type Props = { color: string; filled?: boolean; struck?: boolean };

export function LensMark({ color, filled = false, struck = false }: Props): ReactElement {
  return (
    <View
      accessible={false}
      testID={filled ? 'lens-mark-filled' : 'lens-mark'}
      style={[styles.ring, { borderColor: color }, filled && { backgroundColor: color }]}
    >
      {!filled && <View style={[styles.dot, { backgroundColor: color }]} />}
      {struck && <View testID="lens-mark-strike" style={[styles.strike, { backgroundColor: color }]} />}
    </View>
  );
}

const styles = StyleSheet.create({
  ring: {
    width: space[4],
    height: space[4],
    borderRadius: ROUND,
    borderWidth: edgeSm,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dot: { width: space[1], height: space[1], borderRadius: ROUND },
  strike: {
    position: 'absolute',
    width: space[5],
    height: edgeSm,
    transform: [{ rotate: '-45deg' }],
  },
});
