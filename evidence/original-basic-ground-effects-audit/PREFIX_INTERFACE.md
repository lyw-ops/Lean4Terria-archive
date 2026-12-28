# Ground prefix: released stable interface

2026-11-19 RELEASED: OriginalTileHitEffects.lean is frozen and its ownership returned to Root. Only that production file changed. Root owns Runtime/Bank/Chest/Session/Desktop/native. Existing emit/Context/Result/PlayedSound/playDig signatures stay unchanged. New `playTink` has the same argument/result shape as playDig; Root dispatches PlayedSound.request.typeId0 to Dig and21 to Tink. Both variation values index the three corresponding sound assets. Tink has one Next(3), pitch=request.pitchOffset (clamped), and no random pitch. Playback must not draw RNG again.

Supported ground scope:54 of audited58 IDs, plus the existing49/372/646 candle types (57 total), canonical wood18/19 styles as before. Unsupported ground IDs:147 snow and161 ice (need Item48/49/50 sound backend),627/628 rainbow moss (live Disco color and persistent noLightEmittance). Existing unsupported furniture styles/paint restrictions remain. Ordinary supported ground paint is accepted. Unsupported returns before consuming RNG/reserving slots/queuing sounds or particles; it must still be handled as an explicit caller boundary.

Grass and other random dust choices happen per loop before NewDust, including a full/gated/sentinel call. WorldGen.genRand is Main.rand in this exact desktop binary (original get_genRand CIL), so the shared Main.rand contract is correct for these branches. No snow/ice branch is being approximated as Dig/Tink. Grass GroundHit.fail stays unchanged.

Birth mapping and exact per-tile dust/sound rules are NATIVE_TABLE.md. All supported types request position(tile*16),width16,height16,speed0,alpha0,color0,scale1, with no caller post-modification; their underlying NewDust may have type-specific tails. Dust types required for the lifecycle audit:0,1,2,6,7,8,9,10,11,14,17,23,25,29,32,36,37,38,47,81,82,83,84,93,94,95,96,97,117,237,242,258,299,300,301,305. Dust267 and0 with rainbow color/post-flags remain excluded.

Native positive suites:268 supported broad prefixes/1504 births/148 sound instances;196 core full-context prefixes/643 births/70 instances; old five-type140 prefixes/910 NewDust/454 births/50 instances.18/18 compiled-and-linked mutants are rejected at runtime. First-prefix snapshots are retained separately before recursive framing. See IMPLEMENTATION.md and implementation-sha256.json.

Only sound/birth prefixes are released. Shared caller integration, native Tink playback and the separate particle lifecycle/alpha/draw audit are Root-owned and not claimed as finished here.
