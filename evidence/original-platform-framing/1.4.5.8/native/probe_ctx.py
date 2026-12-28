from banklib import *
s = CStream(); host_base(s)
N = ["InventoryItem", "InventoryCoin", "InventoryAmmo", "ChestItem", "BankItem", "MouseItem", "VoidItem"]
for n in N: s.gets(n, "Terraria.UI.ItemSlot+Context", n, "i32")
res, _ = run_named("probe_ctx", s); print({k: v for k, v in res if k in N})
