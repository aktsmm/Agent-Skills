# Recovery

A backup directory under LocalAppData/ImeDictionaryManager/Backups or the requested local backup root contains before.dic and sha256.txt. Apply also stores plan.json. Retain the original reviewed plan hash separately. Never write to the backup itself. No automatic retention deletion.

1. Stop any further writes. Check the owner of the target and whether the earlier call is still active. Reopen through Diagnose and Verify with the original hash. If the final set matches, do not repeat. If the original set matches, no compensation is needed.
2. For an intermediate or later state, compare affected keys with the approved plan. A saved plan alone does not establish which writes happened. Verify that each change to reverse belongs to that run. Hold conflicts and uncertain ownership. A later manual edit to the same key can be indistinguishable.
3. Restore prepares a new inverse plan from the verified backup and original plan. It can leave unrelated later registrations in place. Inspect the full delta. Explicit approval is required to apply it. Use the same target mode and a fresh output path.

```powershell
$undo = & $cli Restore -DictionaryPath $target -PlanPath (Join-Path $backup 'plan.json') -PlanHash $reviewedHash -OutputPath $undoFile
$undo.Steps
```

If authorized, apply and verify the inverse using its own hash. This creates another backup. If no changes are required, NoChange has no plan file.

For a standalone backup without plan.json, check its SHA-256 and inventory a copy. Compare with the current state and propose selective changes. Never silently replace a live .dic. On unreadable or unsupported data preserve the evidence, name the blocked keys without leaking unrelated words, and stop. Rehearsal is not an atomic transaction. A write can race another IME client even after the last comparison.
