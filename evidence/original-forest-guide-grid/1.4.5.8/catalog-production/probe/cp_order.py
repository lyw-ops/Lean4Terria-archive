"""Client start-up order for the private host: Program.RunGame calls
LanguageManager.Instance.SetLanguage(GameCulture.DefaultCulture) BEFORE Lang.InitializeLegacyLocalization (IL_0005 then
IL_006d). The grid round's host base (fullworld.base) initialises the Lang caches first and sets the language later,
so a LocalizedText that GetText creates for a missing key (e.g. ItemTooltip.IceTorch) keeps EnglishValue null there
and passes LocalizedText.HasValue; created with English active (LocalizedText..ctor -> SetValue: EnglishValue = key)
it does not. Importing this module makes every host built through guide_capture.base follow the client order."""
import guide_capture, fullworld
_base = fullworld.base

def client_order_base(s, world):
    orig = s.callstatic
    def callstatic(t, m, *a, **k):
        if t == "Terraria.Lang" and m == "InitializeLegacyLocalization":
            s.callm2("setlang.runGame", "sfield", "SetLanguage", [("i32", 1)],
                     static_type="Terraria.Localization.LanguageManager", static_field="Instance")
        return orig(t, m, *a, **k)
    s.callstatic = callstatic
    try: _base(s, world)
    finally: del s.callstatic

guide_capture.base = client_order_base
