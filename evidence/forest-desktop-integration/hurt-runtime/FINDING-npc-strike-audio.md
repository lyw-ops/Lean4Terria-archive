# Finding for Root — NPC strike sound draws with audio on (not part of the hurt package)

Capture: `.lake/original-player-hurt-client/superseded-mechanic-strike-audio/run-hurt_contact_male-31162viu`
(desktop `Terraria.exe`, real client, **audio on**, the two actors of the `npc_shared_text` scenarios).

At update 1 the Angry Bones strikes the bound Mechanic. The original requests `SoundEngine.PlaySound(3, 51888, 9026, 1)`
(NPCHit), and because the sound is audible `LegacySoundPlayer` draws its pitch, `Main.rand.Next(-10, 11)`, while
the UpdateNPCs stream is swapped in: cursor 51 → 52 inside the sound, 53 at the end of the update. The Lean
session ends that update at 52 (`replay` log: `MISMATCH tick 1 UpdateNPCs cursor: Lean 52, original 53`,
`client-replay-20261119-144452-9077/`). All accepted `npc_shared_text_*` and `equip_*` timelines are audio-off,
where the original makes the request but draws nothing, so they do not show it.

So with a real audio device (every window run) each audible NPC hit / kill sound that the original plays from
the NPC phase consumes one draw the session does not. The NPC phase has no sound context today (`tileHitContext`
only reaches the player phase). This belongs with the NPC audio of package 2 (hit → HitEffect → HitSound);
I did not change it here. The hurt timelines keep only the Angry Bones, so no NPC strikes an NPC.
