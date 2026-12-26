#!/bin/sh
# Imports PriorSquad/Raw into the project. The log is in PriorSquad/Saved/Logs.
cd "$(dirname "$0")/.." && exec "${UE:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$PWD/PriorSquad/PriorSquad.uproject" -ExecutePythonScript="$PWD/tools/import.py" -unattended -nosplash -nopause -stdout -FullStdOutLogOutput "$@"
