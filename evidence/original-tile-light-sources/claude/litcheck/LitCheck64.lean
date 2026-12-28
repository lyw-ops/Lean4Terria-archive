def lits : List (Float × UInt64) := [
  ((0 : Float), 0x0000000000000000),
  ((0.08 : Float), 0x3FB47AE147AE147B),
  ((0.1 : Float), 0x3FB999999999999A),
  ((0.3333333333333333 : Float), 0x3FD5555555555555),
  ((0.5 : Float), 0x3FE0000000000000),
  ((0.6 : Float), 0x3FE3333333333333),
  ((0.6666666666666666 : Float), 0x3FE5555555555555),
  ((1 : Float), 0x3FF0000000000000),
  ((2 : Float), 0x4000000000000000),
  ((255 : Float), 0x406FE00000000000),
  ((3 : Float), 0x4008000000000000),
  ((360 : Float), 0x4076800000000000),
  ((40500 : Float), 0x40E3C68000000000),
  ((6 : Float), 0x4018000000000000),
  ((6.283 : Float), 0x401921CAC083126F),
  ((6.2831854820251465 : Float), 0x401921FB60000000)
]
def main : IO Unit := do
  let bad := lits.filter (fun (f, b) => f.toBits != b)
  IO.println s!"checked {lits.length} bad {bad.length}"
