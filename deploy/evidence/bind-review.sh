#!/bin/bash
# Resolve the published ciphertext for this exact gate run before requesting approval.
set -euo pipefail

gate=${R001_GATE:?gate required}
run_id=${GITHUB_RUN_ID:?run ID required}
attempt=${GITHUB_RUN_ATTEMPT:?run attempt required}
output=${GITHUB_OUTPUT:?job output file required}
[[ "$gate" == G04 || "$gate" == G05 ]]
[[ "$run_id" =~ ^[1-9][0-9]*$ && "$attempt" =~ ^[1-9][0-9]*$ ]]

ref="refs/heads/r001-evidence/${gate,,}-$run_id-$attempt"
echo "Waiting for the sealed review at $ref"
for ((poll=0; poll<180; poll++)); do
    if listing=$(git ls-remote --exit-code --refs origin "$ref" 2>/dev/null); then
        read -r commit found_ref <<< "$listing"
        [[ "$commit" =~ ^[a-f0-9]{40}$ && "$found_ref" == "$ref" ]]
        [[ "$listing" == "$commit"$'\t'"$ref" ]]

        git fetch --no-tags --no-write-fetch-head origin "$commit"
        [[ $(git cat-file -t "$commit") == commit ]]
        blob=$(git rev-parse "$commit:review.tar.gpg")
        [[ "$blob" =~ ^[a-f0-9]{40}$ ]]
        [[ $(git ls-tree "$commit") == "100644 blob $blob"$'\t'"review.tar.gpg" ]]
        [[ $(git cat-file -s "$blob") -gt 0 ]]
        digest=$(git cat-file blob "$blob" | sha256sum | cut -d' ' -f1)
        [[ "$digest" =~ ^[a-f0-9]{64}$ ]]

        printf 'commit=%s\nsha256=%s\n' "$commit" "$digest" >> "$output"
        printf 'Bound review commit %s and ciphertext SHA-256 %s\n' "$commit" "$digest"
        exit 0
    fi
    sleep 30
done

echo "Exact sealed review did not become available within 90 minutes" >&2
exit 1
