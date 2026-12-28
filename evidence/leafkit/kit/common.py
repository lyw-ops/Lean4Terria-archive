"""Shared helpers: paths, iCloud-safe hashing, write-once outputs, install/save integrity snapshots."""
import hashlib, json, os, stat, subprocess, time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent            # .lake/leafkit
REPO = KIT.parent.parent                                  # repo root
STEAM = Path.home() / "Library/Application Support/Steam"
INSTALL = STEAM / "steamapps/common/Terraria/Terraria.app"
RESOURCES = INSTALL / "Contents/Resources"
MACOS = INSTALL / "Contents/MacOS"
DOTNET = STEAM / "steamapps/common/tModLoader/dotnet"     # x86_64 only (Rosetta); used as compiler/patcher host
NETCORE = DOTNET / "shared/Microsoft.NETCore.App/8.0.0"
SAVES = [Path.home() / "Library/Application Support/Terraria", Path.home() / "Documents/My Games/Terraria"]
VANILLA_EXE_SHA = "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"   # Terraria.exe 1.4.5.8
GUARDED = ([RESOURCES / n for n in ("Terraria.exe", "TerrariaServer.exe", "FNA.dll", "mscorlib.dll", "System.dll", "System.Core.dll")]
           + [MACOS / n for n in ("Terraria", "Terraria.bin.osx")])
SF_DATALESS = 0x40000000
DATALESS_WAIT = int(os.environ.get("LEAFKIT_DATALESS_WAIT", "20"))   # seconds per brctl attempt


def is_dataless(p):
    try:
        return bool(os.lstat(p).st_flags & SF_DATALESS)
    except (FileNotFoundError, AttributeError):
        return False


def ensure_local(paths, timeout=None):
    timeout = DATALESS_WAIT if timeout is None else timeout
    """Materialise iCloud-evicted (dataless) files with `brctl download`, then confirm. Returns the paths that are
    still dataless after `timeout` (never hangs on a read)."""
    todo = [Path(p) for p in paths if is_dataless(p)]
    if not todo:
        return []
    for i in range(0, len(todo), 200):
        try:
            subprocess.run(["/usr/bin/brctl", "download", *map(str, todo[i:i + 200])], capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            pass
    end = time.time() + timeout
    while todo and time.time() < end:
        todo = [p for p in todo if is_dataless(p)]
        if todo:
            time.sleep(1)
    return todo


def ensure_tree_local(root, timeout=300):
    root = Path(root)
    found = subprocess.run(["/usr/bin/find", str(root), "-flags", "+dataless"], capture_output=True, text=True).stdout.split()
    return ensure_local(found, timeout) if found else []


class Dataless(RuntimeError):
    pass


def sha(p):
    p = Path(p)
    if ensure_local([p]):
        raise Dataless(f"iCloud dataless, brctl download did not materialise it: {p}")
    if not stat.S_ISREG(p.stat().st_mode):
        raise RuntimeError(f"not a regular file: {p}")
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


LAKE = KIT.parent                                         # real directory behind `.lake` (realpath)
LAKE_ALIASES = (".lake/", ".lake.nosync/", ".lake 2/")
# Where the repo used to live (iCloud Documents) before it moved to ~/Lean4Terria on 2026-11-20. Manifests written
# earlier spell absolute paths with these prefixes; they are mapped to REPO (never followed through the old symlink).
OLD_REPOS = tuple(dict.fromkeys(x for x in [str(Path.home() / "Documents/ChatGPT/Lean4Terria"),
                                            *os.environ.get("LEAFKIT_OLD_REPOS", "").split(":")] if x and x != str(REPO)))


def remap(s):
    """Map any spelling of the lake dir to the real one: `.lake/x`, `.lake.nosync/x`, `.lake 2/x` (relative) and
    absolute `<repo>/.lake/x` written before `.lake` became a symlink / was renamed by iCloud."""
    s = str(s)
    for old in OLD_REPOS:
        if s == old or s.startswith(old + "/"):
            s = str(REPO) + s[len(old):]
            break
    for a in LAKE_ALIASES:
        if s.startswith(a):
            return str(LAKE / s[len(a):])
        mark = str(REPO) + "/" + a
        if s.startswith(mark):
            return str(LAKE / s[len(mark):])
    return s


# ---- frozen-build setup JSONs (`<stem>.setup.json`, key importArts: lists of import artifact paths) -----------------------
# A frozen build (e.g. forest-desktop-integration/*/bound-build.py) copies the .olean/.ilean/setup of every linked module into
# <build>/frozen/. If a setup still names the repository's former path (OLD_REPOS, an alias that now resolves to the LIVE
# repo) or the live `.lake/build`, a compile that uses it imports the live, changing oleans instead of the frozen ones.
def setup_import_arts(data):
    """All import artifact paths in a parsed setup JSON (importArts: {module: [[path, ...], ...]})."""
    out = []
    for arts in (data.get("importArts") or {}).values():
        for group in arts:
            out.extend(group if isinstance(group, list) else [group])
    return [str(a) for a in out]


def frozen_dir_of(setup):
    """Nearest ancestor directory called `frozen` of a setup file, or None."""
    for q in Path(setup).resolve().parents:
        if q.name == "frozen":
            return q
    return None


def live_build_dirs():
    """The shared, changing Lake build: every import artifact below it is live."""
    return tuple(dict.fromkeys(Path(x).resolve() for x in (LAKE / "build", REPO / ".lake/build")))


def check_setup(setup, frozen=None):
    """Problems of one setup JSON: [(kind, artifact)], empty = acceptable. Old repository aliases (OLD_REPOS) are resolved to
    real paths first (`remap`: they now point into the live repo). Then:
      - with a frozen directory (default: the setup's nearest ancestor called `frozen`): every artifact must be a file below
        it, else old-alias (spelled with a former repo path) / live (resolves into the shared build) / outside-frozen / missing;
      - without one (per-control build dirs, leaf-local import-artifacts/ copies): no artifact may resolve into the shared
        live build (old-alias / live)."""
    setup = Path(setup)
    frozen = Path(frozen).resolve() if frozen else frozen_dir_of(setup)
    live = live_build_dirs()
    bad = []
    for art in setup_import_arts(json.loads(setup.read_text())):
        real = Path(remap(art)).resolve()
        is_live = any(real.is_relative_to(d) for d in live)
        spelled_old = any(art == o or art.startswith(o + "/") for o in OLD_REPOS)
        if frozen is not None and not real.is_relative_to(frozen):
            bad.append(("old-alias" if spelled_old and is_live else "live" if is_live else "outside-frozen", art))
        elif frozen is not None and not real.is_file():
            bad.append(("missing", art))
        elif frozen is None and is_live:
            bad.append(("old-alias" if spelled_old else "live", art))
    return bad


def leaf_setup_problems(leaf, limit=5):
    """Scan a leaf directory for *.setup.json files. -> (files scanned, files with problems, examples [(file, kind, artifact)])."""
    scanned = badn = 0; ex = []
    for dp, dn, fn in os.walk(leaf):
        dn[:] = [d for d in dn if d not in (".git", "gc")]
        for f in fn:
            if not f.endswith(".setup.json"):
                continue
            p = Path(dp) / f; scanned += 1
            try:
                bad = check_setup(p)
            except (OSError, ValueError) as e:
                bad = [("unreadable", str(e))]
            if bad:
                badn += 1
                if len(ex) < limit:
                    ex.append((rel(p), *bad[0]))
    return scanned, badn, ex


def require_frozen_setups(leaf, what):
    """Refuse (SystemExit) to run `what` for a leaf whose setup JSONs import anything outside their frozen directory."""
    scanned, badn, ex = leaf_setup_problems(leaf)
    if badn:
        raise SystemExit(f"{what}: {badn}/{scanned} setup JSON(s) of {rel(leaf)} import artifacts outside their frozen directory "
                         f"(a rebuild would compile against the LIVE oleans), e.g. {ex[:3]}; re-freeze with the corrected bound-build.py")
    return scanned


def rel(p):
    """Canonical manifest string: repo-relative, with the lake dir always spelled `.lake/` (realpath first)."""
    p = Path(remap(p)).resolve()
    if p.is_relative_to(LAKE):
        return ".lake/" + str(p.relative_to(LAKE))
    return str(p.relative_to(REPO)) if p.is_relative_to(REPO) else str(p)


def resolve(s, base=None):
    s = remap(s); p = Path(s)
    if p.is_absolute():
        return p
    if base is not None and (Path(base) / p).exists():
        return Path(base) / p
    return REPO / p


def lake_warnings():
    """Explain the current `.lake` situation (symlink / missing / iCloud-renamed) once per CLI run."""
    out, link = [], REPO / ".lake"
    if not link.exists() and not link.is_symlink():
        others = [p.name for p in REPO.iterdir() if p.name.startswith(".lake") and p.name != LAKE.name]
        out.append(f"`.lake` is missing (real dir {LAKE.name}; other entries {others}); leafkit maps `.lake/...` paths itself, "
                   "but Lake and old leaf scripts using `.lake/` will fail until the link is restored (the user's call).")
    elif link.is_symlink():
        out.append(f"`.lake` is a symlink to {os.readlink(link)}; old leaf safeio.py `checked()` refuses aliased paths: "
                   f"run old scripts via the real path {LAKE}.")
    return out


DISK_STATUS = LAKE / "root-brain/DISK-STATUS"


def disk_status():
    """(level, freeGiB, why). Level from root-brain/DISK-STATUS (`LEVEL date time freeGiB=N`), made worse (never
    better) by a live statvfs: CRITICAL < 5 GiB, LOW < 20 GiB."""
    st = os.statvfs(LAKE); free = st.f_bavail * st.f_frsize / 2**30
    live = "CRITICAL" if free < 5 else "LOW" if free < 20 else "OK"
    rank = {"OK": 0, "LOW": 1, "CRITICAL": 2}
    level, why = live, f"live free {free:.1f} GiB"
    try:
        words = DISK_STATUS.read_text().split()
        if words and words[0] in rank and rank[words[0]] > rank[level]:
            level, why = words[0], f"{DISK_STATUS.name}: {' '.join(words)}; live free {free:.1f} GiB"
        elif words:
            why = f"{DISK_STATUS.name}: {' '.join(words)}; live free {free:.1f} GiB"
    except OSError:
        why += f" ({rel(DISK_STATUS)} unreadable)"
    return level, round(free, 1), why


def disk_gate(what):
    """Refuse to start a write-heavy step on CRITICAL, warn on LOW."""
    import sys
    level, free, why = disk_status()
    if level == "CRITICAL":
        raise SystemExit(f"leafkit {what}: disk CRITICAL ({why}); refusing to start. Free space first (e.g. `leafkit gc`).")
    if level == "LOW":
        print(f"leafkit {what}: WARNING disk LOW ({why})", file=sys.stderr)
    return level


def open_corpus(p):
    """Text lines of a corpus, plain or .gz (gzip, read in-process; drivers stream it via /usr/bin/gzip -dc)."""
    import gzip
    p = Path(p)
    return gzip.open(p, "rt") if p.name.endswith(".gz") else p.open()


def gzip_file(src, level=9):
    """src -> src.gz with `gzip -n` (no name/mtime: same bytes every time); decompressed sha256 must equal src's.
    Returns (gz_path, plain_sha, gz_sha). The plain file is removed only after the check."""
    import gzip, shutil as _sh
    src = Path(src); dst = src.with_name(src.name + ".gz"); tmp = dst.with_name(dst.name + ".tmp")
    plain = sha(src)
    with open(tmp, "wb") as f:
        subprocess.run(["/usr/bin/gzip", "-n", f"-{level}", "-c", str(src)], stdout=f, check=True)
    h = hashlib.sha256()
    with gzip.open(tmp, "rb") as g:
        for b in iter(lambda: g.read(1 << 20), b""):
            h.update(b)
    if h.hexdigest() != plain:
        tmp.unlink(); raise RuntimeError(f"gzip readback differs: {src}")
    os.replace(tmp, dst); src.unlink()
    return dst, plain, sha(dst)
def write_once(path, data):
    path = Path(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode())
    return path


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
    return path


def clone(src, dst):
    """Private physical copy: APFS clone (`cp -c -p`), distinct inode, sha256 equal before and after."""
    src, dst = Path(src), Path(dst)
    if dst.exists():
        raise RuntimeError(f"refusing to overwrite {dst}")
    before = sha(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["/bin/cp", "-c", "-p", str(src), str(dst)], check=True)
    if os.stat(dst).st_ino == os.stat(src).st_ino:
        raise RuntimeError(f"clone aliases its source: {dst}")
    after_src, after_dst = sha(src), sha(dst)
    if not (before == after_src == after_dst):
        raise RuntimeError(f"clone hash mismatch: {src} -> {dst}")
    return before


def save_tree_hash():
    out = {}
    for base in SAVES:
        if not base.exists():
            out[str(base)] = "absent"; continue
        h = hashlib.sha256()
        for p in sorted(base.rglob("*")):
            if p.relative_to(base).parts[:1] == ("tModLoader",) or not p.is_file() or p.is_symlink():
                continue
            st = p.stat()   # size+mtime: real saves may be iCloud-backed too; never force a download of them
            h.update(f"{p.relative_to(base)}\0{st.st_size}\0{st.st_mtime_ns}\n".encode())
        out[str(base)] = h.hexdigest()
    return out


def snapshot():
    return {"installed": {str(p): sha(p) for p in GUARDED if p.exists()}, "saves": save_tree_hash()}


def lean_prefix():
    tc = (REPO / "lean-toolchain").read_text().strip()          # leanprover/lean4:v4.35.0
    return Path.home() / ".elan/toolchains" / tc.replace("/", "--").replace(":", "---")


def load_leaf(leaf):
    leaf = Path(remap(leaf)).resolve()
    spec = json.loads((leaf / "leaf.json").read_text())
    return leaf, spec


def run_replay(exe, args, cwd=None, timeout=3600):
    """Run a replay executable with an isolated empty HOME. Returns dict(rc, out, err, summary, first)."""
    import tempfile
    exe = Path(exe)
    missing = ensure_local([exe, *[a for a in map(Path, args) if a.is_absolute() and a.exists()]])
    if missing:
        raise Dataless(f"dataless inputs: {missing}")
    with tempfile.TemporaryDirectory(prefix="leafkit-home-") as home:
        p = subprocess.run([str(exe), *map(str, args)], cwd=cwd or REPO, capture_output=True, text=True, timeout=timeout,
                           env={"PATH": "/usr/bin:/bin", "HOME": home, "TMPDIR": home, "LANG": "en_US.UTF-8"}, stdin=subprocess.DEVNULL)
    lines = [l for l in p.stdout.splitlines() if l.strip()]
    err = [l for l in (p.stderr + "\n" + p.stdout).splitlines() if l.strip()]
    first = next((l for l in err if any(k in l for k in ("FIRST", "MISMATCH", "mismatch", "uncaught exception", "Lean", "differ"))), err[-1] if err else "")
    return {"rc": p.returncode, "stdout": p.stdout, "stderr": p.stderr, "summary": lines[-1] if lines else "",
            "first": "" if p.returncode == 0 else first[:400]}


def latest_capture(leaf, name, arch):
    runs = sorted(d for d in (Path(leaf) / "captures").glob(f"{name}-{arch}-*") if (d / "capture.json").exists()
                  and json.loads((d / "capture.json").read_text()).get("corpusSha256"))
    if not runs:
        raise SystemExit(f"no successful capture {name}-{arch}")
    return runs[-1]


def replay_args(leaf, spec, entry):
    """Expand `{corpus:NAME-ARCH}` / `{capture:NAME-ARCH}` / `{leaf}` placeholders (pins in spec['pins'] win)."""
    pins = spec.get("pins", {})
    out = []
    for a in entry["args"]:
        for kind in ("corpus", "capture"):
            tag = "{" + kind + ":"
            if a.startswith(tag):
                key = a[len(tag):a.index("}")]
                d = Path(leaf) / pins[key] if key in pins else latest_capture(leaf, *key.rsplit("-", 1))
                gz = d / "corpus.ndjson.gz"
                a = str(gz if gz.exists() else d / "corpus.ndjson") if kind == "corpus" else str(d) + a[a.index("}") + 1:]
        out.append(a.replace("{leaf}", str(leaf)))
    return out


def private_size(path):
    """APFS: bytes only this file owns (getattrlist ATTR_CMNEXT_PRIVATESIZE). A clone (`cp -c`) shares its blocks, so
    deleting it frees ~0 even though du/st_size count it fully. None if the volume cannot say."""
    import ctypes, struct
    global _LIBC
    try:
        _LIBC
    except NameError:
        _LIBC = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    al = struct.pack("HHIIIII", 5, 0, 0x80000000, 0, 0, 0, 0x00000008)   # RETURNED_ATTRS; forkattr CMNEXT_PRIVATESIZE
    buf = ctypes.create_string_buffer(64)
    if _LIBC.getattrlist(str(path).encode(), al, buf, 64, 0x20 | 0x1) != 0:   # FSOPT_ATTR_CMN_EXTENDED | NOFOLLOW
        return None
    if not struct.unpack_from("5I", buf, 4)[4] & 8:
        return None
    return struct.unpack_from("q", buf, 24)[0]
