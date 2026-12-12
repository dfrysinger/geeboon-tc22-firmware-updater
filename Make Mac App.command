#!/bin/zsh
# Builds "Unofficial TC22 Firmware Tool.app" on this Mac, pointing at this project folder.
#
# The app is compiled here rather than downloaded, so Gatekeeper doesn't block it
# and no Apple Developer signing is needed. It runs the editor from this folder,
# so updating the project (git pull) doesn't change the app, and the Full Disk
# Access you grant it stays in place. Rebuild it only if you move the folder.
#
# Needs Apple's Command Line Tools (the launcher's Python needs them too):
#   xcode-select --install
set -e
cd "${0:A:h}"
project="$PWD"
app="$project/Unofficial TC22 Firmware Tool.app"

if ! xcrun --find swiftc >/dev/null 2>&1; then
  echo "Apple's Command Line Tools are needed. Run: xcode-select --install"
  exit 1
fi

echo "Building Unofficial TC22 Firmware Tool.app…"
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp icons/tc22-firmware-tool.icns "$app/Contents/Resources/"
xcrun swiftc -O -swift-version 5 -target "$(uname -m)-apple-macos12.0" -o "$app/Contents/MacOS/TC22FirmwareTool" macos/TC22FirmwareTool.swift

plist="$app/Contents/Info.plist"
plutil -create xml1 "$plist"
plutil -insert CFBundleExecutable -string TC22FirmwareTool "$plist"
plutil -insert CFBundleIdentifier -string io.github.dfrysinger.tc22-firmware-tool "$plist"
plutil -insert CFBundleName -string "Unofficial TC22 Firmware Tool" "$plist"
plutil -insert CFBundleIconFile -string tc22-firmware-tool "$plist"
plutil -insert CFBundlePackageType -string APPL "$plist"
plutil -insert CFBundleShortVersionString -string 1.0 "$plist"
plutil -insert CFBundleVersion -string 1 "$plist"
plutil -insert CFBundleInfoDictionaryVersion -string 6.0 "$plist"
plutil -insert CFBundleSupportedPlatforms -json '["MacOSX"]' "$plist"
plutil -insert LSMinimumSystemVersion -string 12.0 "$plist"
plutil -insert NSHighResolutionCapable -bool true "$plist"
plutil -insert NSAppTransportSecurity -json '{"NSAllowsLocalNetworking": true}' "$plist"
plutil -insert TC22ProjectDir -string "$project" "$plist"

codesign --force --sign - "$app"

echo "Built: $app"
echo
echo "Next:"
echo "  1. Open System Settings → Privacy & Security → Full Disk Access."
echo "  2. Click +, choose \"Unofficial TC22 Firmware Tool\" in this folder, and turn it on."
echo "  3. Open the app."
open -R "$app"
