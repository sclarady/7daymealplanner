#!/bin/sh
# Builds the Linux Mint / Ubuntu / Debian installer into the out folder.
set -e
cd "$(dirname "$0")/../.."
V=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' app/main.py)
R=$(mktemp -d); trap 'rm -rf "$R"' EXIT
A="$R/usr/share/seven-day-meals"
mkdir -p "$A" "$R/usr/bin" "$R/usr/share/applications" "$R/usr/share/icons/hicolor/256x256/apps" "$R/DEBIAN"
cp app/main.py app/core.py app/lines.py app/web.py app/online.py app/updates.py app/update_now.py app/meals.txt app/icon.png "$A/"
cp app/icon.png "$R/usr/share/icons/hicolor/256x256/apps/seven-day-meals.png"
printf '#!/bin/sh\nexec /usr/bin/python3 -B /usr/share/seven-day-meals/main.py "$@"\n' > "$R/usr/bin/seven-day-meals"
cat > "$R/usr/share/applications/seven-day-meals.desktop" <<D
[Desktop Entry]
Type=Application
Name=7 Day Meal Planner
Comment=Pick what you have and plan meals for the week
Exec=seven-day-meals
Icon=seven-day-meals
Terminal=false
Categories=Utility;
Keywords=meal;food;recipe;dinner;shopping;
StartupWMClass=seven-day-meals
D
cat > "$R/DEBIAN/control" <<D
Package: seven-day-meals
Version: $V
Architecture: all
Maintainer: Shawn M. Clarady <tuxsync@outlook.com>
Depends: python3 (>= 3.8), python3-pyqt5, ca-certificates
Recommends: pkexec | policykit-1
Section: utils
Priority: optional
Description: Plan breakfast, lunch and dinner for the week
 Pick the food you have, get meal ideas, fill in the week
 and print a shopping list.
D
find "$R" -type d -exec chmod 755 {} +; find "$R" -type f -exec chmod 644 {} +; chmod 755 "$R/usr/bin/seven-day-meals"
mkdir -p out
dpkg-deb --root-owner-group -Zxz --build "$R" "out/seven-day-meals_${V}_all.deb"
