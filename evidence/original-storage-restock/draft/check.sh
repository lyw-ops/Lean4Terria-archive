#!/bin/bash
# compiles the draft; every #guard is a vanilla fixture
set -e
cd "$(dirname "$0")"
lean StorageRestock.lean && echo "StorageRestock.lean: 8 vanilla fixtures OK"
