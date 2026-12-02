#!/bin/bash
set -e

echo "=== Forcing Flux to Sync Latest Git Changes ==="
echo ""

NS=flux-system

# Discover the GitRepository backing this checkout by URL match (the repo
# object is named home-kubernetes, NOT flux-system), fallback to the known name
REMOTE="$(git remote get-url origin 2>/dev/null | sed 's#.*github.com[:/]##; s#\.git$##' | tr 'A-Z' 'a-z')"
REPO_NAME=$(kubectl -n "$NS" get gitrepositories -o json 2>/dev/null |
  jq -r --arg remote "$REMOTE" '.items[] | select((.spec.url | ascii_downcase) | test($remote)) | .metadata.name' | head -1)
REPO_NAME="${REPO_NAME:-home-kubernetes}"

echo "1. GitRepository: $REPO_NAME (origin: $REMOTE)"
CURRENT_REVISION=$(kubectl -n "$NS" get gitrepository "$REPO_NAME" -o jsonpath='{.status.artifact.revision}' 2>/dev/null || echo "unknown")
echo "   Flux is on: $CURRENT_REVISION"
echo ""

echo "2. Current Git HEAD:"
GIT_SHA=$(git rev-parse HEAD)
echo "   $GIT_SHA"
case "$CURRENT_REVISION" in
  *"$GIT_SHA"*) echo "   ✓ Flux is already on the latest commit" ;;
  *)            echo "   ⚠ Flux is behind - needs sync" ;;
esac
echo ""

echo "3. Forcing GitRepository reconciliation..."
kubectl -n "$NS" annotate gitrepository "$REPO_NAME" \
  reconcile.fluxcd.io/requestedAt="$(date +%s)" --overwrite

echo "   Waiting for git sync (up to 120s)..."
NEW_REVISION=""
for _ in $(seq 1 60); do
  NEW_REVISION=$(kubectl -n "$NS" get gitrepository "$REPO_NAME" -o jsonpath='{.status.artifact.revision}' 2>/dev/null || true)
  case "$NEW_REVISION" in *"$GIT_SHA"*) break ;; esac
  sleep 2
done
case "$NEW_REVISION" in
  *"$GIT_SHA"*) echo "   ✓ Flux is now on: $NEW_REVISION" ;;
  *)            echo "   ⚠ Flux did not reach $GIT_SHA (still: $NEW_REVISION) — check the GitRepository status" ;;
esac
echo ""

echo "4. Forcing all Kustomizations to reconcile..."
kubectl get kustomizations -A -o json |
  jq -r '.items[] | "\(.metadata.namespace) \(.metadata.name)"' |
  while read -r kns name; do
    kubectl -n "$kns" annotate kustomization "$name" \
      reconcile.fluxcd.io/requestedAt="$(date +%s)" --overwrite
  done

echo ""
echo "5. Waiting 30 seconds for reconciliation..."
sleep 30

echo ""
echo "6. Health snapshot (anything not ready):"
kubectl get kustomizations -A | awk 'NR==1 || $3 != "True"'
kubectl get helmrelease -A | awk 'NR==1 || $3 != "True"' || true

echo ""
echo "=== Reconciliation Complete ==="
echo ""
echo "Monitor ongoing reconciliation with:"
echo "  watch -n 5 'kubectl get helmrelease -A | grep -v Succeeded'"
echo ""
echo "Check for any failures:"
echo "  kubectl get helmrelease -A | awk 'NR==1 || \$3 != \"True\"'"
