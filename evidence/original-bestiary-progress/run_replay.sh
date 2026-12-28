#!/bin/sh
cd "$(dirname "$0")/../.." && .lake/original-bestiary-progress/build/bin/bestiary-replay "$(cat .lake/original-bestiary-progress/FINAL-NATIVE.txt)" .lake/original-bestiary-progress/fixtures.json
