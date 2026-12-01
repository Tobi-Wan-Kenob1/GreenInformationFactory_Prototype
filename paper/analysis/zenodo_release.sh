#!/usr/bin/env bash
# Build the Zenodo results release from committed state only.
# Usage: paper/analysis/zenodo_release.sh OUT_DIR [STUDY_REF] [VERSION]
set -euo pipefail
OUT=${1:?output directory}
STUDY_REF=${2:-HEAD}
VERSION=${3:-results-v1}
TOOL1=8ff0b3537e5b9e1d938b2e90abc392811ac2c35e   # registered tool, named in both manifests
TOOL2=f7e1d26                                    # relevance recording (protocol B.7); includes B.5

cd "$(git rev-parse --show-toplevel)"
STUDY=$(git rev-parse "$STUDY_REF")
TOOL2=$(git rev-parse "$TOOL2")
mkdir -p "$OUT"
rm -f "$OUT"/*.zip "$OUT"/*.md "$OUT"/SHA256SUMS

git archive --format=zip --prefix=study/ -o "$OUT/study-${STUDY:0:7}.zip" "$STUDY" -- paper .github
for T in "$TOOL1" "$TOOL2"; do
  git archive --format=zip --prefix=tool/ -o "$OUT/tool-${T:0:7}.zip" "$T" -- . ':(exclude)notebooks'
done
git show "$STUDY:paper/PROTOCOL.md" > "$OUT/PROTOCOL.md"
git show "$STUDY:paper/PREREGISTRATION.md" > "$OUT/PREREGISTRATION.md"
git show "$STUDY:paper/ZENODO_RELEASE.md" \
  | sed -e "s/{VERSION}/$VERSION/g" -e "s/{STUDY_COMMIT}/$STUDY/g" -e "s/{STUDY_SHORT}/${STUDY:0:7}/g" \
        -e "s/{TOOL2_COMMIT}/$TOOL2/g" -e "s/{TOOL2_SHORT}/${TOOL2:0:7}/g" > "$OUT/README.md"
(cd "$OUT" && sha256sum README.md PROTOCOL.md PREREGISTRATION.md ./*.zip | sed 's# \./# #' > SHA256SUMS)
ls -l "$OUT"
