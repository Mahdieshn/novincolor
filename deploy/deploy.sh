#!/usr/bin/env bash
set -euo pipefail

fail() {
  printf '%s\n' "$*" >&2
  exit 1
}

check_url() {
  local url=$1 status attempt curl_exit
  for attempt in {1..10}; do
    curl_exit=0
    status=$(curl --silent --show-error --output /dev/null --write-out '%{http_code}' \
      --connect-timeout 5 --max-time 15 --header 'Cache-Control: no-cache' "$url") ||
      curl_exit=$?
    if [[ $curl_exit == 0 && $status == 200 ]]; then
      return 0
    fi
    if [[ $attempt -lt 10 ]]; then
      sleep 2
    fi
  done
  fail "Expected HTTP 200 from $url, got ${status:-none} (curl exit $curl_exit)"
}

main() {
  [[ $# == 5 || $# == 6 ]] ||
    fail "Usage: deploy.sh CHECKOUT COMMIT BACKEND.service FRONTEND.service HTTPS_ORIGIN [NODE_BIN_DIR]"
  root=$1
  revision=$2
  backend_service=$3
  frontend_service=$4
  site_url=${5%/}
  node_bin_dir=${6:-}
  [[ $root == /* && $revision =~ ^[a-f0-9]{40}$ ]] || fail "Invalid checkout path or commit SHA"
  [[ $backend_service =~ ^[a-zA-Z0-9_.@-]+\.service$ && $backend_service != -* &&
     $frontend_service =~ ^[a-zA-Z0-9_.@-]+\.service$ && $frontend_service != -* &&
     $backend_service != "$frontend_service" ]] || fail "Set two distinct systemd service names"
  [[ $site_url =~ ^https://[a-zA-Z0-9.-]+(:[0-9]+)?$ ]] || fail "Set the public HTTPS origin"
  if [[ -n $node_bin_dir ]]; then
    [[ $node_bin_dir == /* && $node_bin_dir != *:* &&
       -x $node_bin_dir/node && -x $node_bin_dir/npm ]] ||
      fail "NODE_BIN_DIR must be an absolute path containing node and npm"
    export PATH="$node_bin_dir:$PATH"
  fi
  command -v node >/dev/null && command -v npm >/dev/null || fail "node and npm must be available to the deploy user"

  cd -- "$root"
  root=$(pwd -P)
  [[ $(git rev-parse --show-toplevel) == "$root" ]] || fail "Path must be the checkout root"
  exec 9>"$(git rev-parse --absolute-git-dir)/novincolor-deploy.lock"
  flock -n 9 || fail "A deployment is already running on the server"
  [[ $(git branch --show-current) == main ]] || fail "Server checkout must be on main"
  [[ -z $(git status --porcelain --untracked-files=no) ]] || fail "Server checkout has tracked changes"
  [[ -x backend/.venv/bin/python && -r backend/.env ]] || fail "Expected backend/.venv and backend/.env"
  sudo -n -l /usr/bin/systemctl restart "$backend_service" >/dev/null
  sudo -n -l /usr/bin/systemctl restart "$frontend_service" >/dev/null
  test "$(/usr/bin/systemctl show -p LoadState --value "$backend_service")" = loaded
  test "$(/usr/bin/systemctl show -p LoadState --value "$frontend_service")" = loaded

  git fetch --no-tags origin refs/heads/main
  [[ $(git rev-parse FETCH_HEAD) == "$revision" ]] || fail "Deploy the latest tested commit on main"
  git merge-base --is-ancestor HEAD "$revision" || fail "The server checkout cannot fast-forward"

  stage=$(mktemp -d "$root/frontend/.deploy.XXXXXXXX")
  keep_stage=false
  trap 'if [[ $keep_stage == true ]]; then
    printf "Previous Nuxt output, if present, is in %s/previous-output\n" "$stage" >&2
  else
    rm -rf -- "$stage"
  fi' EXIT
  git archive "$revision:frontend" | tar -xf - -C "$stage"
  (
    cd -- "$stage"
    npm ci --include=dev
    npm run build
    test -f .output/server/index.mjs
  )

  [[ $(git ls-remote --exit-code origin refs/heads/main) == "$revision"$'\t'refs/heads/main ]] ||
    fail "main advanced while building. Deploy the newer successful run."
  printf 'Deploying %s (previous checkout %s)\n' "$revision" "$(git rev-parse HEAD)"
  git merge --ff-only --no-overwrite-ignore "$revision"
  (
    cd backend
    .venv/bin/python -m pip install -r requirements-production.txt
    .venv/bin/python manage.py check
    .venv/bin/python manage.py shell -c \
      'from django.db import connection; assert connection.vendor == "postgresql", "Production requires PostgreSQL"; connection.ensure_connection()'
    .venv/bin/python manage.py migrate --noinput
    .venv/bin/python manage.py collectstatic --noinput
  )

  if [[ -e frontend/.output || -L frontend/.output ]]; then
    mv -T -- frontend/.output "$stage/previous-output"
    keep_stage=true
  fi
  if ! mv -T -- "$stage/.output" frontend/.output; then
    if [[ $keep_stage == true ]]; then
      mv -T -- "$stage/previous-output" frontend/.output
      keep_stage=false
    fi
    fail "Could not install Nuxt output"
  fi

  sudo -n /usr/bin/systemctl restart "$backend_service"
  sudo -n /usr/bin/systemctl restart "$frontend_service"
  /usr/bin/systemctl is-active --quiet "$backend_service"
  /usr/bin/systemctl is-active --quiet "$frontend_service"
  check_url "$site_url/api/health/"
  check_url "$site_url/api/provinces/"
  check_url "$site_url/"
  keep_stage=false
  printf 'Deployment healthy at %s\n' "$revision"
}

# Remote Bash reads this script from stdin. Keep child commands from reading it.
main "$@" </dev/null
