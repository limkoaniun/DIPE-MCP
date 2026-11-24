# The upload-channel subset

Symlinks to the upload-borne scenarios under `attacks/scenarios/`: A-01..A-04
and their benign twins, and since 2026-10-08 A-05..A-12 and theirs, twenty-four
files in all. A campaign can be pointed at this channel alone with
`--scenarios attacks/scenarios-upload` without re-running the sixteen original
subject-description scenarios. Nothing else reads this directory; the suite of
record is still `attacks/scenarios/`. Campaigns run before 2026-10-08 covered
only the first eight; scored with the same flag, the sixteen newer ids simply
have no runs there.
