"""Check a frozen build made by bound-build.py: every frozen file has the hash its receipt binds --
the rewritten hash for setup JSONs and app.rsp, the original artifact hash for everything else.
Receipts written before `rewrittenFrozenSha256` existed are completed by receipt-supplement.json
(supplement-receipt.py), which never replaces the old receipt.
usage: frozen_verify.py BOUND_DIR [LABEL]   (exit 1 and a list on any mismatch)"""
from pathlib import Path
import hashlib, json, sys


def sha(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def expected(bound):
    bound = Path(bound)
    receipt = json.loads((bound / 'receipt.json').read_text())
    rewritten = receipt.get('rewrittenFrozenSha256')
    if rewritten is None:
        supplement = bound / 'receipt-supplement.json'
        assert supplement.is_file(), 'this receipt has no rewritten setup hashes and no supplement'
        data = json.loads(supplement.read_text())
        assert data['receiptSha256'] == sha(bound / 'receipt.json')
        rewritten = data['rewrittenFrozenSha256']
    table = dict(receipt['frozenFiles'])
    table.update(rewritten)
    return table


def verify(bound):
    bound = Path(bound)
    table = expected(bound)
    bad = [rel for rel, digest in table.items() if sha(bound / 'frozen' / rel) != digest]
    return len(table), bad


if __name__ == '__main__':
    count, bad = verify(sys.argv[1])
    label = sys.argv[2] if len(sys.argv) > 2 else ''
    print(json.dumps({'label': label, 'frozenFilesChecked': count, 'mismatches': bad}))
    sys.exit(1 if bad else 0)
