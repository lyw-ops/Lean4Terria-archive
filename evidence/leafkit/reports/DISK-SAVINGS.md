# leafkit disk savings (2026-11-20)

## gc demos (pack -> read back -> delete; nothing deleted before its chunk verified)
| leaf | deleted (apparent) | archive | really freed | verify before -> after |
|---|---|---|---|---|
| example | 195.8 MiB (31 files) | 56.6 MiB | statvfs 195.7 MiB (no clones) -> net ~139 MiB | ACCEPT -> ACCEPT |
| wiring-switches | 53.5 MiB (97) | 12.7 MiB | statvfs 14.6 MiB: most intermediates were APFS clones of the shared unit cache -> net ~2 MiB | AWN -> AWN |
| merchant-shop | 3740.6 MiB (336, two runs) | 1071.6 MiB | not measurable for run 1 (stopped by Root at chunk 008; other writers active); du of the leaf outside gc/ fell 4.55 GiB of which 0.93 GiB is the 12:44 user-approved cleanup -> ours ~3.6 GiB, net of archive ~2.6 GiB (upper bound if any file was a clone) | AWN -> AWN |

- APFS: `du`/st_size count clones in full. gc now records per file `links` and the APFS private size
  (getattrlist ATTR_CMNEXT_PRIVATESIZE) and reports `privateBytesFreed` (lower bound of space returned) and
  `sharedOrLinkedBytesNotFreed`; the runs above predate that field (it was added after them).
- merchant-shop: 103 members listed (not deleted) in GC-20261120-123300.json were removed at 12:44 by a separate
  cleanup (9 `build-products.deleted-manifest.json` files record their hashes); they are not in leafkit's archive.

## Dynamic linking (going forward)
- replay / mutant executable: 101,501,008 B static -> 96,544 B shared (example); outputs byte-identical (linkcheck.json).
- example negatives: n1 (static, only the survivor kept) 97 MiB -> n3 (shared, all 15 kept) ~1.5 MiB.
- corpora: corpus.ndjson 587,399 B -> corpus.ndjson.gz 95,509 B (example), read directly by the drivers.
