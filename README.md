# 7 Day Meal Planner

Pick the food you have, get meal ideas, and plan breakfast, lunch and dinner for the week. It makes the shopping list for you.

Runs on **Linux Mint** (and Ubuntu, Kubuntu and Debian) and **Windows 10 and 11**. It works without internet (only adding a recipe from the web and the check for a new version use it) and comes with 162 meal ideas, each with a simple recipe. Found a recipe online you want to keep? You can add it to the planner.

## What it does

- Finds ideas by main item: hamburger, chicken, turkey, steak or roast, pork, ham, bacon, sausage, fish, shrimp, eggs, beans or no meat.
- Shows what else each meal needs, and puts the ones you are closest to making at the top.
- Lets you pick 1 to 7 meals at a time, or picks them for you.
- Keeps your favorites, so you can add them to any week.
- Saves recipes from the web, or ones you write in yourself.
- Leaves out foods you don't like.
- Lets you add your own items, such as venison used like hamburger.
- Changes ingredient amounts to feed 1 to 20 people.
- Prints recipes, the week and the shopping list.
- Copies the shopping list, so you can send it to your phone.
- Backs up your plan, favorites and recipes to one file, and brings them back.

## Install

Get the newest version from the [7 Day Meal Planner website](https://sclarady.github.io/7daymealplanner/) or the [Releases page](https://github.com/sclarady/7daymealplanner/releases/latest).

### Linux

1. Download the file ending in `.deb` from the [Releases page](https://github.com/sclarady/7daymealplanner/releases/latest).
2. Double-click it and choose **Install**.
3. Open **7 Day Meal Planner** from the menu.

To remove it, right-click it in the Mint menu and choose **Uninstall**, or run `sudo apt remove seven-day-meals`.

### Windows

1. Download the file ending in `-Setup.exe` from the [Releases page](https://github.com/sclarady/7daymealplanner/releases/latest) and double-click it.
2. Windows may say **"Windows protected your PC."** This happens with new programs from small developers. Click **More info**, then **Run anyway**.
3. Open **7 Day Meal Planner** from the Start menu.

To remove it, open **Settings**, then **Apps**, and uninstall it there.

### Updating

The program asks GitHub once a day if there is a newer version and tells you if there is. On Linux, click **Update now** and it downloads the new version, checks it, asks for your password and installs it. Nothing is installed until you click it. On Windows, **Download** opens the page with the new installer. Nothing about you or your meals is sent. To check right away, or to turn this off, click **About** at the top right.

To update, install the newer version over the old one. Your plan stays.

## How to use it

1. **Set how many people you are feeding** at the top right.
2. **Pick what you have** on the left. Choose as many as you like.
3. **Choose Breakfast, Lunch or Dinner.**
4. **Click Pick** on the meals you want, up to 7. Or set a number next to **Choose for me** and click **Pick meals**.
5. **Click Add to my week.** Meals go on the next open days and never replace one that is already there.
6. **Open Shopping list** to see what to buy, check things off, or print it. To take it on your phone, click **Copy list** and paste it into a text message, email or notes app. Things you checked off are left out.

To plan just one meal, open **My week** and click an empty spot. Click a meal that is already there to see the recipe, change it or take it off.

### Favorites and your own recipes

- **Keep a meal:** click the heart on it. Click again to take it out.
- **Use a favorite:** open **Favorites** and click **Add to a day**, or **Pick** a few and click **Add to my week**.
- **Save a recipe from the web:** copy the link of the recipe page. In **Favorites**, click **Add from the web**, paste it and click **Get recipe**. Check it, then save it.
- **Write one in:** click **Write my own**. Put one ingredient on each line, such as `1 1/2 cups milk`.
- **Change or delete a recipe of yours:** open the recipe and use the buttons at the bottom.

Your recipes also show up in **Find meals** and go on the shopping list. Set **Feeds** to the number the recipe is written for so the amounts come out right.

Some sites do not let programs read their pages, and posts on Facebook or Pinterest often have no recipe in them. Allrecipes is one of the sites that turns programs away. When that happens, the program shows you how to copy the page yourself: click **Open the page**, press **Ctrl+A** and then **Ctrl+C** on it, come back and click **Use what I copied**. The program picks the recipe out for you to check. If that does not work either, click **Write it in myself**.

**Foods to leave out** is above the meal ideas. **Add your own item** is at the bottom of the list on the left.

### Back up and restore

Your plan saves by itself. To keep a spare copy, or to move to another computer:

- **Back up:** click **About** at the top right, then **Back up**, and choose where to save the file. It holds your plan, favorites, own recipes, own items and foods to leave out.
- **Restore:** click **About**, then **Restore**, and choose that file. It asks before it replaces anything, and it keeps a copy of what you had and tells you where.

A backup made on Windows works on Linux, and the other way around.

## Good to know

- The built-in recipes are written for 4 people. When you pick another number, the ingredient amounts change but the cooking steps do not. A note on the recipe reminds you.
- Leaving out a food goes by ingredient names only, and by the wording in your own recipes. **For an allergy, always check the labels too.** Worcestershire sauce, for example, often contains anchovies.
- Your plan is in `plan.json`, and your favorites and recipes are in `recipes.json`. Starting a new week never changes your recipes. To start fresh, close the program and delete `plan.json`. Both are in this folder:
  - Linux: `~/.local/share/seven-day-meals`
  - Windows: `%LOCALAPPDATA%\seven-day-meals`

## Add meals to the built-in list

The meals are in `app/meals.txt`. Copy one and change it:

```text
= Tacos | D | hamburger | 20
1 lb ground beef; 1 pkg taco seasoning; 8 corn tortilla; 1 cup cheddar cheese
Brown the beef until no pink is left. Drain.
Add the taco seasoning with the water the packet calls for and simmer 5 minutes.
Warm the tortillas and fill with beef and cheese.
```

- **First line:** name, when to eat it, main item, minutes. Use `B`, `L` and `D` for breakfast, lunch and dinner, such as `LD` for lunch or dinner.
- **Second line:** ingredients for 4 people, with `;` between them. Write amounts as decimals (`.5 cup milk`) and food you count as one (`8 egg`, not `8 eggs`).
- **The rest:** one step on each line.
- Leave a blank line between meals.

Main items are `hamburger`, `chicken`, `turkey`, `beef`, `pork`, `ham`, `bacon`, `sausage`, `fish`, `shrimp`, `eggs`, `beans` and `meatless`. Put a comma between two, such as `sausage, eggs`.

Use the same ingredient names as the other meals so the shopping list adds up. Then build a new installer, as shown below.

## For developers

It is written in Python 3 with PyQt5.

```sh
sudo apt install python3-pyqt5        # needed once (on Windows: pip install PyQt5==5.15.11 certifi)
python3 app/main.py                   # run without installing
python3 tests/test_core.py            # test the planning rules
python3 tests/test_recipes.py         # test reading recipes
python3 tests/test_updates.py         # test the check for a new version
python3 tests/test_update_now.py      # test Update now
python3 tests/test_online.py          # test connecting to web sites
python3 tests/test_ui.py              # click through the window
sh packaging/linux/build-deb.sh       # build the .deb into the out folder
```

The Windows installer is built on GitHub. Every push builds and tests both installers, which are then under **Artifacts** on that run in the **Actions** tab. Pushing a tag such as `v1.2.1` also puts them on the Releases page.

| Folder | What is in it |
| --- | --- |
| `app` | The program: `main.py` is the window, `core.py` is the planning, `lines.py` reads ingredient lines, `web.py` gets recipes from web pages, `online.py` checks that web sites are genuine, `meals.txt` is the meals |
| `packaging` | What builds the Linux and Windows installers |
| `tests` | Tests |

## Contact

Shawn M. Clarady, tuxsync@outlook.com

## Support

If this app helped you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/sclarady).
