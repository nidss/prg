#!/bin/sh
# Builds the web version into unreal/build/web-Shipping or web-Development: web.sh [Shipping or Development]
# Needs the Wasm platform of Unreal 5.9 (Epic Games Launcher) and emsdk 6.0.10, in ~/emsdk-6.0.10 or where WASM_EMSDK_ROOT says.
export WASM_EMSDK_ROOT="${WASM_EMSDK_ROOT:-$HOME/emsdk-6.0.10}"; unset EMSDK
export EMSDK_PYTHON="${EMSDK_PYTHON:-$(ls -d "$WASM_EMSDK_ROOT"/python/*/bin/python3 | head -1)}"
C="${1:-Shipping}"
cd "$(dirname "$0")/.." && "${UE:-/Users/Shared/Epic Games/UE_5.9}/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PWD/PriorSquad/PriorSquad.uproject" -platform=Wasm -clientconfig="$C" -build -cook -stage -pak -iostore -package -archive -archivedirectory="$PWD/build/web-$C" -nop4 -utf8output -unattended -ubtargs=-NoHotReload
