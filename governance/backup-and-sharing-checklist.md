# Backup and sharing checklist for governors

Use this for every backup or release of Cold Fold. Work from top to bottom.
Stop at any step that fails, and record it in the sign-off.

This file is written by hand. The merge-gate checklist in `checklist.md` is
separate and is generated from `policy.json`.

**Rules that always apply**

- The project is private. Do not push it to GitHub without the owner's approval.
- `cold-fold-framework` and `cold-fold-submission-check` are backed up together.
- Tick a step only after seeing the result yourself.
- Keep recipient addresses out of this file.

## 1. Approve

- [ ] The owner has approved this backup or release.
- [ ] One governor is named to carry it out, and another to check it.

## 2. Check the project

- [ ] All tests pass: `python -m pytest tests/`
- [ ] The policy is valid: `python scripts/governance.py validate-policy`
- [ ] The pipeline ends in `VERIFIED`: `python integrated_pipeline.py`
- [ ] The README and the pipeline describe the same model.
- [ ] The intended changes are committed locally in both folders.

`VERIFIED` means that the code follows the model's own rules. It is not
evidence for the physics.

## 3. Make the backup

- [ ] Both folders are copied into one new, dated folder.
- [ ] Every copied file matches its original.
- [ ] The Git history in the copy is intact: `git fsck --full`
- [ ] Files and Git history are scanned for passwords and keys.
- [ ] The zip passes its test and unpacks with every file.
- [ ] The zip's SHA-256 checksum is recorded in the sign-off.

## 4. Store the copies

- [ ] A drive that is physically separate from the PC
- [ ] OneDrive: upload confirmed
- [ ] iCloud Drive: upload confirmed
- [ ] Google Drive: upload confirmed

## 5. Share

- [ ] The owner has approved each recipient by name.
- [ ] Each address has been checked for typing errors.
- [ ] The link opens only for the chosen people, not for anyone with the link.
- [ ] Access is set to "Can view".
- [ ] Recipients know that the project is private.
- [ ] A date is set for removing access.

Removing access does not delete copies that people have already downloaded.

## 6. Prove it can be restored

- [ ] The zip has been downloaded from one cloud copy.
- [ ] Its checksum matches the one in the sign-off.
- [ ] It unpacks with every file.

To restore the project for use, put both folders back at their original paths.
Do not run Git inside a backup copy of `cold-fold-submission-check`: it still
points to the original project's history.

## Sign-off

| Item | Record |
|---|---|
| Backup name | |
| Date | |
| Commit, `cold-fold-framework` | |
| Commit, `cold-fold-submission-check` | |
| SHA-256 of the zip | |
| Steps that failed or were skipped | |
| Carried out by | |
| Checked by | |
| Decision (approve or reject) | |
