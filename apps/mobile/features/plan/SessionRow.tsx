// One planned session of a locked week: its local weekday and time in the pact's zone, and its reschedule state
// (AC-3.4, docs/DECISIONS.md W6 decision 12). On my own session: Move while `canOfferReschedule` holds, opening
// inline day and time chips (no Modal, no sheet: the camera-live pill stays visible) and Ask to move; a pending
// request says the original time stands until my partner answers. On my partner's session with a pending request:
// what they ask and, while it can still be answered and until my answer is accepted, Approve and Decline. A refusal
// shows its plain words. My own session of a locked week mounts the manual check-in (CheckInEntry: Start, running,
// End). Past the planning week every row says its verdict (VerdictLine), and my partner's submitted session offers
// Verify, which opens `/verify/<id>`, only while `canVerify` holds: never on my own session (AC-5.1). A missed row
// carries its rescue state (`rescue`, from features/rescue/rescue.ts `rescueOfferFor`, computed by the caller): on my
// partner's open miss a secondary Rescue key to `/rescue/<id>`; on my own, that my partner can rescue it (the API
// refuses the owner); once claimed, that it is being rescued while its rescue row is still open (`rescueRow`, rework
// round 2, F-m2: a rescue row itself missed leaves the original missed and says nothing more); with the week's
// allowance used, that none is left. Since wp8-a11y-pass-2 the Move day chips are named in full (weekdayLongText) and
// the sent and answered lines are spoken on iOS when they appear (Android reads their live region).
import { useRouter } from 'expo-router';
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { type PlannedSession, planningErrorKind } from '../../lib/api/planning';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { canVerify } from '../checkin/verdict';
import { VerdictLine } from '../checkin/VerdictLine';
import { isOpenRescue, type RescueOffer } from '../rescue/rescue';
import { CheckInEntry } from './CheckInEntry';
import { useRequestReschedule, useRespondReschedule } from './queries';
import { refusalKey } from './refusal';
import { Chip } from './SlotPicker';
import {
  canAnswerReschedule,
  canOfferReschedule,
  clockText,
  rescheduleTargets,
  slotText,
  weekdayLongText,
  weekdayText,
} from './week';

type Props = {
  session: PlannedSession;
  own: readonly PlannedSession[];
  weekStart: string;
  weekStatus: string;
  pactId: string;
  tz: string;
  myId: string | undefined;
  partnerName: string;
  now: number;
  used: number;
  /** The row's rescue state once the week is past planning; omitted, nothing about a rescue shows. */
  rescue?: RescueOffer;
  /** The rescue row of this session, when one was claimed (features/rescue/rescue.ts `rescueOf`). */
  rescueRow?: PlannedSession;
};

function MovePicker({
  session,
  own,
  weekStart,
  tz,
  now,
  pactId,
  onDone,
}: Pick<Props, 'session' | 'own' | 'weekStart' | 'tz' | 'now' | 'pactId'> & { onDone: (sent: boolean) => void }): ReactElement {
  const { t, i18n } = useTranslation();
  const ask = useRequestReschedule(pactId);
  const targets = rescheduleTargets(session, own, weekStart, tz, now);
  const [day, setDay] = useState<string | null>(null);
  const [startAt, setStartAt] = useState<string | null>(null);
  const times = targets.find((d) => d.day === day)?.times ?? [];

  return (
    <View style={ui.block} testID={`plan-move-${session.id}`}>
      <Text style={ui.label}>{t('plan.rescheduleTo')}</Text>
      <View style={styles.wrap}>
        {targets.map((d) => (
          <Chip
            key={d.day}
            label={weekdayText(d.day, i18n.language)}
            name={weekdayLongText(d.day, i18n.language)}
            selected={d.day === day}
            disabled={false}
            onPress={() => {
              setDay(d.day);
              setStartAt(null);
            }}
            testID={`plan-move-day-${d.day}`}
          />
        ))}
      </View>
      {times.length > 0 && (
        <View style={styles.wrap}>
          {times.map((time) => (
            <Chip
              key={time.minute}
              label={clockText(time.minute)}
              selected={time.startAt === startAt}
              disabled={false}
              onPress={() => setStartAt(time.startAt)}
              testID={`plan-move-time-${time.minute}`}
            />
          ))}
        </View>
      )}
      {ask.isError && <ErrorText>{t(refusalKey(planningErrorKind(ask.error)))}</ErrorText>}
      <View style={styles.wrap}>
        <ActionButton
          label={t('plan.rescheduleSend')}
          disabled={startAt === null}
          busy={ask.isPending}
          onPress={() => {
            if (startAt !== null) ask.mutate({ sessionId: session.id, newStartAt: startAt }, { onSuccess: () => onDone(true) });
          }}
          testID={`plan-reschedule-send-${session.id}`}
        />
        <ActionButton label={t('plan.rescheduleCancel')} onPress={() => onDone(false)} secondary />
      </View>
    </View>
  );
}

export function SessionRow(props: Props): ReactElement {
  const { session, weekStatus, pactId, tz, myId, partnerName, now, used, rescue, rescueRow } = props;
  const { t, i18n } = useTranslation();
  const [moving, setMoving] = useState(false);
  const [sent, setSent] = useState<'requested' | 'answered' | null>(null);
  useAnnounce(sent === null ? null : t(sent === 'requested' ? 'plan.rescheduleSent' : 'plan.answered'));
  const answer = useRespondReschedule(pactId);
  const router = useRouter();
  const mine = myId !== undefined && session.user_id === myId;
  const r = session.reschedule;
  const at = (iso: string) => slotText(iso, tz, i18n.language);

  const offer = mine && canOfferReschedule(session, { status: weekStatus }, myId, now, used);
  // Once my answer is accepted the keys go, before the refetch lands (round-1 review, RT3).
  const answerable = !mine && sent !== 'answered' && canAnswerReschedule(session, myId, now);

  let state: string | null = null;
  if (r?.status === 'pending') {
    state = mine
      ? t('plan.reschedulePending', { name: partnerName, time: at(r.new_start_at) })
      : t('plan.answerPending', { name: partnerName, time: at(r.new_start_at) });
  } else if (r?.status === 'approved' && session.rescheduled_from) {
    state = t('plan.rescheduleApproved', { time: at(session.rescheduled_from) });
  } else if (r?.status === 'declined') {
    state = t('plan.rescheduleDeclined');
  }

  return (
    <View style={[ui.block, styles.row]} testID={`plan-session-${session.id}`}>
      <Text style={ui.body}>{at(session.slot_start_at)}</Text>
      <Text style={ui.label}>{session.label}</Text>
      {weekStatus !== 'planning' && <VerdictLine session={session} />}
      {state !== null && <Text style={ui.label}>{state}</Text>}
      {rescue === 'offered' && (
        <ActionButton
          label={t('rescue.open')}
          onPress={() => router.push(`/rescue/${encodeURIComponent(session.id)}`)}
          secondary
          testID={`plan-rescue-${session.id}`}
        />
      )}
      {rescue === 'own' && (
        <Text style={ui.label} testID={`plan-rescue-own-${session.id}`}>
          {t('rescue.own', { name: partnerName })}
        </Text>
      )}
      {rescue === 'accepted' && session.status === 'missed' && rescueRow !== undefined && isOpenRescue(rescueRow) && (
        <Text style={ui.label} testID={`plan-rescue-under-way-${session.id}`}>
          {t('rescue.beingRescued')}
        </Text>
      )}
      {rescue === 'no-rescues-left' && <Text style={ui.label}>{t('rescue.noneLeft')}</Text>}
      {sent !== null && (
        <Text style={ui.label} accessibilityLiveRegion="polite" testID={`plan-sent-${session.id}`}>
          {t(sent === 'requested' ? 'plan.rescheduleSent' : 'plan.answered')}
        </Text>
      )}
      {offer && !moving && (
        <ActionButton
          label={t('plan.reschedule')}
          onPress={() => {
            setSent(null);
            setMoving(true);
          }}
          secondary
          testID={`plan-reschedule-${session.id}`}
        />
      )}
      {offer && moving && (
        <MovePicker
          {...props}
          onDone={(requested) => {
            setMoving(false);
            if (requested) setSent('requested');
          }}
        />
      )}
      {answerable && (
        <View style={styles.wrap}>
          <ActionButton
            label={t('plan.approve')}
            busy={answer.isPending}
            onPress={() => answer.mutate({ sessionId: session.id, approve: true }, { onSuccess: () => setSent('answered') })}
            testID={`plan-approve-${session.id}`}
          />
          <ActionButton
            label={t('plan.decline')}
            busy={answer.isPending}
            onPress={() => answer.mutate({ sessionId: session.id, approve: false }, { onSuccess: () => setSent('answered') })}
            secondary
            testID={`plan-decline-${session.id}`}
          />
        </View>
      )}
      {answer.isError && <ErrorText>{t(refusalKey(planningErrorKind(answer.error)))}</ErrorText>}
      {!mine && canVerify(session, myId, now) && (
        <ActionButton
          label={t('verify.open')}
          onPress={() => router.push(`/verify/${encodeURIComponent(session.id)}`)}
          secondary
          testID={`plan-verify-${session.id}`}
        />
      )}
      {mine && weekStatus === 'locked' && (
        <CheckInEntry session={session} pactId={pactId} tz={tz} weekStatus={weekStatus} myId={myId} now={now} />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    paddingVertical: theme.space.s,
    borderBottomWidth: 1,
    borderBottomColor: theme.color.inkSoft,
  },
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: theme.space.s },
});
