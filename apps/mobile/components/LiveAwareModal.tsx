// The one allowed wrapper of react-native's Modal (AC-4.11: the indicator is never covered by a modal).
// A native modal is presented above the root tree, so the pill the root layout mounts cannot paint over
// it; this wrapper renders the pill inside the modal's own content instead. Every other file imports
// this, never `Modal` from react-native, and no route uses a modal `presentation`: the guard in
// components/modal-guard.test.ts fails the chain otherwise. The AC-4.11 device test is the arbiter of
// how native modals and sheets behave on iOS and Android. The pill reads the insets of the root layout's
// safe-area provider, whose React context reaches the modal's content.
import type { ReactElement } from 'react';
import { Modal, type ModalProps } from 'react-native';

import { CameraLivePill } from './CameraLivePill';

export function LiveAwareModal({ children, ...props }: ModalProps): ReactElement {
  return (
    <Modal {...props}>
      {children}
      <CameraLivePill />
    </Modal>
  );
}
