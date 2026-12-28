# Finding for Root — `fallStart` is not maintained on landing (not part of the hurt package)

Capture: `.lake/original-player-hurt-client/run-hurt_contact_twice-*` (real client, audio on). The hit of update 1
knocks the player to the left; at update 13 the player lands on the work bench top (y 8998, `velocity.Y` 0) and
at update 14 the original's `fallStart` goes from 563 to 562. The session keeps 563: `fallStart` is written at
spawn, by the Hurt knockback and by the water-walk branch only. Position and velocity agree throughout.
First log: `client-replay-20261119-145122-12067/` (`MISMATCH tick 14 fallStart: Lean 563, original 562`), from a
check I had added for every update. Nothing in the session reads `fallStart` yet (there is no fall damage), so
this is a gap for the fall-damage work, together with `noFallDmg` / `extraFall`. The hurt driver now compares
`fallStart` only in updates with an accepted Hurt, where the knockback writes it.
