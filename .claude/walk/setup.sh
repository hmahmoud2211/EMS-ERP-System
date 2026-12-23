#!/bin/zsh
# Copies the repository's app to WORK/app with the walk-through's driver in it, pointed at the gate
# server's API (port 8010). The repository's own app is never changed.
#   .claude/walk/setup.sh          then: cd ~/.cache/ems-erp-gate/app && npx expo start --port 8082
#   RTL=1 .claude/walk/setup.sh    for the Arabic passes; restart Metro afterwards.
set -euo pipefail
KIT=${0:A:h}
REPO=${KIT:h:h}
WORK=${EMS_GATE_HOME:-$HOME/.cache/ems-erp-gate}
APP=$WORK/app
mkdir -p "$APP"
[ -d "$APP/node_modules" ] || cp -cR "$REPO/mobile/node_modules" "$APP/node_modules"
rsync -a --delete --exclude node_modules --exclude .expo --exclude ios --exclude android \
  --exclude .env --exclude src/devAutopilot.tsx "$REPO/mobile/" "$APP/"
cd "$APP"
echo "EXPO_PUBLIC_API_URL=http://127.0.0.1:${GATE_PORT:-8010}/api/v1" > .env
cp "$KIT/driver/devAutopilot.tsx" src/devAutopilot.tsx
python3 - <<'PY'
import pathlib
p = pathlib.Path('app/_layout.tsx'); s = p.read_text()
s = s.replace("import { AppStack } from '@/navigation/AppStack';",
              "import { DevAutopilot } from '@/devAutopilot';\nimport { AppStack } from '@/navigation/AppStack';")
s = s.replace("      <AppStack />\n", "      <AppStack />\n      <DevAutopilot />\n")
assert 'DevAutopilot' in s, 'app/_layout.tsx changed: update setup.sh'
p.write_text(s)
p = pathlib.Path('src/utils/pickFiles.ts'); s = p.read_text()
s = s.replace("import { getDocumentAsync } from 'expo-document-picker';\n",
              "import { pickOrAsk } from '@/devAutopilot';\n").replace("await getDocumentAsync(", "await pickOrAsk(")
assert 'pickOrAsk' in s, 'src/utils/pickFiles.ts changed: update setup.sh'
p.write_text(s)
PY
# Expo Go takes the direction from the manifest at each start, whatever the app asked I18nManager
# for, so the Arabic pictures need it there.
if [ -n "${RTL:-}" ]; then python3 - <<'PY'
import json, pathlib
p = pathlib.Path('app.json'); d = json.loads(p.read_text())
for plugin in d['expo']['plugins']:
    if isinstance(plugin, list) and plugin[0] == 'expo-localization': plugin[1]['forcesRTL'] = True
d['expo'].setdefault('extra', {})['forcesRTL'] = True
p.write_text(json.dumps(d, indent=2))
PY
fi
echo "app ready in $APP"
