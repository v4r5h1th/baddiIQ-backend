# Open items

## Security and test accounts

- [ ] Change the test account password exposed in a screenshot.
- [ ] In Supabase, check and delete any `smtp-probe-*` test users created during debugging.
- [ ] Confirm Supabase's minimum password length is set to 8.

## Authentication and email

- [ ] Complete and test password recovery in the app; decide between a link and a code.
- [ ] Replace the mock Google and Apple sign-in flows with real authentication.
- [ ] Configure exact Supabase redirect URLs when app deep links are implemented.
- [ ] Before launch, use an authenticated sender domain and verify email deliverability.

## Profile and settings

- [ ] Sync app settings with the backend; reconcile language and video quality options.
- [ ] Implement profile photo upload and persistent storage.

## Recording design

- [ ] Define how subscribers join a shared recording session, identify themselves, and grant or withdraw consent.
- [ ] Decide whether players can correct automatically detected scores.
- [ ] Define court inactivity detection, warnings, and behavior during connectivity loss.
- [ ] Validate edge hardware capacity, overhead camera coverage, player identification, masking, and scoring using real footage.
- [ ] Define venue administration and secure provisioning for court cameras and processing devices.

## Verification

- [ ] Test session restoration, refresh, logout and profile persistence after restarting the app.
- [ ] Verify Docker Compose.
