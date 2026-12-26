#!/bin/sh
# Builds the Mac app into unreal/build: build.sh [Shipping or Development]
cd "$(dirname "$0")/.." && "${UE:-/Users/Shared/Epic Games/UE_5.9}/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PWD/PriorSquad/PriorSquad.uproject" -platform=Mac -clientconfig="${1:-Shipping}" -build -cook -stage -pak -iostore -compressed -package -archive -archivedirectory="$PWD/build" -nop4 -utf8output -unattended -ubtargs=-NoHotReload || exit 1
A="build/Mac/Prior Squad Quest.app"; N="build/Mac/PriorSquad-Mac-${1:-Shipping}.app"; [ -d "$N" ] || N=build/Mac/PriorSquad.app
if [ -d "$A" ]; then rm -r "$A"; fi
mv "$N" "$A" && codesign -d --entitlements build/rights.plist --xml "$A" && codesign --force --deep --sign - --entitlements build/rights.plist "$A" && codesign --verify --deep "$A" && echo "Ready: $A"
