# Mickey and friends

`mickey_and_friends.tsv` describes friendships and rivalries between 11 characters from the Mickey Mouse universe. It is an illustrative example, not research data.

- **Made by:** Elena Candellone (2024), by hand, based on the Disney characters.
- **Format:** tab-separated text (UTF-8). The first row and the first column hold the character names.
- **Values:** 1 = friends, -1 = rivals, 0 = no relation. The matrix is symmetric, so each relation appears twice (42 relations in total).
- **Licence:** the table is released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). This does not cover the characters and their names, which belong to Disney. This project is not affiliated with Disney.

Load it with `signet_viz.load_mickey()`.
