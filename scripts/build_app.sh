#!/bin/zsh
# Đóng gói Meeting Notetaker.app + DMG (Apple Silicon). Chạy lại bao nhiêu lần cũng được.
#
#   ./scripts/build_app.sh                      # ký ad-hoc (chạy trên máy này / máy đồng nghiệp sau khi bỏ quarantine)
#   SIGN_IDENTITY="Developer ID Application: Tên (TEAMID)" ./scripts/build_app.sh
#   SIGN_IDENTITY="Developer ID Application: ..." NOTARY_PROFILE=notetaker ./scripts/build_app.sh   # + công chứng
#
# Cần: .venv (./run.sh tạo), Command Line Tools (swiftc), mạng ở lần đầu để tải PyInstaller, ffmpeg, deno
# (lưu đệm trong build/vendor). Kết quả: dist/Meeting Notetaker.app, dist/Meeting-Notetaker-<phiên bản>.dmg
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD

APP_NAME="Meeting Notetaker"
VERSION=${VERSION:-$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)}
# +57: lịch sử git được gộp thành 1 commit ở bản 0.2.0 (đã phát hành với số build 58)
BUILD_NO=${BUILD_NO:-$(( $(git rev-list --count HEAD 2>/dev/null || echo 1) + 57 ))}
SIGN_IDENTITY=${SIGN_IDENTITY:--}
NOTARY_PROFILE=${NOTARY_PROFILE:-}
INCLUDE_DENO=${INCLUDE_DENO:-1}   # deno: JS runtime cho yt-dlp (YouTube); 0 = bỏ, nhẹ hơn ~85 MB
ARCH=arm64

CLT=/Library/Developer/CommandLineTools
export DEVELOPER_DIR=${DEVELOPER_DIR:-$CLT}
export PATH="$CLT/usr/bin:$PATH"
SDK=$CLT/SDKs/MacOSX.sdk
PY=.venv/bin/python
BUILD=$ROOT/build
DIST=$ROOT/dist
VENDOR=$BUILD/vendor
APP=$DIST/$APP_NAME.app
DMG=$DIST/Meeting-Notetaker-$VERSION.dmg
ENT=$ROOT/scripts/entitlements.plist

step() { print -P "%F{cyan}==>%f $*"; }

[ -x $PY ] || { echo "Chưa có .venv — chạy ./run.sh một lần trước"; exit 1; }
mkdir -p $BUILD $DIST $VENDOR

# ------------------------------------------------------------ 1. công cụ & tệp nhị phân bên ngoài (lưu đệm)
step "Chuẩn bị PyInstaller, ffmpeg, ffprobe, deno"
$PY -c "import PyInstaller" 2>/dev/null || uv pip install -p $PY pyinstaller
fetch() {  # fetch <tên> <url zip>: bản dựng tĩnh, chỉ phụ thuộc thư viện hệ thống
  [ -x $VENDOR/$1 ] && return
  curl -fsSL -o $VENDOR/$1.zip "$2"
  unzip -o -q $VENDOR/$1.zip -d $VENDOR && rm $VENDOR/$1.zip
  chmod +x $VENDOR/$1
}
# ffmpeg/ffprobe arm64 tĩnh của Martin Riedl (https://ffmpeg.martin-riedl.de, GPL)
fetch ffmpeg https://ffmpeg.martin-riedl.de/redirect/latest/macos/arm64/release/ffmpeg.zip
fetch ffprobe https://ffmpeg.martin-riedl.de/redirect/latest/macos/arm64/release/ffprobe.zip
[ $INCLUDE_DENO = 1 ] && fetch deno https://github.com/denoland/deno/releases/latest/download/deno-aarch64-apple-darwin.zip

# ------------------------------------------------------------ 2. Swift: cửa sổ ứng dụng, trình ghi âm, OCR
step "Biên dịch Swift (launcher, mtrec, ocr)"
mkdir -p $BUILD/swift
swiftc_() { swiftc -O -sdk $SDK -target $ARCH-apple-macos15.0 -module-cache-path $BUILD/modcache "$@"; }
swiftc_ -o "$BUILD/swift/$APP_NAME" macos/Launcher.swift
swiftc_ -o $BUILD/swift/mtrec recorder/mtrec.swift
swiftc_ -o $BUILD/swift/ocr recorder/ocr.swift

step "Vẽ biểu tượng"
$PY macos/make_icon.py $BUILD/icon >/dev/null

# ------------------------------------------------------------ 3. Python + thư viện (PyInstaller)
step "Đóng gói Python (PyInstaller)"
export PYINSTALLER_CONFIG_DIR=$BUILD/pyi/cache   # bộ đệm trong build/, không ghi vào ~/Library
$PY -m PyInstaller --noconfirm --clean --log-level WARN \
  --distpath $BUILD/pyi/dist --workpath $BUILD/pyi/work macos/notetaker.spec

# ------------------------------------------------------------ 4. ráp bundle
step "Ráp $APP_NAME.app"
rm -rf "$APP"
ditto "$BUILD/pyi/dist/$APP_NAME.app" "$APP"
C="$APP/Contents"
sed -e "s/__VERSION__/$VERSION/" -e "s/__BUILD__/$BUILD_NO/" macos/Info.plist > "$C/Info.plist"
plutil -lint "$C/Info.plist" >/dev/null
rm -f "$C/Resources/"*.icns
cp $BUILD/icon/AppIcon.icns "$C/Resources/AppIcon.icns"
cp $BUILD/icon/MenuBarIcon*.png "$C/Resources/"
install -m 755 "$BUILD/swift/$APP_NAME" "$C/MacOS/$APP_NAME"
for b in mtrec ocr; do install -m 755 $BUILD/swift/$b "$C/MacOS/$b"; done
for b in ffmpeg ffprobe; do install -m 755 $VENDOR/$b "$C/MacOS/$b"; done
[ $INCLUDE_DENO = 1 ] && install -m 755 $VENDOR/deno "$C/MacOS/deno"
/usr/bin/xattr -cr "$APP"

# Tệp nhị phân đi kèm chỉ được liên kết tới thư viện hệ thống (không Homebrew)
for b in "$C/MacOS/"*; do
  bad=$(otool -L "$b" | tail -n +2 | awk '{print $1}' | grep -v -E '^(/usr/lib/|/System/|@rpath/|@executable_path/|@loader_path/)' || true)
  [ -z "$bad" ] || { echo "✗ $b liên kết thư viện ngoài:\n$bad"; exit 1; }
done

# ------------------------------------------------------------ 5. ký từ trong ra ngoài (hardened runtime)
step "Ký mã (danh tính: $SIGN_IDENTITY)"
SIGN=(codesign --force --options runtime --timestamp -s "$SIGN_IDENTITY")
[ "$SIGN_IDENTITY" = "-" ] && SIGN=(codesign --force --options runtime -s -)   # ad-hoc: không cần dấu thời gian
[ -n "${SIGN_KEYCHAIN:-}" ] && [ "$SIGN_IDENTITY" != "-" ] && SIGN+=(--keychain "$SIGN_KEYCHAIN")
sign() {
  local out i
  for i in 1 2 3 4; do
    out=$("${SIGN[@]}" "$@" 2>&1) && return 0
    if echo "$out" | grep -q "timestamp service"; then sleep $((i * 2)); continue; fi
    echo "$out"; return 1
  done
  echo "$out"; return 1
}
# thư viện (.so/.dylib), tệp Mach-O khác trong Frameworks, rồi Python.framework
find "$C/Frameworks" "$C/Resources" -type f \( -name "*.so" -o -name "*.dylib" \) -print0 | while IFS= read -r -d '' f; do sign "$f"; done
find "$C/Frameworks" -type f -perm -u+x ! -name "*.so" ! -name "*.dylib" -print0 | while IFS= read -r -d '' f; do
  if file -b "$f" | grep -q Mach-O; then sign "$f"; fi
done
for fw in "$C/Frameworks/"*.framework(N); do sign "$fw"; done
# tệp chạy được: cần entitlements (micro, JIT cho deno, thư viện Python)
for b in "$C/MacOS/"*; do
  [ "$(basename "$b")" = "$APP_NAME" ] && continue
  sign --entitlements $ENT "$b"
done
sign --entitlements $ENT "$APP"
codesign --verify --deep --strict "$APP"
echo "✓ chữ ký hợp lệ"

# ------------------------------------------------------------ 6. DMG
if [ "${SKIP_DMG:-0}" = 1 ]; then step "Bỏ qua DMG (SKIP_DMG=1)"; du -sh "$APP"; exit 0; fi
step "Tạo DMG"
STAGE=$BUILD/dmg
rm -rf $STAGE "$DMG" && mkdir -p $STAGE
ditto "$APP" "$STAGE/$APP_NAME.app"
ln -s /Applications $STAGE/Applications
hdiutil create -volname "$APP_NAME" -srcfolder $STAGE -fs HFS+ -format UDZO -imagekey zlib-level=9 -ov "$DMG" >/dev/null
rm -rf $STAGE
if [ "$SIGN_IDENTITY" != "-" ]; then
  DMG_SIGN=(codesign --force --timestamp -s "$SIGN_IDENTITY")
  [ -n "${SIGN_KEYCHAIN:-}" ] && DMG_SIGN+=(--keychain "$SIGN_KEYCHAIN")
  "${DMG_SIGN[@]}" "$DMG"
fi

# ------------------------------------------------------------ 7. công chứng (khi có NOTARY_PROFILE)
# Tạo hồ sơ một lần: xcrun notarytool store-credentials notetaker --apple-id <email> --team-id <TEAMID>
if [ -n "$NOTARY_PROFILE" ]; then
  step "Công chứng ($NOTARY_PROFILE)"
  xcrun notarytool submit "$DMG" --keychain-profile "$NOTARY_PROFILE" --wait
  xcrun stapler staple "$DMG"
  xcrun stapler staple "$APP"   # vé công chứng của DMG cũng áp dụng cho app bên trong
fi

step "Xong"
du -sh "$APP" "$DMG"
