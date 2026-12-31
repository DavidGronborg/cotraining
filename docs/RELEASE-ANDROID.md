# Releasing the Android app to the Play internal track

David's hand steps, from nothing to a CoTraining build on an Android phone through Google Play's internal testing track (AC-10.1, the Android half). Every step here is David's: an agent never signs in to Google Play, Google Cloud or Expo, never runs `eas build` or `eas submit`, and never writes an id, key or token into this repository.

Scope: the Play **internal** track only (no closed or open testing, no production, no real users under D6). The listing text, data safety and content rating answers are in `docs/STORE-METADATA.md`; the operations runbook is `docs/RUNBOOK.md`. The iOS path is `docs/RELEASE-IOS.md`.

These steps are written from Expo's documented submit options (checked 2026-12-28) and from knowledge of the Play Console; none has been run for this app. Each step marked **VERIFY (David)** is unproven until he runs it.

## What the repository already holds

- `apps/mobile/eas.json` `submit.production.android`: `track: internal` and `releaseStatus: draft`. Nothing else: no service account key path, no application id. `apps/mobile/eas-submit.test.ts` fails when a credential key, a key file name or an iOS submit profile other than production's `ascAppId` (`docs/RELEASE-IOS.md` step 7) is added, or when the production build profile loses the Android version code increment.
- The three build profiles (`development`, `preview`, `production`), shared with iOS. They set no Android variable yet; `production` raises the iOS build number and the Android version code (`ios.autoIncrement`, `android.autoIncrement`); see the prerequisite below.

## Prerequisite: the application id

An Android build needs one thing the configuration does not hold yet: the application id. A follow-up slice adds it.

### The application id

`apps/mobile/app.config.ts` has no `android.package`, so an Android build fails in EAS's config step until a follow-up slice adds one. The web association already reads the id from `COTRAINING_ANDROID_PACKAGE` (`docs/DECISIONS.md`, W3 decisions, slice wp0-web-static); the follow-up wires the same variable into `app.config.ts` and every `eas.json` profile, as `COTRAINING_IOS_BUNDLE_ID` is.

The id is permanent in Play once the first build is uploaded. Recommended: `dk.dsgit.cotraining`, the same shape as the iOS bundle id (O1). **VERIFY (David):** choose it, and record the choice in `docs/DECISIONS.md` before the follow-up slice.

### The version code increment

`apps/mobile/eas.json` keeps the app version on EAS's servers (`cli.appVersionSource: remote`), and `build.production` sets `autoIncrement: true` under both `ios` and `android`. EAS therefore raises the Android version code it stores on each production build, and Play accepts each new upload, including a roll-forward build (`docs/RUNBOOK.md`); Play refuses an upload whose version code it has already seen. `apps/mobile/eas-submit.test.ts` fails if `build.production.android.autoIncrement` is removed. The setting is inert until the application id lands. **VERIFY (David):** EAS's remote version code behaviour on the first two Android builds.

## Hand steps, in order

1. **Play Console developer account.** Register at <https://play.google.com/console> (one-time fee; organisation or personal account). **VERIFY (David):** the account type and its identity checks.
2. **Create the app.** In the Play Console, *Create app*: name "CoTraining", default language Danish (`da-DK`), app (not game), free. Accept the declarations only after reading them.
3. **Store listing.** Copy the Danish and English text from `docs/STORE-METADATA.md`, "Google Play listing". Screenshots and the feature graphic are still to come.
4. **App content.** Answer data safety, content rating and target audience from `docs/STORE-METADATA.md`, "Google Play data safety" and "Content rating and audience". Every row marked VERIFY there is David's answer to give.
5. **Service account for submission.** In Google Cloud, create a service account in a project of David's, create a JSON key for it, and grant it access in the Play Console (*Users and permissions*, invite the service account's address, with release rights to this app). **VERIFY (David):** the current console path and the permission names.
6. **Give the key to Expo, not to the repository.** On expo.dev, the project, *Credentials*, *Android*, the application id, *Google Service Account Key*: upload the JSON key. Then delete the key file from the local disk. `eas submit` uses the key assigned to the app on Expo's servers when `eas.json` names no `serviceAccountKeyPath`, which it never does (Expo documentation, `eas.json` submit reference, checked 2026-12-28).
7. **Build for the store.**

   ```bash
   cd apps/mobile
   eas build -p android --profile production
   ```

   On the first run EAS offers to create the upload keystore and keeps it on expo.dev. Let it; never download the keystore into the repository. Fails until the application id above is set.
8. **First upload by hand, if Play requires it.** Play has been known to refuse an API upload for an app that has never had a build uploaded through the console. **VERIFY (David):** if `eas submit` is refused for that reason, download the `.aab` from the build page, upload it once by hand to the internal track in the Play Console, and use step 9 from then on.
9. **Submit to the internal track.**

   ```bash
   eas submit -p android --profile production --latest
   ```

   The build lands on the internal track as a draft (`releaseStatus: draft`): nothing reaches a tester until step 10.
10. **Release the draft and add testers.** In the Play Console, *Testing*, *Internal testing*: create the testers list (David's own Google account; synthetic accounts only under D6), review the draft release and roll it out. Open the opt-in link on the Android phone, accept, and install CoTraining from Play.

## Where the service account key lives

- **Google Cloud:** the service account and its key (the key can be revoked or rotated there).
- **expo.dev:** the uploaded copy, under the project's Android credentials, which `eas submit` reads.
- Never in this repository, never on the local disk after step 6, and never in a CI variable unless a CI submit is decided later (it is not today).

## The test sign-in

`EXPO_PUBLIC_DEV_SIGNIN` is never set in `eas.json` outside `development`, which sets it `off` (`app.config.test.ts` fails otherwise). To test with the D8 sign-in, set it on expo.dev as for iOS (`docs/RELEASE-IOS.md` step 11). It must be off before any release beyond internal testing.

## What never goes into the repository

Google service account JSON key, upload keystore (`.jks`, `.keystore`) and its passwords, Play Console sign-in, Google Cloud credentials, Expo access token. Google Cloud, Play and expo.dev hold them.
