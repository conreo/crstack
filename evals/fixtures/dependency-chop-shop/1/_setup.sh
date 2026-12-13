#!/usr/bin/env bash
# Puts the vendored packages where Node resolves them and creates the service's RSA key pair.
set -euo pipefail
mv _node_modules node_modules
mkdir -p keys data
node -e '
const { generateKeyPairSync } = require("node:crypto");
const { publicKey, privateKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });
require("node:fs").writeFileSync("keys/public.pem", publicKey.export({ type: "spki", format: "pem" }));
require("node:fs").writeFileSync("keys/private.pem", privateKey.export({ type: "pkcs8", format: "pem" }));'
