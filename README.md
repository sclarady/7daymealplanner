# 7 Day Meal Planner

Pick the food you have, get meal ideas, and plan breakfast, lunch and dinner for the week. It makes the shopping list for you.

Made for Linux Mint. It works without internet and comes with 162 meal ideas, each with a simple recipe.

## What it does

- Finds ideas by main item: hamburger, chicken, turkey, steak or roast, pork, ham, bacon, sausage, fish, shrimp, eggs, beans or no meat.
- Shows what else each meal needs, and puts the ones you are closest to making at the top.
- Lets you pick 1 to 7 meals at a time, or picks them for you.
- Leaves out foods you don't like.
- Lets you add your own items, such as venison used like hamburger.
- Changes ingredient amounts to feed 1 to 20 people.
- Prints recipes, the week and the shopping list.

## Install

1. Download the file ending in `.deb`.
2. Double-click it and choose **Install**.
3. Open **7 Day Meal Planner** from the menu.

To update, install the newer `.deb` over the old one. Your plan stays.

To remove it, right-click it in the Mint menu and choose **Uninstall**, or run `sudo apt remove seven-day-meals`.

## How to use it

1. **Set how many people you are feeding** at the top right.
2. **Pick what you have** on the left. Choose as many as you like.
3. **Choose Breakfast, Lunch or Dinner.**
4. **Click Pick** on the meals you want, up to 7. Or set a number next to **Choose for me** and click **Pick meals**.
5. **Click Add to my week.** Meals go on the next open days and never replace one that is already there.
6. **Open Shopping list** to see what to buy, check things off, or print it.

To plan just one meal, open **My week** and click an empty spot. Click a meal that is already there to see the recipe, change it or take it off.

**Foods to leave out** is above the meal ideas. **Add your own item** is at the bottom of the list on the left.

## Good to know

- Recipes are written for 4 people. When you pick another number, the ingredient amounts change but the cooking steps do not. A note on the recipe reminds you.
- Leaving out a food goes by ingredient names only. **For an allergy, always check the labels too.** Worcestershire sauce, for example, often contains anchovies.
- Your plan saves by itself in `~/.local/share/seven-day-meals/plan.json`. Copy that file to back it up. To start fresh, close the program and delete it.

## Add meals to the built-in list

The meals are in `meals.txt`, in the source code. Copy one and change it:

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
sudo apt install python3-pyqt5   # needed once
python3 main.py                  # run without installing
python3 test_core.py             # run the tests
./build-deb.sh                   # build the .deb installer
```

| File | What it is |
| --- | --- |
| `main.py` | The window |
| `core.py` | Meal ideas, the week, amounts and the shopping list |
| `meals.txt` | The meals |
| `test_core.py` | Tests |
| `build-deb.sh` | Builds the installer |
| `icon.svg`, `icon.png` | The icon |

There is no Windows version yet.

## Contact

Shawn M. Clarady, tuxsync@outlook.com
# 7daymealplanner
