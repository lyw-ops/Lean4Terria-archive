# Source ownership released; private QA complete

OriginalPickupSound.lean is frozen and released to Root for its joint build. No more production edits by this agent are planned. The compiled/linked positive replay passes all1952 native calls, including continuous RNG and Stop/overlap contracts. All23 compiled/linked private controls are now rejected at runtime. REPORT.md and the final source-sha256.json finish the handoff.

API: playGrab context random; playCoin context random (starGame : Bool := false). Shared Context/PlayedSound are reused. Requests are7/38,global(-1,-1),style1. Grab variation0 uses Sounds/Grab,stops the prior Grab and creates a fresh instance. Coin variation0..4 uses Sounds/Coin_0..4,never stops old Coin voices and creates a fresh overlapping instance. Returned RNG already owns all1/2 pitch/variation draws; backend must not draw again.

Production SHA256: b999e6036caac903451d351733bc5951d04ac3e26e65434d0bc72af5bdfac554

All six real installed XNB files exist, exact bytes/hashes in assets.json. Grab47353;Coin_0 61579;Coin_1 9685;Coin_2 13037;Coin_3 143009;Coin_4 14137 bytes. Legacy LoadAll directly names Sounds/Grab and loops Sounds/Coin_+index; this is not the different Sounds/Coins asset.
