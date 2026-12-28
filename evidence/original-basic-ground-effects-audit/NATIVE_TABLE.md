# Native ground effects contract table

All types are numeric Terraria1.4.5.8 IDs. This table is CIL/readback audit evidence, not an implemented Lean FX port. All unpainted rows use canonical frame(0,0).

| Tile IDs | Sound type/style | Dust per MakeTileDust | RNG before NewDust | Post-newDust |
| --- | --- | --- | --- | --- |
| 0 | 0/1 | 0 | none | none |
| 1 | 21/1 | 1 | none | none |
| 2 | 0/1 | 0 if roll0, else 2 | Next(2) | none |
| 6 | 21/1 | 8 | none | none |
| 7 | 21/1 | 9 | none | none |
| 8 | 21/1 | 10 | none | none |
| 9 | 21/1 | 11 | none | none |
| 18 | 0/1 | 7 | none | none |
| 19 | 0/1 | 7 | none | none |
| 22 | 21/1 | 14 | none | none |
| 23 | 0/1 | 14 if roll0, else 17 | Next(2) | none |
| 25 | 21/1 | 14 if roll0, else 1 | Next(2) | none |
| 30 | 0/1 | 7 | none | none |
| 37 | 21/1 | 6 if roll0, else 23 | Next(2) | none |
| 38 | 21/1 | 1 | none | none |
| 53 | 0/1 | 32 | none | none |
| 56 | 21/1 | 37 | none | none |
| 57 | 0/1 | 36 | none | none |
| 58 | 21/1 | 6 if roll0, else 25 | Next(2) | none |
| 59 | 0/1 | 38 | none | none |
| 60 | 0/1 | 0 | none | none |
| 70 | 0/1 | 17 | none | none |
| 109 | 0/1 | 0 if roll0, else 47 | Next(2) | none |
| 147 | 2/48 or49 | 51 | none | none |
| 161 | 2/50 | 80 | none | none |
| 166 | 21/1 | 81 | none | none |
| 167 | 21/1 | 82 | none | none |
| 168 | 21/1 | 83 | none | none |
| 169 | 21/1 | 84 | none | none |
| 179 | 0/1 | 93 | none | none |
| 180 | 0/1 | 94 | none | none |
| 181 | 0/1 | 95 | none | none |
| 182 | 0/1 | 96 | none | none |
| 183 | 0/1 | 97 | none | none |
| 199 | 0/1 | 117 | none | none |
| 204 | 21/1 | 1 if roll0, else 117 | Next(2) | none |
| 381 | 0/1 | 258 | none | none |
| 477 | 0/1 | 0 if roll0, else 2 | Next(2) | none |
| 492 | 0/1 | 0 if roll0, else 47 | Next(2) | none |
| 512 | 0/1 | 93 | none | none |
| 513 | 0/1 | 94 | none | none |
| 514 | 0/1 | 95 | none | none |
| 515 | 0/1 | 96 | none | none |
| 516 | 0/1 | 97 | none | none |
| 517 | 0/1 | 258 | none | none |
| 534 | 0/1 | 299 | none | none |
| 535 | 0/1 | 299 | none | none |
| 536 | 0/1 | 300 | none | none |
| 537 | 0/1 | 300 | none | none |
| 539 | 0/1 | 301 | none | none |
| 540 | 0/1 | 301 | none | none |
| 625 | 0/1 | 305 | none | none |
| 626 | 0/1 | 305 | none | none |
| 627 | 0/1 | 267 | none | Disco RGB request; noGravity=true; noLightEmittance=true |
| 628 | 0/1 | 0 | none | Disco RGB request; noGravity=true; noLightEmittance=true |
| 633 | 0/1 | 36 if roll0, else237 | Next(6) | none |
| 661 | 0/1 | 14 if roll0, else 17 | Next(2) | none |
| 662 | 0/1 | 117 | none | none |

Count is3 for fail=true; fail=false is10, except534/536/539/625/627 use5. Snow147 also calls Next(2) to choose Sound Item48/49 before SoundEngine. sound0: variation Next(3), pitch Next(-10,11)*.01; sound21: variation Next(3), pitch0; sound2 styles48/49/50: pitch Next(-6,7)*.01. All retain common attenuation/pan/volume and the successful asset/backend gates.

Particle request is position(tile*16),16x16,speed0,alpha0,scale1,color0 except rainbow627/628 use current Disco RGB. Type628 really requests dust0 in this snapshot; do not substitute267 from its neighboring type627.
