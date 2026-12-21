#!/bin/bash
# Run from this directory with a fresh empty absolute path as the first argument.
set -euo pipefail
H="$PWD"
T="$1"
export npm_config_cache="$T/npm-cache" UV_CACHE_DIR="$T/uv-cache" UV_LINK_MODE=copy
mkdir -p "$T"/{deps,base/{db,env,tags/{web,api}},ref/{db,env,tags}}
git clone -q https://github.com/theskumar/python-dotenv.git "$T/envlib"
git clone -q https://github.com/typicode/lowdb.git "$T/db"
git clone -q https://github.com/gothinkster/react-redux-realworld-example-app.git "$T/web"
git clone -q https://github.com/gothinkster/django-realworld-example-app.git "$T/api"
git -C "$T/envlib" archive 751f8c148222e58aa173c83c4e5e6cfccb2cc124 | tar xf - -C "$T/base/env"
git -C "$T/envlib" archive f5485a61eefa5e686d6d5bdc7aa9ad6b104b1e92 | tar xf - -C "$T/ref/env"
git -C "$T/db" archive 5769a84ffd19abd5aa1a234c37fb183f87f0480e | tar xf - -C "$T/base/db"
git -C "$T/db" archive 8331e096f87217f3d265b5670d851df8f6a1f18c | tar xf - -C "$T/ref/db"
git -C "$T/db" show 49a059b:src/node.ts | grep DataFile >> "$T/ref/db/src/node.ts"
git -C "$T/web" archive ee72eba4056392c95a27bc48d385d3f54ba38a18 | tar xf - -C "$T/base/tags/web"
git -C "$T/api" archive 29c9d42831fa0cfc5a4aa7561f674396eacf20a2 | tar xf - -C "$T/base/tags/api"
cp db-package.json "$T/deps/package.json"
cp db-lock.json "$T/deps/package-lock.json"
(cd "$T/deps" && npm ci --ignore-scripts --no-audit --no-fund)
uv venv --python 3.12 "$T/py"
uv pip install --python "$T/py/bin/python" -r requirements.txt
for part in base ref; do
 cp run-tests.mjs "$T/$part/db/"
 cp -R "$T/deps/node_modules" "$T/$part/db/"
 cp -R "$T/py" "$T/$part/env/"
done
mkdir "$T/webdeps"
cp ../feed/package*.json "$T/webdeps/"
(cd "$T/webdeps" && npm ci --legacy-peer-deps --ignore-scripts --no-audit --no-fund)
cp -R "$T/webdeps/node_modules" "$T/base/tags/web/"
uv venv --python 3.9 "$T/base/tags/env"
uv pip install --python "$T/base/tags/env/bin/python" -r ../feed/requirements.txt
cp -R "$T/base/tags/." "$T/ref/tags/"
(cd "$T/ref/tags" && python3 "$H/tags-ref.py")
