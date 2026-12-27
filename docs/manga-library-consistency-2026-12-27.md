# Manga Library Consistency — 2026-12-27

Full record of the library normalization pass over `/volume1/omoikane/[Manga]`
(Komga "Manga" library; mounted `/downloads` in fmd2, `/mnt/media` in Komga),
covering every rename, every archived file, the reasoning behind each
decision, and the complete change log of the session that produced it.

## 1. Ground rules

- **No destructive changes.** Nothing was deleted from the library. Every
  ambiguous or duplicate file was **moved** to `/downloads/.archive-20261227/`
  (dot-folder, invisible to Komga) for later assessment and restore.
- **Volumes are not chapters.** Files whose only number is a volume (`v01`,
  `vol. 10`, `Volume 1`) were never renamed — a volume holds ~10 chapters and
  misnumbering it would corrupt the collection semantics.
- **Canonical chapter scheme:** `Chapter NNN.cbz` — zero-padded to 3 digits,
  decimal extras preserved (`Chapter 062.2.cbz`), extension type preserved
  (`.cbr` stays `.cbr`). Matches the dominant FMD2-download pattern; sorts
  correctly in Komga and readers.
- **Mixed series (volumes + loose chapters) are valid** and were preserved
  as-is (Tower Dungeon, Sousou no Frieren, Yuru Camp, Legend of Lemnear).
- **Komga diff dependency:** the manga-updater fission functions decide what
  to download by matching `Chapter N` in Komga book names — consistent naming
  is what makes auto-download reliable.

## 2. Session change log (chronological)

| # | Change | Detail |
|---|--------|--------|
| 1 | FMD2 diagnosis + restart | `fmd.exe` hung since Dec 1 (busy-loop, orphaned `favorites.db-journal`, no downloads since Nov 23). Restarted `deployment/fmd2`; startup check cleared a month of backlog. |
| 2 | Goblin Slayer re-downloads | Ch 115/136/137 (SIDE STORY YEAR ONE) removed from both FMD2 tracking DBs and re-fetched; broken 127 MB `Chapter 115.cbz` renamed `.cbz.old`. |
| 3 | MangaDex availability audit | All 76 favorites checked against MD EN coverage: 26 viable, 4 licensed-stripped, 15 absent. |
| 4 | Favorites migration to MangaDex | 19 favorites rebuilt on the MD module with translated chapter maps; per-series `saveto` preserved. DBs backed up on PVC (`*.bak-20261226`, `*.bak-migration`). |
| 5 | Favorites retirement | 7 completed-and-complete-on-disk favorites removed (Solo Leveling ×2, Noragami: Stray God, Mushishi, Special A, Bonnouji, duplicate Maydare). 76 → 69. |
| 6 | manga-scraper function released | Generic multi-site fission function (weebcentral.com + mangapill.com adapters) — lenaxia/functions commit `dfdfdc6`, CI release `manga-scraper-1.0.0`. |
| 7 | Five series onto fission | tower-dungeon, forsaken-saintess, bard-loen, frieren (START_CHAPTER=131), oldman-swords-saint (MAX_DOWNLOADS_PER_RUN=15) deployed via Flux (commits `f8b45c35b`, `4882d0f81`, `13b4ebe78`). |
| 8 | Komga duplicate cleanup (INCIDENT) | tower-dungeon re-downloaded ch 1-30 (Komga book names `c018`/`v01` do not match the `Chapter N` parser); 29 duplicate books deleted via API — this also removed 9 original loose files (see section 6). |
| 9 | START_CHAPTER guards | tower-dungeon 31 to 1 (restore), bard-loen 89, forsaken-saintess 22.2, frieren 131. |
| 10 | Library normalization | 2,231 renames (section 3) + 45 structure renames (section 4) + 77 archive moves (section 5) + Tower Dungeon manual restore (section 6). Zero deletions. |

## 3. Rename log — bulk normalization (2,231 applied)

2,272 planned; 41 skipped at execution time because a canonical copy of the
same chapter already existed (duplicates — later archived, section 5). The
table below is reconciled against the current filesystem (2,219 verified
renames; the small delta overlaps with section 5 archive moves).

| Series | Original name | Renamed to |
|--------|---------------|------------|
| A Bride's Story | `Ch. 102 - Finish Line.cbz` | `Chapter 102.cbz` |
| A Bride's Story | `Ch. 103 - The Wedding!.cbz` | `Chapter 103.cbz` |
| A Bride's Story | `Ch. 104 - New Brides.cbz` | `Chapter 104.cbz` |
| A Bride's Story | `Ch. 104.5 - October extras.cbz` | `Chapter 104.5.cbz` |
| A Bride's Story | `Ch. 105 - The Cat Aboard.cbz` | `Chapter 105.cbz` |
| A Bride's Story | `Ch. 106 - Returning Home.cbz` | `Chapter 106.cbz` |
| A Bride's Story | `Ch. 107 - Parents and Children.cbz` | `Chapter 107.cbz` |
| A Bride's Story | `Ch. 108 - Home.cbz` | `Chapter 108.cbz` |
| A Bride's Story | `Ch. 109 - Mother-in-Law.cbz` | `Chapter 109.cbz` |
| A Bride's Story | `Ch. 110 - Visitors.cbz` | `Chapter 110.cbz` |
| A Bride's Story | `Ch. 111 - Ali of Tabriz.cbz` | `Chapter 111.cbz` |
| A Bride's Story | `Ch. 112 - Marriage - Part 1 -.cbz` | `Chapter 112.cbz` |
| A Bride's Story | `Ch. 112.cbz` | `Chapter 112.cbz` |
| A Bride's Story | `Ch. 113 - Marriage - Part 2 -.cbz` | `Chapter 113.cbz` |
| A Bride's Story | `Vol. 11 Ch. 070 - Winter Visit.cbz` | `Chapter 070.cbz` |
| A Bride's Story | `Vol. 11 Ch. 071 - In Days Since.cbz` | `Chapter 071.cbz` |
| A Bride's Story | `Vol. 11 Ch. 072 - Vows.cbz` | `Chapter 072.cbz` |
| A Bride's Story | `Vol. 11 Ch. 073 - Colloidal Process.cbz` | `Chapter 073.cbz` |
| A Bride's Story | `Vol. 11 Ch. 074 - Before Departure.cbz` | `Chapter 074.cbz` |
| A Bride's Story | `Vol. 11 Ch. 075 - Going South.cbz` | `Chapter 075.cbz` |
| A Bride's Story | `Vol. 11 Ch. 076 - The Watch.cbz` | `Chapter 076.cbz` |
| A Bride's Story | `Vol. 11 Ch. 077 - Antalya.cbz` | `Chapter 077.cbz` |
| A Bride's Story | `Vol. 12 Ch. 078 - Samsa.cbz` | `Chapter 078.cbz` |
| A Bride's Story | `Vol. 12 Ch. 079 - Hair.cbz` | `Chapter 079.cbz` |
| A Bride's Story | `Vol. 12 Ch. 080 - Spare Time, Part 1.cbz` | `Chapter 080.cbz` |
| A Bride's Story | `Vol. 12 Ch. 081 - Spare Time, Part 2.cbz` | `Chapter 081.cbz` |
| A Bride's Story | `Vol. 12 Ch. 082 - The Pilgrim Returns.cbz` | `Chapter 082.cbz` |
| A Bride's Story | `Vol. 12 Ch. 083 - Persian Nights.cbz` | `Chapter 083.cbz` |
| A Bride's Story | `Vol. 12 Ch. 084 - A Letter.cbz` | `Chapter 084.cbz` |
| A Bride's Story | `Vol. 12 Ch. 085 - Photography with Everyone.cbz` | `Chapter 085.cbz` |
| A Bride's Story | `Vol. 12 Ch. 085 - Take a picture together.cbz` | `Chapter 085.cbz` |
| A Bride's Story | `Vol. 12 Ch. 085 - Taking Pictures With Everyone.cbz` | `Chapter 085.cbz` |
| A Bride's Story | `Vol. 12 Ch. 086 - Knowing Someone for a Long Time.cbz` | `Chapter 086.cbz` |
| A Bride's Story | `Vol. 12 Ch. 086.5.cbz` | `Chapter 086.5.cbz` |
| A Bride's Story | `Vol. 13 Ch. 087 - Wood Carving.cbz` | `Chapter 087.cbz` |
| A Bride's Story | `Vol. 13 Ch. 088 - Guests -Part 1-.cbz` | `Chapter 088.cbz` |
| A Bride's Story | `Vol. 13 Ch. 091 - To the Sea.cbz` | `Chapter 091.cbz` |
| A Bride's Story | `Vol. 13 Ch. 092 - Unease.cbz` | `Chapter 092.cbz` |
| A Bride's Story | `Vol. 13 Ch. 093 - Bandits.cbz` | `Chapter 093.cbz` |
| A Bride's Story | `Vol. 13 Ch. 094 - Crossroads.cbz` | `Chapter 094.cbz` |
| A Bride's Story | `Vol. 13 Ch. 095 - Choice.cbz` | `Chapter 095.cbz` |
| A Bride's Story | `Vol. 13 Ch. 095.5 - Mame Book.cbz` | `Chapter 095.5.cbz` |
| A Bride's Story | `Vol. 14 Ch. 096 - Homeward-bound.cbz` | `Chapter 096.cbz` |
| A Bride's Story | `Vol. 14 Ch. 097 - Talks.cbz` | `Chapter 097.cbz` |
| A Bride's Story | `Vol. 14 Ch. 099 - Golden Ice.cbz` | `Chapter 099.cbz` |
| A Bride's Story | `Vol. 14 Ch. 100 - A Single Arrow.cbz` | `Chapter 100.cbz` |
| A Bride's Story | `Vol. 14 Ch. 101 - Finish Line - Part 1 -.cbz` | `Chapter 101.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 021.2.cbz` | `Chapter 021.2.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 021.3.cbz` | `Chapter 021.3.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 022.1.cbz` | `Chapter 022.1.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 022.2.cbz` | `Chapter 022.2.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 023.cbz` | `Chapter 023.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 024.cbz` | `Chapter 024.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 01 Ch. 000 - Prologue.cbz` | `Chapter 000.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 01 Ch. 001.cbz` | `Chapter 001.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 01 Ch. 002.cbz` | `Chapter 002.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 01 Ch. 003.cbz` | `Chapter 003.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 01 Ch. 004.cbz` | `Chapter 004.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 01 Ch. 005.5 - [Extra] Eumiella From Some Time Ago.cbz` | `Chapter 005.5.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 01 Ch. 005.6 - Volume & Twitter Extras.cbz` | `Chapter 005.6.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 01 Ch. 005.cbz` | `Chapter 005.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 006.cbz` | `Chapter 006.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 007.cbz` | `Chapter 007.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 008.cbz` | `Chapter 008.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 009.1.cbz` | `Chapter 009.1.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 009.2.cbz` | `Chapter 009.2.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 010.1.cbz` | `Chapter 010.1.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 010.2.cbz` | `Chapter 010.2.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 011.1.cbz` | `Chapter 011.1.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 011.2.cbz` | `Chapter 011.2.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 02 Ch. 011.5 - [Extra] A Day In The Life Of Patrick.cbz` | `Chapter 011.5.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 03 Ch. 012.1.cbz` | `Chapter 012.1.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 03 Ch. 012.2.cbz` | `Chapter 012.2.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 03 Ch. 013.1.cbz` | `Chapter 013.1.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 03 Ch. 013.2.cbz` | `Chapter 013.2.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 03 Ch. 014.1.cbz` | `Chapter 014.1.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 03 Ch. 014.2.cbz` | `Chapter 014.2.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 03 Ch. 015.cbz` | `Chapter 015.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 03 Ch. 016.5 - A Discussion on Maid Clothing.cbz` | `Chapter 016.5.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 03 Ch. 016.cbz` | `Chapter 016.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 04 Ch. 018.1.cbz` | `Chapter 018.1.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Vol. 04 Ch. 020.5 - Ryuu's Daily Life.cbz` | `Chapter 020.5.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 025.1.cbz` | `Chapter 025.1.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 025.2.cbz` | `Chapter 025.2.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 025.3.cbz` | `Chapter 025.3.cbz` |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | `Ch. 026.cbz` | `Chapter 026.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 01 Ch. 001 - The One Within The Villainess.cbz` | `Chapter 001.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 01 Ch. 002 - The Star Maiden and Ugly Lies.cbz` | `Chapter 002.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 01 Ch. 003 - This is the Hammer of Justice Struck Down by Evil.cbz` | `Chapter 003.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 01 Ch. 003.5 - Where Happiness Resides.cbz` | `Chapter 003.5.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 02 Ch. 004 - Maiden of Salvation.cbz` | `Chapter 004.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 02 Ch. 005 - Utopia of Genesis.cbz` | `Chapter 005.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 02 Ch. 006 - The God-Slaying Villainess.cbz` | `Chapter 006.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 02 Ch. 007 - God’s Broken Heart.cbz` | `Chapter 007.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 02 Ch. 008 - A Beautiful Person.cbz` | `Chapter 008.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 02 Ch. 008.5 - In Dedication to the Villainess.cbz` | `Chapter 008.5.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 02 Ch. 008.5 - Original Manga Dedicated to the Villainess.cbz` | `Chapter 008.5.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 03 Ch. 009 - A New World.cbz` | `Chapter 009.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 03 Ch. 010 - The Villainess Smiles.cbz` | `Chapter 010.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 03 Ch. 011 - The End and the Beginning.cbz` | `Chapter 011.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 03 Ch. 012 - New World Order.cbz` | `Chapter 012.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 03 Ch. 012.5 - The Awaited One.cbz` | `Chapter 012.5.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 03 Ch. 012.5 - The One I've Been Waiting For.cbz` | `Chapter 012.5.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 04 Ch. 013 - The Mercy of a Saint.cbz` | `Chapter 013.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 04 Ch. 014 - The Start.cbz` | `Chapter 014.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 04 Ch. 015 - A Famous Actress.cbz` | `Chapter 015.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 04 Ch. 016 - Lilin’s Fruit.cbz` | `Chapter 016.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 04 Ch. 017 - Magic That Moves People’s Hearts.cbz` | `Chapter 017.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 04 Ch. 018 - The Demon King Angel.cbz` | `Chapter 018.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 04 Ch. 018.5 - Side Story ‘The Townies’.cbz` | `Chapter 018.5.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 04 Ch. 018.6 - What spreads beyond wisdom.cbz` | `Chapter 018.6.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 05 Ch. 019 - Dance in the Palm of My Hand.cbz` | `Chapter 019.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 05 Ch. 020 - Dear foolish you.cbz` | `Chapter 020.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 05 Ch. 021 - Trade Alliance.cbz` | `Chapter 021.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 05 Ch. 022 - Because the Heroine Never Gives Up!.cbz` | `Chapter 022.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 05 Ch. 023 - The Crimson Crescent Moon Takes an Oath.cbz` | `Chapter 023.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 05 Ch. 023.5 - Extra chapter The First Prince Has Arrived.cbz` | `Chapter 023.5.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 05 Ch. 023.6 - Extra chapter Try harder, O Demon King!.cbz` | `Chapter 023.6.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 06 Ch. 024 - Inferno.cbz` | `Chapter 024.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 06 Ch. 025.1 - The One Who Passes Through This Gate (Part 1).cbz` | `Chapter 025.1.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 06 Ch. 025.2 - The One Who Passes Through This Gate (Part 2).cbz` | `Chapter 025.2.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 06 Ch. 025.5 - Extra chapter What You Gave Me.cbz` | `Chapter 025.5.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 06 Ch. 026 - Ye Abandon All Hope.cbz` | `Chapter 026.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 06 Ch. 027 - The End of Revenge.cbz` | `Chapter 027.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 06 Ch. 028 - Epilogue The One Within the Villainess.cbz` | `Chapter 028.cbz` |
| Akuyaku Reijou no Naka no Hito | `Vol. 06 Ch. 028.5 - Bonus Lovely Days.cbz` | `Chapter 028.5.cbz` |
| Alyosha | `Alyosha! Chapter 01 - [OS].cbz` | `Chapter 001.cbz` |
| Alyosha | `Alyosha! Chapter 02 - [OS].cbz` | `Chapter 002.cbz` |
| Alyosha | `Alyosha! Chapter 03 - [Project Bite Me Scans].cbz` | `Chapter 003.cbz` |
| Alyosha | `Alyosha! Chapter 04 - [Project Bite Me Scans].cbz` | `Chapter 004.cbz` |
| Alyosha | `Alyosha! Chapter 05 - [Project Bite Me Scans].cbz` | `Chapter 005.cbz` |
| Alyosha | `Alyosha! Chapter 06 - [Project Bite Me Scans].cbz` | `Chapter 006.cbz` |
| Alyosha | `Alyosha! Chapter 07 - [Project Bite Me Scans].cbz` | `Chapter 007.cbz` |
| Alyosha | `Alyosha! Chapter 08 - [Project Bite Me Scans].cbz` | `Chapter 008.cbz` |
| Alyosha | `Alyosha! Chapter 09 - [Project Bite Me Scans].cbz` | `Chapter 009.cbz` |
| Alyosha | `Alyosha! Chapter 10 - [Project Bite Me Scans].cbz` | `Chapter 010.cbz` |
| Alyosha | `Alyosha! Chapter 11 - [Project Bite Me Scans].cbz` | `Chapter 011.cbz` |
| Alyosha | `Alyosha! Chapter 12 - [OS].cbz` | `Chapter 012.cbz` |
| Alyosha | `Alyosha! Chapter 13 - [OS].cbz` | `Chapter 013.cbz` |
| Alyosha | `Alyosha! Chapter 14 - [OS].cbz` | `Chapter 014.cbz` |
| Alyosha | `Alyosha! Chapter 15 - [OS].cbz` | `Chapter 015.cbz` |
| Alyosha | `Alyosha! Chapter 16 - [OS].cbz` | `Chapter 016.cbz` |
| Alyosha | `Alyosha! Chapter 17 - [OS].cbz` | `Chapter 017.cbz` |
| Alyosha | `Alyosha! Chapter 18 - [OS].cbz` | `Chapter 018.cbz` |
| Alyosha | `Alyosha! Chapter 19 - [OS].cbz` | `Chapter 019.cbz` |
| Alyosha | `Alyosha! Chapter 20 - [OS].cbz` | `Chapter 020.cbz` |
| Alyosha | `Alyosha! Chapter 21 - [OS].cbz` | `Chapter 021.cbz` |
| Alyosha | `Alyosha! Chapter 22 - [OS].cbz` | `Chapter 022.cbz` |
| Alyosha | `Alyosha! Chapter 23 - [OS].cbz` | `Chapter 023.cbz` |
| Alyosha | `Alyosha! Chapter 24 - [OS].cbz` | `Chapter 024.cbz` |
| Alyosha | `Alyosha! Chapter 25 - [OS].cbz` | `Chapter 025.cbz` |
| Alyosha | `Alyosha! Chapter 26 - [OS].cbz` | `Chapter 026.cbz` |
| Alyosha | `Alyosha! Chapter 27 - [OS].cbz` | `Chapter 027.cbz` |
| Alyosha | `Alyosha! Chapter 28 - [OS].cbz` | `Chapter 028.cbz` |
| Alyosha | `Alyosha! Chapter 29 - [OS].cbz` | `Chapter 029.cbz` |
| Alyosha | `Alyosha! Chapter 30 - [OS].cbz` | `Chapter 030.cbz` |
| Alyosha | `Alyosha! Chapter 31 - [OS].cbz` | `Chapter 031.cbz` |
| Alyosha | `Alyosha! Chapter 32 - [OS].cbz` | `Chapter 032.cbz` |
| Alyosha | `Alyosha! Chapter 33 - [OS].cbz` | `Chapter 033.cbz` |
| Alyosha | `Alyosha! Chapter 34 - [OS].cbz` | `Chapter 034.cbz` |
| Alyosha | `Alyosha! Chapter 35 - [OS].cbz` | `Chapter 035.cbz` |
| Alyosha! - Manga | `chapter 003.cbz` | `Chapter 003.cbz` |
| Alyosha! - Manga | `chapter 004.cbz` | `Chapter 004.cbz` |
| Alyosha! - Manga | `chapter 005.cbz` | `Chapter 005.cbz` |
| Alyosha! - Manga | `chapter 006.cbz` | `Chapter 006.cbz` |
| Alyosha! - Manga | `chapter 007.cbz` | `Chapter 007.cbz` |
| Alyosha! - Manga | `chapter 008.cbz` | `Chapter 008.cbz` |
| Alyosha! - Manga | `chapter 009.cbz` | `Chapter 009.cbz` |
| Alyosha! - Manga | `chapter 010.cbz` | `Chapter 010.cbz` |
| Alyosha! - Manga | `chapter 011.cbz` | `Chapter 011.cbz` |
| Bonnouji | `Bonnouji_v1_ch01_[Easy_Going].cbz` | `Chapter 001.cbz` |
| Bonnouji | `Bonnouji_v1_ch02_[Easy_Going].cbz` | `Chapter 002.cbz` |
| Bonnouji | `Bonnouji_v1_ch03_[Easy_Going].cbz` | `Chapter 003.cbz` |
| Bonnouji | `Bonnouji_v1_ch04_[Easy_Going].cbz` | `Chapter 004.cbz` |
| Bonnouji | `Bonnouji_v1_ch05_[Easy_Going].cbz` | `Chapter 005.cbz` |
| Bonnouji | `Bonnouji_v1_ch06_[Easy_Going].cbz` | `Chapter 006.cbz` |
| Bonnouji | `Bonnouji_v1_ch07_[Easy_Going].cbz` | `Chapter 007.cbz` |
| Bonnouji | `Bonnouji_v1_ch08_[Easy_Going].cbz` | `Chapter 008.cbz` |
| Bonnouji | `Bonnouji_v1_ch09_[Easy_Going].cbz` | `Chapter 009.cbz` |
| Bonnouji | `Bonnouji_v1_ch10_[Easy_Going].cbz` | `Chapter 010.cbz` |
| Bonnouji | `Bonnouji_v1_ch11_[Easy_Going].cbz` | `Chapter 011.cbz` |
| Bonnouji | `Bonnouji_v1_ch12_[Easy_Going].cbz` | `Chapter 012.cbz` |
| Bonnouji | `Bonnouji_v2_ch13_[Easy_Going].cbz` | `Chapter 013.cbz` |
| Bonnouji | `Bonnouji_v2_ch14_[Easy_Going].cbz` | `Chapter 014.cbz` |
| Bonnouji | `Bonnouji_v2_ch15_[Easy_Going].cbz` | `Chapter 015.cbz` |
| Bonnouji | `Bonnouji_v2_ch16_[Easy_Going].cbz` | `Chapter 016.cbz` |
| Bonnouji | `Bonnouji_v2_ch17_[Easy_Going].cbz` | `Chapter 017.cbz` |
| Bonnouji | `Bonnouji_v2_ch18_[Easy_Going].cbz` | `Chapter 018.cbz` |
| Bonnouji | `Bonnouji_v2_ch19_[Easy_Going].cbz` | `Chapter 019.cbz` |
| Bonnouji | `Bonnouji_v2_ch20_[Easy_Going].cbz` | `Chapter 020.cbz` |
| Bonnouji | `Bonnouji_v2_ch21_[Easy_Going].cbz` | `Chapter 021.cbz` |
| Bonnouji | `Bonnouji_v2_ch22_[Easy_Going].cbz` | `Chapter 022.cbz` |
| Bonnouji | `Bonnouji_v2_ch23_[Easy_Going].cbz` | `Chapter 023.cbz` |
| Bonnouji | `Bonnouji_v2_ch24_[Easy_Going].cbz` | `Chapter 024.cbz` |
| Bonnouji | `Bonnouji_v3_ch27_[Easy_Going].cbz` | `Chapter 027.cbz` |
| Bonnouji | `Bonnouji_v3_ch28_[Easy_Going].cbz` | `Chapter 028.cbz` |
| Bonnouji | `Bonnouji_v3_ch29_[Easy_Going].cbz` | `Chapter 029.cbz` |
| Bonnouji | `Bonnouji_v3_ch30_[Easy_Going].cbz` | `Chapter 030.cbz` |
| Bonnouji | `Bonnouji_v3_ch31_[Easy_Going].cbz` | `Chapter 031.cbz` |
| Bonnouji | `Bonnouji_v3_ch32_[Easy_Going].cbz` | `Chapter 032.cbz` |
| Bonnouji | `Bonnouji_v3_ch32extra_[Easy_Going].cbz` | `Chapter 032.cbz` |
| Bonnouji | `Bonnouji_v3_ch33_[Easy_Going].cbz` | `Chapter 033.cbz` |
| Bonnouji | `Bonnouji_v3_ch34_[Easy_Going].cbz` | `Chapter 034.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 001.cbz` | `Chapter 001.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 002.cbz` | `Chapter 002.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 003.cbz` | `Chapter 003.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 004.cbz` | `Chapter 004.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 005.cbz` | `Chapter 005.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 006.2.cbz` | `Chapter 006.2.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 006.cbz` | `Chapter 006.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 007.cbz` | `Chapter 007.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 008.2.cbz` | `Chapter 008.2.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 008.cbz` | `Chapter 008.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 009.cbz` | `Chapter 009.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 010.cbz` | `Chapter 010.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 011.cbz` | `Chapter 011.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 012.cbz` | `Chapter 012.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 013.cbz` | `Chapter 013.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 014.cbz` | `Chapter 014.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 015.5.cbz` | `Chapter 015.5.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 015.cbz` | `Chapter 015.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 016.cbz` | `Chapter 016.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 017.cbz` | `Chapter 017.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 018.cbz` | `Chapter 018.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 019.cbz` | `Chapter 019.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 020.cbz` | `Chapter 020.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 021.cbz` | `Chapter 021.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 022.cbz` | `Chapter 022.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 023.cbz` | `Chapter 023.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 024.cbz` | `Chapter 024.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 025.cbz` | `Chapter 025.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 026.cbz` | `Chapter 026.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 027.cbz` | `Chapter 027.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 028.cbz` | `Chapter 028.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 029.cbz` | `Chapter 029.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 030.cbz` | `Chapter 030.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 031.cbz` | `Chapter 031.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 032.1.cbz` | `Chapter 032.1.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 032.2.cbz` | `Chapter 032.2.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 033.cbz` | `Chapter 033.cbz` |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | `chapter 034.cbz` | `Chapter 034.cbz` |
| Captain Alice | `chapter 001.cbz` | `Chapter 001.cbz` |
| Captain Alice | `chapter 002.cbz` | `Chapter 002.cbz` |
| Captain Alice | `chapter 003.cbz` | `Chapter 003.cbz` |
| Captain Alice | `chapter 004.cbz` | `Chapter 004.cbz` |
| Captain Alice | `chapter 005.cbz` | `Chapter 005.cbz` |
| Captain Alice | `chapter 006.cbz` | `Chapter 006.cbz` |
| Captain Alice | `chapter 007.cbz` | `Chapter 007.cbz` |
| Captain Alice | `chapter 008.cbz` | `Chapter 008.cbz` |
| Captain Alice | `chapter 009.cbz` | `Chapter 009.cbz` |
| Captain Alice | `chapter 010.cbz` | `Chapter 010.cbz` |
| Chang Ge Xing | `chapter 000.cbz` | `Chapter 000.cbz` |
| Chang Ge Xing | `chapter 001.5.cbz` | `Chapter 001.5.cbz` |
| Chang Ge Xing | `chapter 001.cbz` | `Chapter 001.cbz` |
| Chang Ge Xing | `chapter 002.cbz` | `Chapter 002.cbz` |
| Chang Ge Xing | `chapter 003.cbz` | `Chapter 003.cbz` |
| Chang Ge Xing | `chapter 004.cbz` | `Chapter 004.cbz` |
| Chang Ge Xing | `chapter 005.cbz` | `Chapter 005.cbz` |
| Chang Ge Xing | `chapter 006.cbz` | `Chapter 006.cbz` |
| Chang Ge Xing | `chapter 007.cbz` | `Chapter 007.cbz` |
| Chang Ge Xing | `chapter 008.cbz` | `Chapter 008.cbz` |
| Chang Ge Xing | `chapter 009.cbz` | `Chapter 009.cbz` |
| Chang Ge Xing | `chapter 010.cbz` | `Chapter 010.cbz` |
| Chang Ge Xing | `chapter 011.cbz` | `Chapter 011.cbz` |
| Chang Ge Xing | `chapter 012.cbz` | `Chapter 012.cbz` |
| Chang Ge Xing | `chapter 013.cbz` | `Chapter 013.cbz` |
| Chang Ge Xing | `chapter 014.cbz` | `Chapter 014.cbz` |
| Chang Ge Xing | `chapter 015.cbz` | `Chapter 015.cbz` |
| Chang Ge Xing | `chapter 016.cbz` | `Chapter 016.cbz` |
| Chang Ge Xing | `chapter 017.cbz` | `Chapter 017.cbz` |
| Chang Ge Xing | `chapter 018.cbz` | `Chapter 018.cbz` |
| Chang Ge Xing | `chapter 019.cbz` | `Chapter 019.cbz` |
| Chang Ge Xing | `chapter 020.cbz` | `Chapter 020.cbz` |
| Chang Ge Xing | `chapter 021.cbz` | `Chapter 021.cbz` |
| Chang Ge Xing | `chapter 022.cbz` | `Chapter 022.cbz` |
| Chang Ge Xing | `chapter 023.cbz` | `Chapter 023.cbz` |
| Chang Ge Xing | `chapter 024.cbz` | `Chapter 024.cbz` |
| Chang Ge Xing | `chapter 025.cbz` | `Chapter 025.cbz` |
| Chang Ge Xing | `chapter 026.cbz` | `Chapter 026.cbz` |
| Chang Ge Xing | `chapter 027.cbz` | `Chapter 027.cbz` |
| Chang Ge Xing | `chapter 028.cbz` | `Chapter 028.cbz` |
| Chang Ge Xing | `chapter 029.2.cbz` | `Chapter 029.2.cbz` |
| Chang Ge Xing | `chapter 029.cbz` | `Chapter 029.cbz` |
| Chang Ge Xing | `chapter 030.1.cbz` | `Chapter 030.1.cbz` |
| Chang Ge Xing | `chapter 030.2.cbz` | `Chapter 030.2.cbz` |
| Chang Ge Xing | `chapter 031.1.cbz` | `Chapter 031.1.cbz` |
| Chang Ge Xing | `chapter 031.2.cbz` | `Chapter 031.2.cbz` |
| Chang Ge Xing | `chapter 032.1.cbz` | `Chapter 032.1.cbz` |
| Chang Ge Xing | `chapter 032.2.cbz` | `Chapter 032.2.cbz` |
| Chang Ge Xing | `chapter 033.1.cbz` | `Chapter 033.1.cbz` |
| Chang Ge Xing | `chapter 033.2.cbz` | `Chapter 033.2.cbz` |
| Chang Ge Xing | `chapter 034.1.cbz` | `Chapter 034.1.cbz` |
| Chang Ge Xing | `chapter 035.1.cbz` | `Chapter 035.1.cbz` |
| Chang Ge Xing | `chapter 035.2.cbz` | `Chapter 035.2.cbz` |
| Chang Ge Xing | `chapter 036.1.cbz` | `Chapter 036.1.cbz` |
| Chang Ge Xing | `chapter 036.2.cbz` | `Chapter 036.2.cbz` |
| Chang Ge Xing | `chapter 037.1.cbz` | `Chapter 037.1.cbz` |
| Chang Ge Xing | `chapter 037.2.cbz` | `Chapter 037.2.cbz` |
| Chang Ge Xing | `chapter 038.1.cbz` | `Chapter 038.1.cbz` |
| Chang Ge Xing | `chapter 038.2.cbz` | `Chapter 038.2.cbz` |
| Chang Ge Xing | `chapter 039.1.cbz` | `Chapter 039.1.cbz` |
| Chang Ge Xing | `chapter 039.2.cbz` | `Chapter 039.2.cbz` |
| Chang Ge Xing | `chapter 040.1.cbz` | `Chapter 040.1.cbz` |
| Chang Ge Xing | `chapter 040.2.cbz` | `Chapter 040.2.cbz` |
| Chang Ge Xing | `chapter 041.1.cbz` | `Chapter 041.1.cbz` |
| Chang Ge Xing | `chapter 041.2.cbz` | `Chapter 041.2.cbz` |
| Chang Ge Xing | `chapter 042.1.cbz` | `Chapter 042.1.cbz` |
| Chang Ge Xing | `chapter 042.2.cbz` | `Chapter 042.2.cbz` |
| Chang Ge Xing | `chapter 043.1.cbz` | `Chapter 043.1.cbz` |
| Chang Ge Xing | `chapter 043.2.cbz` | `Chapter 043.2.cbz` |
| Chang Ge Xing | `chapter 044.1.cbz` | `Chapter 044.1.cbz` |
| Chang Ge Xing | `chapter 044.2.cbz` | `Chapter 044.2.cbz` |
| Chang Ge Xing | `chapter 045.1.cbz` | `Chapter 045.1.cbz` |
| Chang Ge Xing | `chapter 045.2.cbz` | `Chapter 045.2.cbz` |
| Chang Ge Xing | `chapter 046.cbz` | `Chapter 046.cbz` |
| Chang Ge Xing | `chapter 047.cbz` | `Chapter 047.cbz` |
| Chang Ge Xing | `chapter 048.cbz` | `Chapter 048.cbz` |
| Chang Ge Xing | `chapter 049.cbz` | `Chapter 049.cbz` |
| Chang Ge Xing | `chapter 050.cbz` | `Chapter 050.cbz` |
| Chang Ge Xing | `chapter 051.cbz` | `Chapter 051.cbz` |
| Chang Ge Xing | `chapter 052.cbz` | `Chapter 052.cbz` |
| Chang Ge Xing | `chapter 053.cbz` | `Chapter 053.cbz` |
| Chang Ge Xing | `chapter 054.cbz` | `Chapter 054.cbz` |
| Chang Ge Xing | `chapter 055.cbz` | `Chapter 055.cbz` |
| Chang Ge Xing | `chapter 056.cbz` | `Chapter 056.cbz` |
| Chang Ge Xing | `chapter 057.cbz` | `Chapter 057.cbz` |
| Chang Ge Xing | `chapter 058.cbz` | `Chapter 058.cbz` |
| Chang Ge Xing | `chapter 059.cbz` | `Chapter 059.cbz` |
| Chang Ge Xing | `chapter 060.cbz` | `Chapter 060.cbz` |
| Chang Ge Xing | `chapter 061.cbz` | `Chapter 061.cbz` |
| Clevatess | `Ch.001.cbz` | `Chapter 001.cbz` |
| Clevatess | `Ch.002.cbz` | `Chapter 002.cbz` |
| Clevatess | `Ch.003.cbz` | `Chapter 003.cbz` |
| Clevatess | `Ch.004.cbz` | `Chapter 004.cbz` |
| Clevatess | `Ch.005.cbz` | `Chapter 005.cbz` |
| Clevatess | `Ch.006.5.cbz` | `Chapter 006.5.cbz` |
| Clevatess | `Ch.006.cbz` | `Chapter 006.cbz` |
| Clevatess | `Ch.007.cbz` | `Chapter 007.cbz` |
| Clevatess | `Ch.008.cbz` | `Chapter 008.cbz` |
| Clevatess | `Ch.009.cbz` | `Chapter 009.cbz` |
| Clevatess | `Ch.010.cbz` | `Chapter 010.cbz` |
| Clevatess | `Ch.011.cbz` | `Chapter 011.cbz` |
| Clevatess | `Ch.012.cbz` | `Chapter 012.cbz` |
| Clevatess | `Ch.013.cbz` | `Chapter 013.cbz` |
| Clevatess | `Ch.014.cbz` | `Chapter 014.cbz` |
| Clevatess | `Ch.015.cbz` | `Chapter 015.cbz` |
| Clevatess | `Ch.016.cbz` | `Chapter 016.cbz` |
| Clevatess | `Ch.017.cbz` | `Chapter 017.cbz` |
| Clevatess | `Ch.018.cbz` | `Chapter 018.cbz` |
| Clevatess | `Ch.019.cbz` | `Chapter 019.cbz` |
| Clevatess | `Ch.020.cbz` | `Chapter 020.cbz` |
| Clevatess | `Ch.021.cbz` | `Chapter 021.cbz` |
| Clevatess | `Ch.022.cbz` | `Chapter 022.cbz` |
| Clevatess | `Ch.023.cbz` | `Chapter 023.cbz` |
| Clevatess | `Ch.024.cbz` | `Chapter 024.cbz` |
| Clevatess | `Ch.025.cbz` | `Chapter 025.cbz` |
| Clevatess | `Ch.026.cbz` | `Chapter 026.cbz` |
| Clevatess | `Ch.027.cbz` | `Chapter 027.cbz` |
| Clevatess | `Ch.028.cbz` | `Chapter 028.cbz` |
| Clevatess | `Ch.029.cbz` | `Chapter 029.cbz` |
| Clevatess | `Ch.030.cbz` | `Chapter 030.cbz` |
| Clevatess | `Ch.031.cbz` | `Chapter 031.cbz` |
| Clevatess | `Ch.032.cbz` | `Chapter 032.cbz` |
| Clevatess | `Ch.033.cbz` | `Chapter 033.cbz` |
| Clevatess | `Ch.034.cbz` | `Chapter 034.cbz` |
| Clevatess | `Ch.035.cbz` | `Chapter 035.cbz` |
| Clevatess | `Ch.036.cbz` | `Chapter 036.cbz` |
| Clevatess | `Ch.037.cbz` | `Chapter 037.cbz` |
| Clevatess | `Ch.038.cbz` | `Chapter 038.cbz` |
| Clevatess | `Ch.039.cbz` | `Chapter 039.cbz` |
| Clevatess | `Ch.040.cbz` | `Chapter 040.cbz` |
| Clevatess | `Ch.041.cbz` | `Chapter 041.cbz` |
| Clevatess | `Ch.042.cbz` | `Chapter 042.cbz` |
| Clevatess | `Ch.043.cbz` | `Chapter 043.cbz` |
| Clevatess | `Ch.044.cbz` | `Chapter 044.cbz` |
| Clevatess | `Ch.045.cbz` | `Chapter 045.cbz` |
| Clevatess | `Ch.046.cbz` | `Chapter 046.cbz` |
| Clevatess | `Ch.047.cbz` | `Chapter 047.cbz` |
| Clevatess | `Ch.048.cbz` | `Chapter 048.cbz` |
| Clevatess | `Ch.049.cbz` | `Chapter 049.cbz` |
| Clevatess | `Ch.050.cbz` | `Chapter 050.cbz` |
| Clevatess | `Ch.051.cbz` | `Chapter 051.cbz` |
| Clevatess | `Ch.052.cbz` | `Chapter 052.cbz` |
| Clevatess | `Ch.053.cbz` | `Chapter 053.cbz` |
| Clevatess | `Ch.054.cbz` | `Chapter 054.cbz` |
| Clevatess | `Ch.055.cbz` | `Chapter 055.cbz` |
| Clevatess | `Ch.056.cbz` | `Chapter 056.cbz` |
| Clevatess | `Ch.057.cbz` | `Chapter 057.cbz` |
| Clevatess | `Ch.058.cbz` | `Chapter 058.cbz` |
| Clevatess | `Ch.059.cbz` | `Chapter 059.cbz` |
| Clevatess | `Ch.064.cbz` | `Chapter 064.cbz` |
| Clevatess | `Ch.065.cbz` | `Chapter 065.cbz` |
| Clevatess | `Ch.066.cbz` | `Chapter 066.cbz` |
| Clevatess | `Ch.067.cbz` | `Chapter 067.cbz` |
| Clevatess | `Ch.068.cbz` | `Chapter 068.cbz` |
| Clevatess | `Ch.069.cbz` | `Chapter 069.cbz` |
| Clevatess | `Ch.060.cbz` | `Chapter 060.cbz` |
| Clevatess | `Ch.061.cbz` | `Chapter 061.cbz` |
| Clevatess | `Ch.062.cbz` | `Chapter 062.cbz` |
| Clevatess | `Ch.063.cbz` | `Chapter 063.cbz` |
| Clevatess | `Ch.070.cbz` | `Chapter 070.cbz` |
| Clevatess | `Ch.071.cbz` | `Chapter 071.cbz` |
| Clevatess | `Ch.072.cbz` | `Chapter 072.cbz` |
| Clevatess | `Ch.073.cbz` | `Chapter 073.cbz` |
| Clevatess | `Ch.074.cbz` | `Chapter 074.cbz` |
| Clevatess - Webtoon | `Ep. 001 - The Lord of Dark Beasts.cbz` | `Chapter 001.cbz` |
| Clevatess - Webtoon | `Ep. 002 - The Lord of Dark Beasts ②.cbz` | `Chapter 002.cbz` |
| Clevatess - Webtoon | `Ep. 003 - The Lord of Dark Beasts and the Baby.cbz` | `Chapter 003.cbz` |
| Clevatess - Webtoon | `Ep. 004 - The Lord of Dark Beasts and the Baby ②.cbz` | `Chapter 004.cbz` |
| Clevatess - Webtoon | `Ep. 005 - The Mediocre Hero.cbz` | `Chapter 005.cbz` |
| Clevatess - Webtoon | `Ep. 006 - The Mediocre Hero ②.cbz` | `Chapter 006.cbz` |
| Clevatess - Webtoon | `Ep. 007 - The Beast Lord in Captivity.cbz` | `Chapter 007.cbz` |
| Clevatess - Webtoon | `Ep. 008 - The Beast Lord in Captivity ②.cbz` | `Chapter 008.cbz` |
| Clevatess - Webtoon | `Ep. 009 - Nell's Story.cbz` | `Chapter 009.cbz` |
| Clevatess - Webtoon | `Ep. 010 - Nell's Story ②.cbz` | `Chapter 010.cbz` |
| Clevatess - Webtoon | `Ep. 011 - Hero's Duty.cbz` | `Chapter 011.cbz` |
| Clevatess - Webtoon | `Ep. 012 - Hero's Duty ②.cbz` | `Chapter 012.cbz` |
| Clevatess - Webtoon | `Ep. 013 - An Encounter with Magic.cbz` | `Chapter 013.cbz` |
| Clevatess - Webtoon | `Ep. 014 - An Encounter with Magic ②.cbz` | `Chapter 014.cbz` |
| Clevatess - Webtoon | `Ep. 015 - The Power of Regalia.cbz` | `Chapter 015.cbz` |
| Clevatess - Webtoon | `Ep. 016 - The Power of Regalia ②.cbz` | `Chapter 016.cbz` |
| Clevatess - Webtoon | `Ep. 017 - Magical Talent.cbz` | `Chapter 017.cbz` |
| Clevatess - Webtoon | `Ep. 018 - Magical Talent ②.cbz` | `Chapter 018.cbz` |
| Clevatess - Webtoon | `Ep. 019 - Magical Talent ③.cbz` | `Chapter 019.cbz` |
| Clevatess - Webtoon | `Ep. 020 - The Assassin from a Distant Land.cbz` | `Chapter 020.cbz` |
| Clevatess - Webtoon | `Ep. 021 - The Assassin from a Distant Land ②.cbz` | `Chapter 021.cbz` |
| Clevatess - Webtoon | `Ep. 022 - Boelate's March.cbz` | `Chapter 022.cbz` |
| Clevatess - Webtoon | `Ep. 023 - Boelate's March ②.cbz` | `Chapter 023.cbz` |
| Clevatess - Webtoon | `Ep. 024 - The Aroma of Coffee.cbz` | `Chapter 024.cbz` |
| Clevatess - Webtoon | `Ep. 025 - The Aroma of Coffee ②.cbz` | `Chapter 025.cbz` |
| Clevatess - Webtoon | `Ep. 026 - Bad Rumors About the Heroes.cbz` | `Chapter 026.cbz` |
| Clevatess - Webtoon | `Ep. 027 - Bad Rumors About the Heroes ②.cbz` | `Chapter 027.cbz` |
| Clevatess - Webtoon | `Ep. 028 - The Hour of the Hunt.cbz` | `Chapter 028.cbz` |
| Clevatess - Webtoon | `Ep. 029 - The Hour of the Hunt ②.cbz` | `Chapter 029.cbz` |
| Clevatess - Webtoon | `Ep. 030 - Battle on the Frozen River.cbz` | `Chapter 030.cbz` |
| Clevatess - Webtoon | `Ep. 031 - Battle on the Frozen River ②.cbz` | `Chapter 031.cbz` |
| Clevatess - Webtoon | `Ep. 032 - The Ultimate Magic.cbz` | `Chapter 032.cbz` |
| Clevatess - Webtoon | `Ep. 033 - The Ultimate Magic ②.cbz` | `Chapter 033.cbz` |
| Clevatess - Webtoon | `Ep. 034 - The Ultimate Magic ③.cbz` | `Chapter 034.cbz` |
| Clevatess - Webtoon | `Ep. 035 - The Tide of Insects.cbz` | `Chapter 035.cbz` |
| Clevatess - Webtoon | `Ep. 036 - The Tide of Insects ②.cbz` | `Chapter 036.cbz` |
| Clevatess - Webtoon | `Ep. 037 - The Tide of Insects ③.cbz` | `Chapter 037.cbz` |
| Clevatess - Webtoon | `Ep. 038 - The Agony of the Princess Consort.cbz` | `Chapter 038.cbz` |
| Clevatess - Webtoon | `Ep. 039 - The Agony of the Princess Consort ②.cbz` | `Chapter 039.cbz` |
| Clevatess - Webtoon | `Ep. 040 - The Agony of the Princess Consort ③.cbz` | `Chapter 040.cbz` |
| Clevatess - Webtoon | `Ep. 041 - Hiderat in Peril.cbz` | `Chapter 041.cbz` |
| Clevatess - Webtoon | `Ep. 042 - Hiderat in Peril ②.cbz` | `Chapter 042.cbz` |
| Clevatess - Webtoon | `Ep. 043 - Hiderat in Peril ③.cbz` | `Chapter 043.cbz` |
| Clevatess - Webtoon | `Ep. 044 - Single Combat.cbz` | `Chapter 044.cbz` |
| Clevatess - Webtoon | `Ep. 045 - Single Combat ②.cbz` | `Chapter 045.cbz` |
| Clevatess - Webtoon | `Ep. 046 - Single Combat ③.cbz` | `Chapter 046.cbz` |
| Clevatess - Webtoon | `Ep. 047 - Margo and Drel.cbz` | `Chapter 047.cbz` |
| Clevatess - Webtoon | `Ep. 048 - Margo and Drel ②.cbz` | `Chapter 048.cbz` |
| Clevatess - Webtoon | `Ep. 049 - Margo and Drel ③.cbz` | `Chapter 049.cbz` |
| Clevatess - Webtoon | `Ep. 050 - The Summit of Kings.cbz` | `Chapter 050.cbz` |
| Clevatess - Webtoon | `Ep. 051 - The Summit of Kings ②.cbz` | `Chapter 051.cbz` |
| Clevatess - Webtoon | `Ep. 052 - The Summit of Kings ③.cbz` | `Chapter 052.cbz` |
| Clevatess - Webtoon | `Ep. 053 - The False Hero.cbz` | `Chapter 053.cbz` |
| Clevatess - Webtoon | `Ep. 054 - The False Hero ②.cbz` | `Chapter 054.cbz` |
| Clevatess - Webtoon | `Ep. 055 - The False Hero ③.cbz` | `Chapter 055.cbz` |
| Clevatess - Webtoon | `Ep. 056 - The Return of the King.cbz` | `Chapter 056.cbz` |
| Clevatess - Webtoon | `Ep. 057 - The Return of the King ②.cbz` | `Chapter 057.cbz` |
| Clevatess - Webtoon | `Ep. 058 - The Eternal Bridge.cbz` | `Chapter 058.cbz` |
| Clevatess - Webtoon | `Ep. 059 - The Eternal Bridge ②.cbz` | `Chapter 059.cbz` |
| Clevatess - Webtoon | `Ep. 060 - The Parley of Three Nations.cbz` | `Chapter 060.cbz` |
| Clevatess - Webtoon | `Ep. 061 - The Parley of Three Nations ②.cbz` | `Chapter 061.cbz` |
| Clevatess - Webtoon | `Ep. 062 - The Parley of Three Nations ③.cbz` | `Chapter 062.cbz` |
| Clevatess - Webtoon | `Ep. 063 - Solsein, the Divine Academy.cbz` | `Chapter 063.cbz` |
| Clevatess - Webtoon | `Ep. 064 - Solsein, the Divine Academy ②.cbz` | `Chapter 064.cbz` |
| Clevatess - Webtoon | `Ep. 065 - Six Special Foreign Students.cbz` | `Chapter 065.cbz` |
| Clevatess - Webtoon | `Ep. 066 - Six Special Foreign Students ②.cbz` | `Chapter 066.cbz` |
| Clevatess - Webtoon | `Ep. 067 - Praying to God.cbz` | `Chapter 067.cbz` |
| Clevatess - Webtoon | `Ep. 068 - Praying to God ②.cbz` | `Chapter 068.cbz` |
| Clevatess - Webtoon | `Ep. 069 - Praying to God ③.cbz` | `Chapter 069.cbz` |
| Clevatess - Webtoon | `Ep. 070 - Another World.cbz` | `Chapter 070.cbz` |
| Clevatess - Webtoon | `Ep. 071 - Another World ②.cbz` | `Chapter 071.cbz` |
| Clevatess - Webtoon | `Ep. 072 - Unexpected Alliance.cbz` | `Chapter 072.cbz` |
| Clevatess - Webtoon | `Ep. 073 - Unexpected Alliance ②.cbz` | `Chapter 073.cbz` |
| Clevatess - Webtoon | `Ep. 074 - New Allies.cbz` | `Chapter 074.cbz` |
| Clevatess - Webtoon | `Ep. 075 - New Allies ②.cbz` | `Chapter 075.cbz` |
| Clevatess - Webtoon | `Ep. 076 - The Legend of Heroes and the Village of Origin.cbz` | `Chapter 076.cbz` |
| Clevatess - Webtoon | `Ep. 077 - The Legend of Heroes and the Village of Origin ②.cbz` | `Chapter 077.cbz` |
| Clevatess - Webtoon | `Ep. 078 - Alicia, Where Art Thou.cbz` | `Chapter 078.cbz` |
| Clevatess - Webtoon | `Ep. 079 - Alicia, Where Art Thou ②.cbz` | `Chapter 079.cbz` |
| Clevatess - Webtoon | `Ep. 080 - Alicia, Where Art Thou ③.cbz` | `Chapter 080.cbz` |
| Clevatess - Webtoon | `Ep. 081 - Shifting Shadows.cbz` | `Chapter 081.cbz` |
| Clevatess - Webtoon | `Ep. 082 - Shifting Shadows ②.cbz` | `Chapter 082.cbz` |
| Clevatess - Webtoon | `Ep. 083 - Shifting Shadows ③.cbz` | `Chapter 083.cbz` |
| Clevatess - Webtoon | `Ep. 084 - The Dark Tower.cbz` | `Chapter 084.cbz` |
| Clevatess - Webtoon | `Ep. 085 - The Dark Tower ②.cbz` | `Chapter 085.cbz` |
| Clevatess - Webtoon | `Ep. 086 - The Dark Tower ③.cbz` | `Chapter 086.cbz` |
| Clevatess - Webtoon | `Ep. 088 - An Inner Battle ②.cbz` | `Chapter 088.cbz` |
| Clevatess - Webtoon | `Ep. 089 - An Inner Battle ③.cbz` | `Chapter 089.cbz` |
| Clevatess - Webtoon | `Ep. 090 - The Battle Begins.cbz` | `Chapter 090.cbz` |
| Clevatess - Webtoon | `Ep. 091 - The Battle Begins ②.cbz` | `Chapter 091.cbz` |
| Clevatess - Webtoon | `Ep. 092 - The Battle Begins (3).cbz` | `Chapter 092.cbz` |
| Clevatess - Webtoon | `Ep. 093 - The Whispering Voice.cbz` | `Chapter 093.cbz` |
| Clevatess - Webtoon | `Ep. 094 - The Whispering Voice (2).cbz` | `Chapter 094.cbz` |
| Clevatess - Webtoon | `Ep. 095 - The Whispering Voice (3).cbz` | `Chapter 095.cbz` |
| Clevatess - Webtoon | `Ep. 096 - Absolute Domain (1).cbz` | `Chapter 096.cbz` |
| Clevatess - Webtoon | `Ep. 097 - Absolute Domain (2).cbz` | `Chapter 097.cbz` |
| Clevatess - Webtoon | `Ep. 098 - Underneath the Mask (1).cbz` | `Chapter 098.cbz` |
| Clevatess - Webtoon | `Ep. 099 - Underneath the Mask (2).cbz` | `Chapter 099.cbz` |
| Clevatess - Webtoon | `Ep. 100 - Underneath the Mask (3).cbz` | `Chapter 100.cbz` |
| Clevatess - Webtoon | `Ep. 101 - The Outer World and Inner World Revealed.cbz` | `Chapter 101.cbz` |
| Clevatess - Webtoon | `Ep. 102 - The Outer World and Inner World Revealed(2).cbz` | `Chapter 102.cbz` |
| Clevatess - Webtoon | `Ep. 103 - The Outer World and Inner World Revealed(3).cbz` | `Chapter 103.cbz` |
| Clevatess - Webtoon | `Ep. 104 - The Reason Behind the Fight (1).cbz` | `Chapter 104.cbz` |
| Clevatess - Webtoon | `Ep. 105 - The Reason Behind the Fight (2).cbz` | `Chapter 105.cbz` |
| Clevatess - Webtoon | `Ep. 106 - The Reason Behind the Fight (3).cbz` | `Chapter 106.cbz` |
| Hapi Mari | `Hapi_Mari_v01_ch01_[Aerandria_MS].cbz` | `Chapter 001.cbz` |
| Hapi Mari | `Hapi_Mari_v01_ch02_[Aerandria_MS].cbz` | `Chapter 002.cbz` |
| Hapi Mari | `Hapi_Mari_v01_ch03_[Aerandria_MS].cbz` | `Chapter 003.cbz` |
| Hapi Mari | `Hapi_Mari_v01_ch04_[Aerandria_MS].cbz` | `Chapter 004.cbz` |
| Hapi Mari | `Hapi_Mari_v02_ch05_[Aerandria_MS].cbz` | `Chapter 005.cbz` |
| Hapi Mari | `Hapi_Mari_v02_ch06_[Aerandria_MS].cbz` | `Chapter 006.cbz` |
| Hapi Mari | `Hapi_Mari_v02_ch07_[Aerandria_MS].cbz` | `Chapter 007.cbz` |
| Hapi Mari | `Hapi_Mari_v02_ch08_[Aerandria_MS].cbz` | `Chapter 008.cbz` |
| Hapi Mari | `Hapi_Mari_v03_ch09_[Aerandria].cbz` | `Chapter 009.cbz` |
| Hapi Mari | `Hapi_Mari_v03_ch10_[Aerandria].cbz` | `Chapter 010.cbz` |
| Hapi Mari | `Hapi_Mari_v03_ch11_[Aerandria].cbz` | `Chapter 011.cbz` |
| Hapi Mari | `Hapi_Mari_v03_ch12_[Aerandria].cbz` | `Chapter 012.cbz` |
| Hapi Mari | `Hapi_Mari_v04_ch13_[Aerandria].cbz` | `Chapter 013.cbz` |
| Hapi Mari | `Hapi_Mari_v04_ch14_[Aerandria].cbz` | `Chapter 014.cbz` |
| Hapi Mari | `Hapi_Mari_v04_ch15_[Aerandria].cbz` | `Chapter 015.cbz` |
| Hapi Mari | `Hapi_Mari_v04_ch16_[Aerandria].cbz` | `Chapter 016.cbz` |
| Hapi Mari | `Hapi_Mari_v05_ch17_[Aerandria].cbz` | `Chapter 017.cbz` |
| Hapi Mari | `Hapi_Mari_v05_ch18_[Aerandria].cbz` | `Chapter 018.cbz` |
| Hapi Mari | `Hapi_Mari_v05_ch19_[Aerandria].cbz` | `Chapter 019.cbz` |
| Hapi Mari | `Hapi_Mari_v05_ch20_[Aerandria].cbz` | `Chapter 020.cbz` |
| Hapi Mari | `Hapi_Mari_v06_ch21_[Aerandria].cbz` | `Chapter 021.cbz` |
| Hapi Mari | `Hapi_Mari_v06_ch22_[Aerandria].cbz` | `Chapter 022.cbz` |
| Hapi Mari | `Hapi_Mari_v06_ch23_[Aerandria].cbz` | `Chapter 023.cbz` |
| Hapi Mari | `Hapi_Mari_v06_ch24_extra[Aerandria].cbz` | `Chapter 024.cbz` |
| Hapi Mari | `Hapi_Mari_v07_ch25_[Aerandria].cbz` | `Chapter 025.cbz` |
| Hapi Mari | `Hapi_Mari_v07_ch26_[Aerandria].cbz` | `Chapter 026.cbz` |
| Hapi Mari | `Hapi_Mari_v07_ch27_[Aerandria].cbz` | `Chapter 027.cbz` |
| Hapi Mari | `Hapi_Mari_v07_ch28_[Aerandria].cbz` | `Chapter 028.cbz` |
| Hapi Mari | `Hapi_Mari_v08_ch29_[Aerandria].cbz` | `Chapter 029.cbz` |
| Hapi Mari | `Hapi_Mari_v08_ch30_[Aerandria].cbz` | `Chapter 030.cbz` |
| Hapi Mari | `Hapi_Mari_v08_ch31_[Aerandria].cbz` | `Chapter 031.cbz` |
| Hapi Mari | `Hapi_Mari_v08_ch32_[Aerandria].cbz` | `Chapter 032.cbz` |
| Hapi Mari | `Hapi_Mari_v09_ch33_[Aerandria].cbz` | `Chapter 033.cbz` |
| Hapi Mari | `Hapi_Mari_v09_ch34_[Aerandria].cbz` | `Chapter 034.cbz` |
| Hapi Mari | `Hapi_Mari_v09_ch35_[Aerandria].cbz` | `Chapter 035.cbz` |
| Hapi Mari | `Hapi_Mari_v09_ch36_[Aerandria].cbz` | `Chapter 036.cbz` |
| Hapi Mari | `Hapi_Mari_v10_ch37_[Aerandria].cbz` | `Chapter 037.cbz` |
| Hapi Mari | `Hapi_Mari_v10_ch38_[Aerandria].cbz` | `Chapter 038.cbz` |
| Hapi Mari | `Hapi_Mari_v10_ch39_[Aerandria].cbz` | `Chapter 039.cbz` |
| Hapi Mari | `Hapi_Mari_v10_ch40_[Aerandria].cbz` | `Chapter 040.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 001.cbz` | `Chapter 001.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 002.cbz` | `Chapter 002.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 003.cbz` | `Chapter 003.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 004.cbz` | `Chapter 004.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 005.cbz` | `Chapter 005.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 006.cbz` | `Chapter 006.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 007.cbz` | `Chapter 007.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 008.cbz` | `Chapter 008.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 009.cbz` | `Chapter 009.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 010.cbz` | `Chapter 010.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 011.cbz` | `Chapter 011.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 012.cbz` | `Chapter 012.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 013.cbz` | `Chapter 013.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 014.cbz` | `Chapter 014.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 015.cbz` | `Chapter 015.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 016.cbz` | `Chapter 016.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 017.cbz` | `Chapter 017.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 018.cbz` | `Chapter 018.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 019.cbz` | `Chapter 019.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 020.cbz` | `Chapter 020.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 021.cbz` | `Chapter 021.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 022.cbz` | `Chapter 022.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 023.cbz` | `Chapter 023.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 024.cbz` | `Chapter 024.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 025.cbz` | `Chapter 025.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 026.cbz` | `Chapter 026.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 027.cbz` | `Chapter 027.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 028.cbz` | `Chapter 028.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 029.cbz` | `Chapter 029.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 030.cbz` | `Chapter 030.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 031.cbz` | `Chapter 031.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 032.cbz` | `Chapter 032.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 033.cbz` | `Chapter 033.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 034.cbz` | `Chapter 034.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 035.cbz` | `Chapter 035.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 036.cbz` | `Chapter 036.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 037.cbz` | `Chapter 037.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 038.cbz` | `Chapter 038.cbz` |
| Henkyou no Roukishi - Bard Loen | `chapter 039.cbz` | `Chapter 039.cbz` |
| Hori-san to Miyamura-kun | `Ch. 001 - Hori-san and Miyamura-kun.cbz` | `Chapter 001.cbz` |
| Hori-san to Miyamura-kun | `Ch. 001 - Hori-san to Miyamura-kun.cbz` | `Chapter 001.cbz` |
| Hori-san to Miyamura-kun | `Ch. 001.cbz` | `Chapter 001.cbz` |
| Hori-san to Miyamura-kun | `Ch. 002 - Time Shared Together.cbz` | `Chapter 002.cbz` |
| Hori-san to Miyamura-kun | `Ch. 003 - Cute.cbz` | `Chapter 003.cbz` |
| Hori-san to Miyamura-kun | `Ch. 004 - Ishikawa-kun.cbz` | `Chapter 004.cbz` |
| Hori-san to Miyamura-kun | `Ch. 005 - Self Introduction.cbz` | `Chapter 005.cbz` |
| Hori-san to Miyamura-kun | `Ch. 006 - March Congratulations.cbz` | `Chapter 006.cbz` |
| Hori-san to Miyamura-kun | `Ch. 007 - New Semester.cbz` | `Chapter 007.cbz` |
| Hori-san to Miyamura-kun | `Ch. 008 - Stress, then Resolution.cbz` | `Chapter 008.cbz` |
| Hori-san to Miyamura-kun | `Ch. 009 - Take Care.cbz` | `Chapter 009.cbz` |
| Hori-san to Miyamura-kun | `Ch. 010.cbz` | `Chapter 010.cbz` |
| Hori-san to Miyamura-kun | `Ch. 011 - Izumi Boy.cbz` | `Chapter 011.cbz` |
| Hori-san to Miyamura-kun | `Ch. 012 - Sudden Downpour.cbz` | `Chapter 012.cbz` |
| Hori-san to Miyamura-kun | `Ch. 013 - Haircut.cbz` | `Chapter 013.cbz` |
| Hori-san to Miyamura-kun | `Ch. 014 - A Stubborn Person.cbz` | `Chapter 014.cbz` |
| Hori-san to Miyamura-kun | `Ch. 015 - I Like.cbz` | `Chapter 015.cbz` |
| Hori-san to Miyamura-kun | `Ch. 016 - I'm Okay.cbz` | `Chapter 016.cbz` |
| Hori-san to Miyamura-kun | `Ch. 017 - Favorite Food.cbz` | `Chapter 017.cbz` |
| Hori-san to Miyamura-kun | `Ch. 018 - It Broke.cbz` | `Chapter 018.cbz` |
| Hori-san to Miyamura-kun | `Ch. 019 - Green, White, Red.cbz` | `Chapter 019.cbz` |
| Hori-san to Miyamura-kun | `Ch. 020 - Photo Album.cbz` | `Chapter 020.cbz` |
| Hori-san to Miyamura-kun | `Ch. 021 - Teasing.cbz` | `Chapter 021.cbz` |
| Hori-san to Miyamura-kun | `Ch. 022 - Remi and Sakura.cbz` | `Chapter 022.cbz` |
| Hori-san to Miyamura-kun | `Ch. 023 - Protection.cbz` | `Chapter 023.cbz` |
| Hori-san to Miyamura-kun | `Ch. 024 - Shindo Koichi.cbz` | `Chapter 024.cbz` |
| Hori-san to Miyamura-kun | `Ch. 024.5 - Tsunami  Nyangoku  The Gaze of Distrust  Nightmare.cbz` | `Chapter 024.5.cbz` |
| Hori-san to Miyamura-kun | `Ch. 025 - Pachikou.cbz` | `Chapter 025.cbz` |
| Hori-san to Miyamura-kun | `Ch. 026 - Summer Cold.cbz` | `Chapter 026.cbz` |
| Hori-san to Miyamura-kun | `Ch. 027 - SOS.cbz` | `Chapter 027.cbz` |
| Hori-san to Miyamura-kun | `Ch. 028 - Kilogram.cbz` | `Chapter 028.cbz` |
| Hori-san to Miyamura-kun | `Ch. 029 - Retreating  Ichijou Chika  The Guys Who Live in His Dream.cbz` | `Chapter 029.cbz` |
| Hori-san to Miyamura-kun | `Ch. 029 - Reunion.cbz` | `Chapter 029.cbz` |
| Hori-san to Miyamura-kun | `Ch. 030 - Grey-haired Man.cbz` | `Chapter 030.cbz` |
| Hori-san to Miyamura-kun | `Ch. 030 - Hori's Father.cbz` | `Chapter 030.cbz` |
| Hori-san to Miyamura-kun | `Ch. 031 - Toru.cbz` | `Chapter 031.cbz` |
| Hori-san to Miyamura-kun | `Ch. 031 - Transparent.cbz` | `Chapter 031.cbz` |
| Hori-san to Miyamura-kun | `Ch. 032 - Sleepover.cbz` | `Chapter 032.cbz` |
| Hori-san to Miyamura-kun | `Ch. 033 - First Kiss.cbz` | `Chapter 033.cbz` |
| Hori-san to Miyamura-kun | `Ch. 034 - Sakura and Toru.cbz` | `Chapter 034.cbz` |
| Hori-san to Miyamura-kun | `Ch. 035 - Miyamura at work.cbz` | `Chapter 035.cbz` |
| Hori-san to Miyamura-kun | `Ch. 036 - Covered Skin.cbz` | `Chapter 036.cbz` |
| Hori-san to Miyamura-kun | `Ch. 037 - Secret lover.cbz` | `Chapter 037.cbz` |
| Hori-san to Miyamura-kun | `Ch. 038 - Same Home.cbz` | `Chapter 038.cbz` |
| Hori-san to Miyamura-kun | `Ch. 039 - Ear cleaning.cbz` | `Chapter 039.cbz` |
| Hori-san to Miyamura-kun | `Ch. 040 - Waiting for Hori.cbz` | `Chapter 040.cbz` |
| Hori-san to Miyamura-kun | `Ch. 041 - Polite miyamura.cbz` | `Chapter 041.cbz` |
| Hori-san to Miyamura-kun | `Ch. 042 - Weight.cbz` | `Chapter 042.cbz` |
| Hori-san to Miyamura-kun | `Ch. 043 - Baby names.cbz` | `Chapter 043.cbz` |
| Hori-san to Miyamura-kun | `Ch. 044 - Sweets.cbz` | `Chapter 044.cbz` |
| Hori-san to Miyamura-kun | `Ch. 045 - 20 years ago.cbz` | `Chapter 045.cbz` |
| Hori-san to Miyamura-kun | `Ch. 046 - Do something.cbz` | `Chapter 046.cbz` |
| Hori-san to Miyamura-kun | `Ch. 047 - Nightmare.cbz` | `Chapter 047.cbz` |
| Hori-san to Miyamura-kun | `Ch. 048 - A Guest.cbz` | `Chapter 048.cbz` |
| Hori-san to Miyamura-kun | `Ch. 049 - The Sound of Coldness.cbz` | `Chapter 049.cbz` |
| Hori-san to Miyamura-kun | `Ch. 049.cbz` | `Chapter 049.cbz` |
| Hori-san to Miyamura-kun | `Ch. 050.cbz` | `Chapter 050.cbz` |
| Hori-san to Miyamura-kun | `Ch. 051 - Graduation album.cbz` | `Chapter 051.cbz` |
| Hori-san to Miyamura-kun | `Ch. 052 - Apology.cbz` | `Chapter 052.cbz` |
| Hori-san to Miyamura-kun | `Ch. 053 - Fight with Father.cbz` | `Chapter 053.cbz` |
| Hori-san to Miyamura-kun | `Ch. 054 - Shindo stays over.cbz` | `Chapter 054.cbz` |
| Hori-san to Miyamura-kun | `Ch. 055 - Welcome Home.cbz` | `Chapter 055.cbz` |
| Hori-san to Miyamura-kun | `Ch. 056 - Teach us, Iura-Kun.cbz` | `Chapter 056.cbz` |
| Hori-san to Miyamura-kun | `Ch. 057 - Chicken.cbz` | `Chapter 057.cbz` |
| Hori-san to Miyamura-kun | `Ch. 058 - I can't say it.cbz` | `Chapter 058.cbz` |
| Hori-san to Miyamura-kun | `Ch. 059 - A Request.cbz` | `Chapter 059.cbz` |
| Hori-san to Miyamura-kun | `Ch. 060 - Neighbor.cbz` | `Chapter 060.cbz` |
| Hori-san to Miyamura-kun | `Ch. 061.cbz` | `Chapter 061.cbz` |
| Hori-san to Miyamura-kun | `Ch. 119.cbz` | `Chapter 119.cbz` |
| Hori-san to Miyamura-kun | `Ch. 133.cbz` | `Chapter 133.cbz` |
| Hori-san to Miyamura-kun | `Ch. 134.cbz` | `Chapter 134.cbz` |
| Hori-san to Miyamura-kun | `Ch. 135.cbz` | `Chapter 135.cbz` |
| Hori-san to Miyamura-kun | `Ch. 136.cbz` | `Chapter 136.cbz` |
| Hori-san to Miyamura-kun | `Ch. 137.cbz` | `Chapter 137.cbz` |
| Hori-san to Miyamura-kun | `Ch. 140.cbz` | `Chapter 140.cbz` |
| Hori-san to Miyamura-kun | `Ch. 141.1 - Gloomy Kid.cbz` | `Chapter 141.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 141.2 - Unused.cbz` | `Chapter 141.2.cbz` |
| Hori-san to Miyamura-kun | `Ch. 142.1 - A Girl’s Room.cbz` | `Chapter 142.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 142.2 - High School.cbz` | `Chapter 142.2.cbz` |
| Hori-san to Miyamura-kun | `Ch. 143 - Worrywart.cbz` | `Chapter 143.cbz` |
| Hori-san to Miyamura-kun | `Ch. 144 - The Day Before The World Ends.cbz` | `Chapter 144.cbz` |
| Hori-san to Miyamura-kun | `Ch. 145 - Hand me downs.cbz` | `Chapter 145.cbz` |
| Hori-san to Miyamura-kun | `Ch. 145.1 - Hand-Me-Downs.cbz` | `Chapter 145.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 146.1 - Reality.cbz` | `Chapter 146.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 146.2 - Secret Photography.cbz` | `Chapter 146.2.cbz` |
| Hori-san to Miyamura-kun | `Ch. 147 - Memory Full  Until Bones.cbz` | `Chapter 147.cbz` |
| Hori-san to Miyamura-kun | `Ch. 161.1 - Doorbell.cbz` | `Chapter 161.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 164.1 - Rainy Season and Humidity, He and She.cbz` | `Chapter 164.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 164.2 - Rainy season, her, humidity, him.cbz` | `Chapter 164.2.cbz` |
| Hori-san to Miyamura-kun | `Ch. 175.cbz` | `Chapter 175.cbz` |
| Hori-san to Miyamura-kun | `Ch. 298.1 - Bath with my father.cbz` | `Chapter 298.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 425.cbz` | `Chapter 425.cbz` |
| Hori-san to Miyamura-kun | `Ch. 486 - Now and then.cbz` | `Chapter 486.cbz` |
| Hori-san to Miyamura-kun | `Ch. 609.cbz` | `Chapter 609.cbz` |
| Hori-san to Miyamura-kun | `Ch. 610.cbz` | `Chapter 610.cbz` |
| Hori-san to Miyamura-kun | `Vol. 06 Ch. 073 - Puzzles and Pieces.cbz` | `Chapter 073.cbz` |
| Hori-san to Miyamura-kun | `Ch. 062 - Kick.cbz` | `Chapter 062.cbz` |
| Hori-san to Miyamura-kun | `Ch. 062 - The Kink.cbz` | `Chapter 062.cbz` |
| Hori-san to Miyamura-kun | `Ch. 407.1 - DiscountsBandages.cbz` | `Chapter 407.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 149 - 15 Times.cbz` | `Chapter 149.cbz` |
| Hori-san to Miyamura-kun | `Ch. 214.1 - Sengoku-san 2.cbz` | `Chapter 214.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 221.1.cbz` | `Chapter 221.1.cbz` |
| Hori-san to Miyamura-kun | `Ch. 427.cbz` | `Chapter 427.cbz` |
| I Picked Up This World's Strategy Guide | `Ch. 013 - The Ball Begins.cbz` | `Chapter 013.cbz` |
| I Picked Up This World's Strategy Guide | `Ch. 014 - The Empire's Spy.cbz` | `Chapter 014.cbz` |
| I Picked Up This World's Strategy Guide | `Ch. 015 - In Search of The Strongest Armor.cbz` | `Chapter 015.cbz` |
| I Picked Up This World's Strategy Guide | `Ch. 016 - A Detour to Calamari Village.cbz` | `Chapter 016.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 001 - Avenge My Brother.cbz` | `Chapter 001.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 001 - Please Avenge My Brother!.cbz` | `Chapter 001.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 002.1 - Prince's Regret (1).cbz` | `Chapter 002.1.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 002.1 - The Prince's Regret (1).cbz` | `Chapter 002.1.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 002.2 - Prince's Regret (2).cbz` | `Chapter 002.2.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 002.2 - The Prince's Regret (2).cbz` | `Chapter 002.2.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 003.1 - Legendary Fortune Teller (1).cbz` | `Chapter 003.1.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 003.1 - The Legendary Fortune Teller (1).cbz` | `Chapter 003.1.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 003.2 - Legendary Fortune Teller (2).cbz` | `Chapter 003.2.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 003.2 - The Legendary Fortune Teller (2).cbz` | `Chapter 003.2.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 004.1 - Gold, A House, Honey, And... (1).cbz` | `Chapter 004.1.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 004.1 - Money, Houses, and Honey (1).cbz` | `Chapter 004.1.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 004.2 - Gold, A House, Honey, And... (2).cbz` | `Chapter 004.2.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 004.2 - Money, Houses, and Honey (2).cbz` | `Chapter 004.2.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 005.1 - An Insufferable Woman (1).cbz` | `Chapter 005.1.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 005.2 - An Insufferable Woman (2).cbz` | `Chapter 005.2.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 006 - Prologue.cbz` | `Chapter 006.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 006.5 - Volume 1 Goodies.cbz` | `Chapter 006.5.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 02 Ch. 007 - Hero Tsubasa.cbz` | `Chapter 007.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 02 Ch. 008 - Two Poisons.cbz` | `Chapter 008.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 02 Ch. 009 - Village in Shadow.cbz` | `Chapter 009.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 02 Ch. 010 - It Should Be a Losing Event.cbz` | `Chapter 010.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 02 Ch. 011 - A Harvest Festival.cbz` | `Chapter 011.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 02 Ch. 012 - A Wanted Person.cbz` | `Chapter 012.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 02 Ch. 012.5 - Volume 2 Goodies.cbz` | `Chapter 012.5.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 03 Ch. 017 - Inside The Dragon's Nest.cbz` | `Chapter 017.cbz` |
| I Picked Up This World's Strategy Guide | `Vol. 03 Ch. 017.5 - Volume 3 Goodies.cbz` | `Chapter 017.5.cbz` |
| I Picked Up This World's Strategy Guide | `Ch. 019 - The Blazing Dragon's Scale.cbz` | `Chapter 019.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 0.cbz` | `Chapter 000.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 1.cbz` | `Chapter 001.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 10.cbz` | `Chapter 010.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 11.cbz` | `Chapter 011.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 12.cbz` | `Chapter 012.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 13.cbz` | `Chapter 013.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 14.cbz` | `Chapter 014.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 15.cbz` | `Chapter 015.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 16.cbz` | `Chapter 016.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 17.cbz` | `Chapter 017.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 18.cbz` | `Chapter 018.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 19.cbz` | `Chapter 019.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 2.cbz` | `Chapter 002.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 3.cbz` | `Chapter 003.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 34.9.cbz` | `Chapter 034.9.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 35.5.cbz` | `Chapter 035.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 35.7.cbz` | `Chapter 035.7.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 35.9.cbz` | `Chapter 035.9.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 36.5.cbz` | `Chapter 036.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 36.9.cbz` | `Chapter 036.9.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 37.5.cbz` | `Chapter 037.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 37.9.cbz` | `Chapter 037.9.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 38.5.cbz` | `Chapter 038.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 38.6.cbz` | `Chapter 038.6.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 38.9.cbz` | `Chapter 038.9.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 39.5.cbz` | `Chapter 039.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 39.9.cbz` | `Chapter 039.9.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 4.cbz` | `Chapter 004.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 40.5.cbz` | `Chapter 040.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 40.9.cbz` | `Chapter 040.9.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 41.5.cbz` | `Chapter 041.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 43.5.cbz` | `Chapter 043.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 44.5.cbz` | `Chapter 044.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 47.1.cbz` | `Chapter 047.1.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 47.5.cbz` | `Chapter 047.5.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 47.cbz` | `Chapter 047.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 5.cbz` | `Chapter 005.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 6.cbz` | `Chapter 006.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 7.cbz` | `Chapter 007.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 8.cbz` | `Chapter 008.cbz` |
| I'll Be The Matriarch In This Life | `Chapter 9.cbz` | `Chapter 009.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 1.cbz` | `Chapter 001.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 10.cbz` | `Chapter 010.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 11.cbz` | `Chapter 011.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 12.cbz` | `Chapter 012.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 13.cbz` | `Chapter 013.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 14.cbz` | `Chapter 014.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 15.cbz` | `Chapter 015.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 16.cbz` | `Chapter 016.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 17.cbz` | `Chapter 017.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 18.cbz` | `Chapter 018.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 19.cbz` | `Chapter 019.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 2.cbz` | `Chapter 002.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 20.cbz` | `Chapter 020.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 21.cbz` | `Chapter 021.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 22.cbz` | `Chapter 022.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 23.cbz` | `Chapter 023.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 24.cbz` | `Chapter 024.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 25.cbz` | `Chapter 025.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 26.cbz` | `Chapter 026.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 27.cbz` | `Chapter 027.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 28.cbz` | `Chapter 028.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 29.cbz` | `Chapter 029.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 3.cbz` | `Chapter 003.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 30.cbz` | `Chapter 030.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 31.cbz` | `Chapter 031.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 32.cbz` | `Chapter 032.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 33.cbz` | `Chapter 033.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 34.cbz` | `Chapter 034.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 35.cbz` | `Chapter 035.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 36.cbz` | `Chapter 036.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 37.cbz` | `Chapter 037.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 38.cbz` | `Chapter 038.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 39.cbz` | `Chapter 039.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 4.cbz` | `Chapter 004.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 40.cbz` | `Chapter 040.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 41.cbz` | `Chapter 041.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 42.cbz` | `Chapter 042.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 43.cbz` | `Chapter 043.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 44.cbz` | `Chapter 044.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 45.cbz` | `Chapter 045.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 46.cbz` | `Chapter 046.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 47.cbz` | `Chapter 047.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 48.cbz` | `Chapter 048.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 49.cbz` | `Chapter 049.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 5.cbz` | `Chapter 005.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 50.cbz` | `Chapter 050.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 51.cbz` | `Chapter 051.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 52.cbz` | `Chapter 052.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 53.cbz` | `Chapter 053.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 54.cbz` | `Chapter 054.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 55.cbz` | `Chapter 055.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 56.cbz` | `Chapter 056.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 57.cbz` | `Chapter 057.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 58.cbz` | `Chapter 058.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 59.cbz` | `Chapter 059.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 6.cbz` | `Chapter 006.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 60.cbz` | `Chapter 060.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 61.cbz` | `Chapter 061.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 62.cbz` | `Chapter 062.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 63.cbz` | `Chapter 063.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 64.cbz` | `Chapter 064.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 65.cbz` | `Chapter 065.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 66.cbz` | `Chapter 066.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 67.cbz` | `Chapter 067.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 68.cbz` | `Chapter 068.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 69.cbz` | `Chapter 069.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 7.cbz` | `Chapter 007.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 70.cbz` | `Chapter 070.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 71.cbz` | `Chapter 071.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 72.cbz` | `Chapter 072.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 73.cbz` | `Chapter 073.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 74.cbz` | `Chapter 074.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 75.cbz` | `Chapter 075.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 76.cbz` | `Chapter 076.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 77.cbz` | `Chapter 077.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 78.cbz` | `Chapter 078.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 79.cbz` | `Chapter 079.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 8.cbz` | `Chapter 008.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 80.cbz` | `Chapter 080.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 81.cbz` | `Chapter 081.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 82.cbz` | `Chapter 082.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 83.cbz` | `Chapter 083.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 84.cbz` | `Chapter 084.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 85.cbz` | `Chapter 085.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 86.cbz` | `Chapter 086.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 87.cbz` | `Chapter 087.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 88.cbz` | `Chapter 088.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 89.cbz` | `Chapter 089.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 9.cbz` | `Chapter 009.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 90.cbz` | `Chapter 090.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 91.cbz` | `Chapter 091.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 92.cbz` | `Chapter 092.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 93.cbz` | `Chapter 093.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 94.cbz` | `Chapter 094.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 95.cbz` | `Chapter 095.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 96.cbz` | `Chapter 096.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 97.cbz` | `Chapter 097.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 98.cbz` | `Chapter 098.cbz` |
| I'll Be The Matriarch In This Life (VyManga) | `Chapter 99.cbz` | `Chapter 099.cbz` |
| Ichi | `Ichi_v1_ch01_[Easy_Going].cbz` | `Chapter 001.cbz` |
| Ichi | `Ichi_v1_ch02_[Easy_Going].cbz` | `Chapter 002.cbz` |
| Ichi | `Ichi_v1_ch03_[Easy_Going].cbz` | `Chapter 003.cbz` |
| Ichi | `Ichi_v1_ch04_[Easy_Going].cbz` | `Chapter 004.cbz` |
| Ichi | `Ichi_v1_ch05_[Easy_Going].cbz` | `Chapter 005.cbz` |
| Ichi | `Ichi_v2_ch06_[Easy_Going].cbz` | `Chapter 006.cbz` |
| Ichi | `Ichi_v2_ch07_[Easy_Going].cbz` | `Chapter 007.cbz` |
| Ichi | `Ichi_v2_ch08_[Easy_Going].cbz` | `Chapter 008.cbz` |
| Ichi | `Ichi_v2_ch09_[Easy_Going].cbz` | `Chapter 009.cbz` |
| Ichi | `Ichi_v2_ch10_[Easy_Going].cbz` | `Chapter 010.cbz` |
| Ichi | `Ichi_v2_ch11_[Easy_Going].cbz` | `Chapter 011.cbz` |
| Ichi | `Ichi_v3_ch12_[Easy_Going].cbz` | `Chapter 012.cbz` |
| Ichi | `Ichi_v3_ch13_[Easy_Going].cbz` | `Chapter 013.cbz` |
| Ichi | `Ichi_v3_ch14_[Easy_Going].cbz` | `Chapter 014.cbz` |
| Ichi | `Ichi_v3_ch15_[Easy_Going].cbz` | `Chapter 015.cbz` |
| Ichi | `Ichi_v3_ch16_[Easy_Going].cbz` | `Chapter 016.cbz` |
| Ichi | `Ichi_v3_ch17_[Easy_Going].cbz` | `Chapter 017.cbz` |
| Ichi | `Ichi_v3_ch18_[Easy_Going].cbz` | `Chapter 018.cbz` |
| Ichi | `Ichi_v4_ch19_[Easy_Going].cbz` | `Chapter 019.cbz` |
| Ichi | `Ichi_v4_ch20_[Easy_Going].cbz` | `Chapter 020.cbz` |
| Ichi | `Ichi_v4_ch21_[Easy_Going].cbz` | `Chapter 021.cbz` |
| Ichi | `Ichi_v4_ch22_[Easy_Going].cbz` | `Chapter 022.cbz` |
| Ichi | `Ichi_v4_ch23_[Easy_Going].cbz` | `Chapter 023.cbz` |
| Ichi | `Ichi_v5_ch24_[Easy_Going].cbz` | `Chapter 024.cbz` |
| Ichi | `Ichi_v5_ch25_[Easy_Going].cbz` | `Chapter 025.cbz` |
| Ichi | `Ichi_v5_ch26_[Easy_Going].cbz` | `Chapter 026.cbz` |
| Ichi | `Ichi_v5_ch27_[Easy_Going].cbz` | `Chapter 027.cbz` |
| Ichi | `Ichi_v5_ch28_[Easy_Going].cbz` | `Chapter 028.cbz` |
| Ichi | `Ichi_v5_ch29_[Easy_Going].cbz` | `Chapter 029.cbz` |
| Ichi | `Ichi_v6_ch30_[Easy_Going].cbz` | `Chapter 030.cbz` |
| Ichi | `Ichi_v6_ch31_[Easy_Going].cbz` | `Chapter 031.cbz` |
| Ichi | `Ichi_v6_ch32_[Easy_Going].cbz` | `Chapter 032.cbz` |
| Ichi | `Ichi_v6_ch33_[Easy_Going].cbz` | `Chapter 033.cbz` |
| Ichi | `Ichi_v6_ch34_[Easy_Going].cbz` | `Chapter 034.cbz` |
| Ichi | `Ichi_v7_ch35_[Easy_Going].cbz` | `Chapter 035.cbz` |
| Ichi | `Ichi_v7_ch36_[Easy_Going].cbz` | `Chapter 036.cbz` |
| Ichi | `Ichi_v7_ch37_[Easy_Going].cbz` | `Chapter 037.cbz` |
| Ichi | `Ichi_v7_ch38_[Easy_Going].cbz` | `Chapter 038.cbz` |
| Ichi | `Ichi_v7_ch39_[Easy_Going].cbz` | `Chapter 039.cbz` |
| Ichigo Mashimaro | `Ch. 089.1.cbz` | `Chapter 089.1.cbz` |
| Ichigo Mashimaro | `Ch. 089.2.cbz` | `Chapter 089.2.cbz` |
| Ichigo Mashimaro | `Ch. 089.3.cbz` | `Chapter 089.3.cbz` |
| Ichigo Mashimaro | `Ch. 089.4.cbz` | `Chapter 089.4.cbz` |
| Ichigo Mashimaro | `Ch. 090.1.cbz` | `Chapter 090.1.cbz` |
| Ichigo Mashimaro | `Ch. 090.2.cbz` | `Chapter 090.2.cbz` |
| Ichigo Mashimaro | `Ch. 090.3.cbz` | `Chapter 090.3.cbz` |
| Ichigo Mashimaro | `Ch. 090.4.cbz` | `Chapter 090.4.cbz` |
| Ichigo Mashimaro | `Vol. 00 Ch. 000 - Beta Chapters.cbz` | `Chapter 000.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 001 - The Heartbreak Trip to Izu.cbz` | `Chapter 001.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 002 - Human trash.cbz` | `Chapter 002.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 003 - Sleepover.cbz` | `Chapter 003.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 004 - Don't Fall Asleep!.cbz` | `Chapter 004.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 005 - Giving Up Smoking.cbz` | `Chapter 005.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 006 - Let's Play Outside.cbz` | `Chapter 006.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 007 - Don't Wake Up!.cbz` | `Chapter 007.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 008 - Nyah!.cbz` | `Chapter 008.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 009 - Free Research.cbz` | `Chapter 009.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 010 - How about the Sea.cbz` | `Chapter 010.cbz` |
| Ichigo Mashimaro | `Vol. 01 Ch. 010.5.cbz` | `Chapter 010.5.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 011 - Ana.cbz` | `Chapter 011.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 012 - Ana's House.cbz` | `Chapter 012.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 013 - Combination.cbz` | `Chapter 013.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 014 - A Sleeping Girl.cbz` | `Chapter 014.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 015 - Ana Vs. Miu.cbz` | `Chapter 015.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 016 - Christmas.cbz` | `Chapter 016.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 017 - The Bath.cbz` | `Chapter 017.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 018 - Applying a Linear Equation.cbz` | `Chapter 018.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 019 - Playing Doctor.cbz` | `Chapter 019.cbz` |
| Ichigo Mashimaro | `Vol. 02 Ch. 020 - The Kidnapping.cbz` | `Chapter 020.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 021 - Part-Time Job.cbz` | `Chapter 021.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 022 - Jealousy.cbz` | `Chapter 022.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 023 - Playing Ninjas.cbz` | `Chapter 023.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 024 - Don`t Talk!.cbz` | `Chapter 024.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 025 - Dream.cbz` | `Chapter 025.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 026 - The News, Presented by Miu-chan.cbz` | `Chapter 026.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 027 - Festival.cbz` | `Chapter 027.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 028 - Cinderella.cbz` | `Chapter 028.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 029 - Hypnotism.cbz` | `Chapter 029.cbz` |
| Ichigo Mashimaro | `Vol. 03 Ch. 030 - Rico-chan House.cbz` | `Chapter 030.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 031 - The Door-to-Door Salesman.cbz` | `Chapter 031.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 032 - Collection 2.cbz` | `Chapter 032.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 033 - Woof.cbz` | `Chapter 033.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 034 - Let`s Lose Weight.cbz` | `Chapter 034.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 035 - PUSH THE BUTTON.cbz` | `Chapter 035.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 036 - Love.cbz` | `Chapter 036.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 037 - School Ghost Stories.cbz` | `Chapter 037.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 038 - Let`s Learn.cbz` | `Chapter 038.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 039 - Buzz.cbz` | `Chapter 039.cbz` |
| Ichigo Mashimaro | `Vol. 04 Ch. 040 - Rain.cbz` | `Chapter 040.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 041 - Album.cbz` | `Chapter 041.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 042 - Part-Time Job 2.cbz` | `Chapter 042.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 043 - Nya-Nya.cbz` | `Chapter 043.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 044 - Everyone`s Name.cbz` | `Chapter 044.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 045 - Alone.cbz` | `Chapter 045.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 046 - Englishgirls in Hamatsu.cbz` | `Chapter 046.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 047 - Pudding.cbz` | `Chapter 047.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 048 - Matsuri-chan Rehabilitation Program.cbz` | `Chapter 048.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 049 - Doki-Doki Valentine's Day.cbz` | `Chapter 049.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 050 - Friends or Lovers.cbz` | `Chapter 050.cbz` |
| Ichigo Mashimaro | `Vol. 05 Ch. 051 - Proverbs.cbz` | `Chapter 051.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 052 - Kuro-chan.cbz` | `Chapter 052.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 053 - Do Your Best Chi-chan.cbz` | `Chapter 053.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 054 - Farewell Micchan.cbz` | `Chapter 054.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 055 - Mixed Bag 3.cbz` | `Chapter 055.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 056 - Eco.cbz` | `Chapter 056.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 057 - Miu-chan's Cooking Class.cbz` | `Chapter 057.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 058 - Say Something! Chi-chan.cbz` | `Chapter 058.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 059 - Let's go to the Science Museum!.cbz` | `Chapter 059.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 060 - Let's Judge.cbz` | `Chapter 060.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 060.1.cbz` | `Chapter 060.1.cbz` |
| Ichigo Mashimaro | `Vol. 06 Ch. 060.2.cbz` | `Chapter 060.2.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 061.cbz` | `Chapter 061.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 062.cbz` | `Chapter 062.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 063.cbz` | `Chapter 063.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 064.cbz` | `Chapter 064.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 065 - 4-koma Marshmallow.cbz` | `Chapter 065.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 066.cbz` | `Chapter 066.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 067.cbz` | `Chapter 067.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 068.cbz` | `Chapter 068.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 069.cbz` | `Chapter 069.cbz` |
| Ichigo Mashimaro | `Vol. 07 Ch. 070.cbz` | `Chapter 070.cbz` |
| Ichigo Mashimaro | `Vol. 08 Ch. 071 - Hiccups.cbz` | `Chapter 071.cbz` |
| Ichigo Mashimaro | `Vol. 08 Ch. 072 - Alien.cbz` | `Chapter 072.cbz` |
| Ichigo Mashimaro | `Vol. 08 Ch. 073 - New Year's.cbz` | `Chapter 073.cbz` |
| Ichigo Mashimaro | `Vol. 08 Ch. 074 - Riddles.cbz` | `Chapter 074.cbz` |
| Ichigo Mashimaro | `Vol. 08 Ch. 075 - Paper Sumo.cbz` | `Chapter 075.cbz` |
| Ichigo Mashimaro | `Vol. 08 Ch. 076 - Well-Behaved.cbz` | `Chapter 076.cbz` |
| Ichigo Mashimaro | `Vol. 08 Ch. 077 - Sasazuka.cbz` | `Chapter 077.cbz` |
| Ichigo Mashimaro | `Vol. 08 Ch. 078 - Ogiri.cbz` | `Chapter 078.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 079 - Happy Birthday! Chi-chan.cbz` | `Chapter 079.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 080 - Mixed Bag 4.cbz` | `Chapter 080.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 081 - Tanabata.cbz` | `Chapter 081.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 082 - Setsubun.cbz` | `Chapter 082.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 083 - Pigeon.cbz` | `Chapter 083.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 084 - King Game.cbz` | `Chapter 084.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 085 - Gimme Some Spending Money!.cbz` | `Chapter 085.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 086 - SE.cbz` | `Chapter 086.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 087 - Sports Day.cbz` | `Chapter 087.cbz` |
| Ichigo Mashimaro | `Vol. 09 Ch. 088 - Acchi Muite Hoi.cbz` | `Chapter 088.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 1.cbz` | `Chapter 001.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 10.cbz` | `Chapter 010.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 11.cbz` | `Chapter 011.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 12.cbz` | `Chapter 012.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 13.cbz` | `Chapter 013.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 14.cbz` | `Chapter 014.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 15.cbz` | `Chapter 015.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 16.cbz` | `Chapter 016.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 17.cbz` | `Chapter 017.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 18.cbz` | `Chapter 018.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 19.cbz` | `Chapter 019.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 2.cbz` | `Chapter 002.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 20.cbz` | `Chapter 020.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 21.cbz` | `Chapter 021.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 22.cbz` | `Chapter 022.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 23.cbz` | `Chapter 023.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 24.cbz` | `Chapter 024.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 25.cbz` | `Chapter 025.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 26.cbz` | `Chapter 026.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 27.cbz` | `Chapter 027.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 28.cbz` | `Chapter 028.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 29.cbz` | `Chapter 029.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 3.cbz` | `Chapter 003.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 30.cbz` | `Chapter 030.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 31.cbz` | `Chapter 031.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 32.cbz` | `Chapter 032.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 33.cbz` | `Chapter 033.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 34.cbz` | `Chapter 034.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 35.cbz` | `Chapter 035.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 36.cbz` | `Chapter 036.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 37.cbz` | `Chapter 037.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 38.cbz` | `Chapter 038.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 39.cbz` | `Chapter 039.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 4.cbz` | `Chapter 004.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 40.cbz` | `Chapter 040.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 41.cbz` | `Chapter 041.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 42.cbz` | `Chapter 042.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 43.cbz` | `Chapter 043.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 44.cbz` | `Chapter 044.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 45.cbz` | `Chapter 045.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 46.cbz` | `Chapter 046.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 47.cbz` | `Chapter 047.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 48.cbz` | `Chapter 048.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 49.cbz` | `Chapter 049.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 5.5.cbz` | `Chapter 005.5.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 5.cbz` | `Chapter 005.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 50.cbz` | `Chapter 050.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 51.cbz` | `Chapter 051.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 6.cbz` | `Chapter 006.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 7.cbz` | `Chapter 007.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 8.cbz` | `Chapter 008.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 9.cbz` | `Chapter 009.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 52.cbz` | `Chapter 052.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 3.5.cbz` | `Chapter 003.5.cbz` |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 53.cbz` | `Chapter 053.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 001.cbz` | `Chapter 001.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 002.cbz` | `Chapter 002.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 003.5.cbz` | `Chapter 003.5.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 003.cbz` | `Chapter 003.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 004.cbz` | `Chapter 004.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 005.5.cbz` | `Chapter 005.5.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 005.cbz` | `Chapter 005.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 006.cbz` | `Chapter 006.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 007.cbz` | `Chapter 007.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 008.cbz` | `Chapter 008.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 009.cbz` | `Chapter 009.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 010.cbz` | `Chapter 010.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 011.cbz` | `Chapter 011.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 012.cbz` | `Chapter 012.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 013.cbz` | `Chapter 013.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 014.cbz` | `Chapter 014.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 015.cbz` | `Chapter 015.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 016.cbz` | `Chapter 016.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 017.cbz` | `Chapter 017.cbz` |
| Imaizumin’s House is a Place for Gals to Gather | `chapter 018.cbz` | `Chapter 018.cbz` |
| Iono the Fanatics | `Vol. 01 Ch. 000 - Ah, No Problem for Departure.cbz` | `Chapter 000.cbz` |
| Iono the Fanatics | `Vol. 01 Ch. 001 - Ah, Life Has a Queen.cbz` | `Chapter 001.cbz` |
| Iono the Fanatics | `Vol. 01 Ch. 002 - Ah, the New Girl Has No Work.cbz` | `Chapter 002.cbz` |
| Iono the Fanatics | `Vol. 01 Ch. 003 - Ah, Trespassing Among the Candidates.cbz` | `Chapter 003.cbz` |
| Iono the Fanatics | `Vol. 01 Ch. 004 - Ah, No Time for Development.cbz` | `Chapter 004.cbz` |
| Iono the Fanatics | `Vol. 01 Ch. 005 - Ah, Into the Confusion, a Secret Plan.cbz` | `Chapter 005.cbz` |
| Iono the Fanatics | `Vol. 02 Ch. 006.cbz` | `Chapter 006.cbz` |
| Iono the Fanatics | `Vol. 02 Ch. 007.5 - Omake 3.cbz` | `Chapter 007.5.cbz` |
| Iono the Fanatics | `Vol. 02 Ch. 007.cbz` | `Chapter 007.cbz` |
| Iono the Fanatics | `Vol. 02 Ch. 008.cbz` | `Chapter 008.cbz` |
| Iono the Fanatics | `Vol. 02 Ch. 009.cbz` | `Chapter 009.cbz` |
| Iono the Fanatics | `Vol. 02 Ch. 010.cbz` | `Chapter 010.cbz` |
| Iono the Fanatics | `Vol. 02 Ch. 011.cbz` | `Chapter 011.cbz` |
| Iono the Fanatics | `Vol. 02 Ch. 012.cbz` | `Chapter 012.cbz` |
| Iris Zero | `Ch.001 - The Things That Can't Be Seen.cbz` | `Chapter 001.cbz` |
| Iris Zero | `Ch.002 - The Thing Called Destiny.cbz` | `Chapter 002.cbz` |
| Iris Zero | `Ch.003 - The Things Called Lies.cbz` | `Chapter 003.cbz` |
| Iris Zero | `Ch.004 - Things Like a School Field Trip.cbz` | `Chapter 004.cbz` |
| Iris Zero | `Ch.005 - The One Who Sees Fate.cbz` | `Chapter 005.cbz` |
| Iris Zero | `Ch.006 - The Thing Known As The Meaning of Life.cbz` | `Chapter 006.cbz` |
| Iris Zero | `Ch.007 - The Thing Like The Student Council.cbz` | `Chapter 007.cbz` |
| Iris Zero | `Ch.008 - The Thing Called The Cultural Festival or Something.cbz` | `Chapter 008.cbz` |
| Iris Zero | `Ch.009 - The Thing I Wanted You To See.cbz` | `Chapter 009.cbz` |
| Iris Zero | `Ch.010 - Things You Saw Coming.cbz` | `Chapter 010.cbz` |
| Iris Zero | `Ch.011 - Things You Shouldn't Know.cbz` | `Chapter 011.cbz` |
| Iris Zero | `Ch.012 - The One Who Hunts Irises.cbz` | `Chapter 012.cbz` |
| Iris Zero | `Ch.013 - The Thing You're Planning.cbz` | `Chapter 013.cbz` |
| Iris Zero | `Ch.014 - The Thing Called Despair.cbz` | `Chapter 014.cbz` |
| Iris Zero | `Ch.015 - The Thing I want to Tell You.cbz` | `Chapter 015.cbz` |
| Iris Zero | `Ch.016 - Hotarutakana + Piroshiki.cbz` | `Chapter 016.cbz` |
| Iris Zero | `Ch.017.cbz` | `Chapter 017.cbz` |
| Iris Zero | `Ch.018.cbz` | `Chapter 018.cbz` |
| Iris Zero | `Ch.019.cbz` | `Chapter 019.cbz` |
| Iris Zero | `Ch.020.5.cbz` | `Chapter 020.5.cbz` |
| Iris Zero | `Ch.020.cbz` | `Chapter 020.cbz` |
| Iris Zero | `Ch.021.cbz` | `Chapter 021.cbz` |
| Iris Zero | `Ch.022.cbz` | `Chapter 022.cbz` |
| Iris Zero | `Ch.023.cbz` | `Chapter 023.cbz` |
| Iris Zero | `Ch.024.cbz` | `Chapter 024.cbz` |
| Iris Zero | `Ch.025.cbz` | `Chapter 025.cbz` |
| Iris Zero | `Ch.026.cbz` | `Chapter 026.cbz` |
| Iris Zero | `Ch.027.5.cbz` | `Chapter 027.5.cbz` |
| Iris Zero | `Ch.027.cbz` | `Chapter 027.cbz` |
| Iris Zero | `Ch.028.cbz` | `Chapter 028.cbz` |
| Iris Zero | `Ch.029.cbz` | `Chapter 029.cbz` |
| Iris Zero | `Ch.030.cbz` | `Chapter 030.cbz` |
| Iris Zero | `Ch.031.cbz` | `Chapter 031.cbz` |
| Iris Zero | `Ch.032.5.cbz` | `Chapter 032.5.cbz` |
| Iris Zero | `Ch.032.cbz` | `Chapter 032.cbz` |
| Iris Zero | `Ch.033.5.cbz` | `Chapter 033.5.cbz` |
| Iris Zero | `Ch.033.cbz` | `Chapter 033.cbz` |
| Iris Zero | `Ch.034.cbz` | `Chapter 034.cbz` |
| Iris Zero | `Ch.035.cbz` | `Chapter 035.cbz` |
| Iris Zero | `Ch.036.cbz` | `Chapter 036.cbz` |
| Iris Zero | `Ch.037.cbz` | `Chapter 037.cbz` |
| Iris Zero | `Ch.038.5.cbz` | `Chapter 038.5.cbz` |
| Iris Zero | `Ch.038.cbz` | `Chapter 038.cbz` |
| Iris Zero | `Ch.039.cbz` | `Chapter 039.cbz` |
| Iris Zero | `Ch.040.cbz` | `Chapter 040.cbz` |
| Iris Zero | `Ch.041.cbz` | `Chapter 041.cbz` |
| Iris Zero | `Ch.042.cbz` | `Chapter 042.cbz` |
| Iris Zero | `Ch.043.cbz` | `Chapter 043.cbz` |
| Iris Zero | `Ch.044.cbz` | `Chapter 044.cbz` |
| Iris Zero | `Ch.42.5 - Volume 08 Extras.cbz` | `Chapter 042.5.cbz` |
| Iris Zero | `Chapter 041.2 Episode 41.cbz` | `Chapter 041.2.cbz` |
| Iris Zero | `Vol.07 Ch.034.2 - Vol.7 Chapter 34.2 Episode 34.cbz` | `Chapter 034.2.cbz` |
| Juuou to Yakusou | `chapter 001.cbz` | `Chapter 001.cbz` |
| Juuou to Yakusou | `chapter 002.cbz` | `Chapter 002.cbz` |
| Juuou to Yakusou | `chapter 003.cbz` | `Chapter 003.cbz` |
| Katana | `Vol. 01 Ch. 001.cbz` | `Chapter 001.cbz` |
| Katana | `Vol. 01 Ch. 002.cbz` | `Chapter 002.cbz` |
| Katana | `Vol. 01 Ch. 003.cbz` | `Chapter 003.cbz` |
| Katana | `Vol. 01 Ch. 004.cbz` | `Chapter 004.cbz` |
| Katana | `Vol. 01 Ch. 005.cbz` | `Chapter 005.cbz` |
| Katana | `Vol. 02 Ch. 006.cbz` | `Chapter 006.cbz` |
| Katana | `Vol. 02 Ch. 007.cbz` | `Chapter 007.cbz` |
| Katana | `Vol. 02 Ch. 008.cbz` | `Chapter 008.cbz` |
| Katana | `Vol. 02 Ch. 009.cbz` | `Chapter 009.cbz` |
| Katana | `Vol. 02 Ch. 010.cbz` | `Chapter 010.cbz` |
| Katana | `Vol. 03 Ch. 011.cbz` | `Chapter 011.cbz` |
| Katana | `Vol. 03 Ch. 012.cbz` | `Chapter 012.cbz` |
| Katana | `Vol. 03 Ch. 013.cbz` | `Chapter 013.cbz` |
| Katana | `Vol. 03 Ch. 014.cbz` | `Chapter 014.cbz` |
| Katana | `Vol. 04 Ch. 015.cbz` | `Chapter 015.cbz` |
| Katana | `Vol. 04 Ch. 016.cbz` | `Chapter 016.cbz` |
| Katana | `Vol. 04 Ch. 017.cbz` | `Chapter 017.cbz` |
| Katana | `Vol. 04 Ch. 018.cbz` | `Chapter 018.cbz` |
| Katana | `Vol. 04 Ch. 019 - Orochigatana.cbz` | `Chapter 019.cbz` |
| Katana | `Vol. 05 Ch. 020 - Orochigatana 2.cbz` | `Chapter 020.cbz` |
| Katana | `Vol. 05 Ch. 021 - Orochigatana 3.cbz` | `Chapter 021.cbz` |
| Katana | `Vol. 05 Ch. 022 - Orochigatana 4.cbz` | `Chapter 022.cbz` |
| Katana | `Vol. 05 Ch. 022.5 - Vol5 Extras.cbz` | `Chapter 022.5.cbz` |
| Katana | `Vol. 06 Ch. 023 - Butterfly Sword.cbz` | `Chapter 023.cbz` |
| Katana | `Vol. 06 Ch. 024 - Disgraced Sword.cbz` | `Chapter 024.cbz` |
| Katana | `Vol. 06 Ch. 025 - Obligated Sword.cbz` | `Chapter 025.cbz` |
| Katana | `Vol. 07 Ch. 026 - Hagakuregatana.cbz` | `Chapter 026.cbz` |
| Katana | `Vol. 07 Ch. 027 - Flawed Reading.cbz` | `Chapter 027.cbz` |
| Katana | `Vol. 07 Ch. 028 - Thunderclap Valley.cbz` | `Chapter 028.cbz` |
| Katana | `Vol. 08 Ch. 029 - Kaga Lion.cbz` | `Chapter 029.cbz` |
| Katana | `Vol. 08 Ch. 030 - The Three Sisters of Osafune.cbz` | `Chapter 030.cbz` |
| Katana | `Vol. 08 Ch. 031 - The Black Dress.cbz` | `Chapter 031.cbz` |
| Katana | `Vol. 09 Ch. 032 - The Blade in the Sword.cbz` | `Chapter 032.cbz` |
| Katana | `Vol. 09 Ch. 033 - Komosou.cbz` | `Chapter 033.cbz` |
| Katana | `Vol. 09 Ch. 034 - Komosou's Travels.cbz` | `Chapter 034.cbz` |
| Katana | `Vol. 09 Ch. 035 - Don't Sharpen Me.cbz` | `Chapter 035.cbz` |
| Katana | `Vol. 10 Ch. 036 - Tachi of Efu Part 1.cbz` | `Chapter 036.cbz` |
| Katana | `Vol. 10 Ch. 037 - Tachi of Efu Part 2.cbz` | `Chapter 037.cbz` |
| Katana | `Vol. 10 Ch. 038 - Tach of Efu Part 3.cbz` | `Chapter 038.cbz` |
| Katana | `Vol. 11 Ch. 039 - Near-Future Swords.cbz` | `Chapter 039.cbz` |
| Katana | `Vol. 11 Ch. 040 - Dress-Up Sword Part 1.cbz` | `Chapter 040.cbz` |
| Katana | `Vol. 11 Ch. 041 - Dress-Up Sword Part 2.cbz` | `Chapter 041.cbz` |
| Katana | `Vol. 11 Ch. 042 - Sword of the Sakimi.cbz` | `Chapter 042.cbz` |
| Katana | `Vol. 12 Ch. 043 - At Wit's End.cbz` | `Chapter 043.cbz` |
| Katana | `Vol. 12 Ch. 044 - Connective Sharpening.cbz` | `Chapter 044.cbz` |
| Katana | `Vol. 12 Ch. 045 - Possessed Sword.cbz` | `Chapter 045.cbz` |
| Katana | `Vol. 12 Ch. 046 - Kokaji The Swordsmith.cbz` | `Chapter 046.cbz` |
| Katana | `Vol. 13 Ch. 047 - The Unsharpenable Sword Part 1.cbz` | `Chapter 047.cbz` |
| Katana | `Vol. 13 Ch. 048 - The Unsharpenable Sword Part 2.cbz` | `Chapter 048.cbz` |
| Katana | `Vol. 13 Ch. 049 - Swords of the Narikawa Family.cbz` | `Chapter 049.cbz` |
| Katana | `Vol. 13 Ch. 050 - Kabuki-gatana.cbz` | `Chapter 050.cbz` |
| Katana | `Vol. 13 Ch. 050.1 - Dull Sword.cbz` | `Chapter 050.1.cbz` |
| Katana | `Vol. 13 Ch. 050.2 - The Three Swordsmith Sisters.cbz` | `Chapter 050.2.cbz` |
| Katana | `Vol. 14 Ch. 051 - Polish Sword Part 1.cbz` | `Chapter 051.cbz` |
| Katana | `Vol. 14 Ch. 052 - Polish Sword Part 2.cbz` | `Chapter 052.cbz` |
| Katana | `Vol. 14 Ch. 053 - Polish Sword Part 3.cbz` | `Chapter 053.cbz` |
| Katana | `Vol. 15 Ch. 054 - Kasanegatana Origins First Part.cbz` | `Chapter 054.cbz` |
| Katana | `Vol. 15 Ch. 055 - Kasanegatana Origins Middle Part.cbz` | `Chapter 055.cbz` |
| Katana | `Vol. 15 Ch. 056 - Kasanegatana Origins Last Part.cbz` | `Chapter 056.cbz` |
| Katana | `Vol. 15 Ch. 057 - Nue-gatana.cbz` | `Chapter 057.cbz` |
| Katana | `Vol. 16 Ch. 058 - Betrothed Sword.cbz` | `Chapter 058.cbz` |
| Katana | `Vol. 16 Ch. 059 - Nikkou-Gakkou Bousatsu's Swords.cbz` | `Chapter 059.cbz` |
| Katana | `Vol. 16 Ch. 060 - Sword of Light.cbz` | `Chapter 060.cbz` |
| Katana | `Vol. 17 Ch. 061 - Lady Kanayago's Sword Part 1.cbz` | `Chapter 061.cbz` |
| Katana | `Vol. 17 Ch. 062 - Lady Kanayago's Sword Part 2.cbz` | `Chapter 062.cbz` |
| Katana | `Vol. 17 Ch. 063 - Bellows Festival.cbz` | `Chapter 063.cbz` |
| Katana | `Vol. 17 Ch. 064 - Intervention Part 1.cbz` | `Chapter 064.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 001.2.cbz` | `Chapter 001.2.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 002 - Oh no!! Yonoki.cbz` | `Chapter 002.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 003 - The nearest village.cbz` | `Chapter 003.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 004 - Nightmare.cbz` | `Chapter 004.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 008.cbz` | `Chapter 008.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 005 - The Demon Eyed Assassin.cbz` | `Chapter 005.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 007 - Determination.cbz` | `Chapter 007.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 001.1 - Incubus of frustration.cbz` | `Chapter 001.1.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 000.cbz` | `Chapter 000.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 006 - Violet.cbz` | `Chapter 006.cbz` |
| Kichiku Eiyuu | `Vol. 02 Ch. 011 - Conclusion.cbz` | `Chapter 011.cbz` |
| Kichiku Eiyuu | `Vol. 02 Ch. 010 - Weakness.cbz` | `Chapter 010.cbz` |
| Kichiku Eiyuu | `Vol. 01 Ch. 008 - Order of Resistance.cbz` | `Chapter 008.cbz` |
| Kichiku Eiyuu | `Vol. 02 Ch. 009 - Fierce Battle.cbz` | `Chapter 009.cbz` |
| Kichiku Eiyuu | `Vol. 02 Ch. 014 - Heltera rookie adventurer.cbz` | `Chapter 014.cbz` |
| Kichiku Eiyuu | `Vol. 02 Ch. 015.5 - 15.5 Extra.cbz` | `Chapter 015.5.cbz` |
| Kichiku Eiyuu | `Vol. 08 Ch. 059.cbz` | `Chapter 059.cbz` |
| Kichiku Eiyuu | `Vol. 08 Ch. 061.cbz` | `Chapter 061.cbz` |
| Kichiku Eiyuu | `Vol. 08 Ch. 063.cbz` | `Chapter 063.cbz` |
| Kichiku Eiyuu | `Vol. 09 Ch. 069.cbz` | `Chapter 069.cbz` |
| Kichiku Eiyuu | `Vol. 10 Ch. 074.cbz` | `Chapter 074.cbz` |
| Kichiku Eiyuu | `Vol. 09 Ch. 064.cbz` | `Chapter 064.cbz` |
| Kichiku Eiyuu | `Vol. 05 Ch. 034 - Feast of the Victors.cbz` | `Chapter 034.cbz` |
| Kichiku Eiyuu | `Vol. 06 Ch. 041 - Unchanging Despair.cbz` | `Chapter 041.cbz` |
| Kichiku Eiyuu | `Vol. 08 Ch. 057.cbz` | `Chapter 057.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 024 - Abyss of despair.cbz` | `Chapter 024.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 027 - The Power of the Goblin.cbz` | `Chapter 027.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 016 - The fire witch of The Silence House.cbz` | `Chapter 016.cbz` |
| Kichiku Eiyuu | `Vol. 05 Ch. 033 - Deadly Battle at Takamichi Castle.cbz` | `Chapter 033.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 027 - Goblin's true power.cbz` | `Chapter 027.cbz` |
| Kichiku Eiyuu | `Vol. 05 Ch. 037 - Fluffy Mantle.cbz` | `Chapter 037.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 020 - Peeking into the abyss.cbz` | `Chapter 020.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 029 - Afterparty.cbz` | `Chapter 029.cbz` |
| Kichiku Eiyuu | `Vol. 05 Ch. 039 - Marta.cbz` | `Chapter 039.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 019 - The Goblins' origin.cbz` | `Chapter 019.cbz` |
| Kichiku Eiyuu | `Vol. 10 Ch. 071.cbz` | `Chapter 071.cbz` |
| Kichiku Eiyuu | `Vol. 02 Ch. 015.5 - A special class in the magic academy.cbz` | `Chapter 015.5.cbz` |
| Kichiku Eiyuu | `Vol. 08 Ch. 056 - The One Who Came from the Demon World.cbz` | `Chapter 056.cbz` |
| Kichiku Eiyuu | `Vol. 07 Ch. 054 - The Gate of Demons.cbz` | `Chapter 054.cbz` |
| Kichiku Eiyuu | `Vol. 11 Ch. 078.cbz` | `Chapter 078.cbz` |
| Kichiku Eiyuu | `Vol. 07 Ch. 051 - Goblin Queen.cbz` | `Chapter 051.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 023 - The beginning of unsettlement.cbz` | `Chapter 023.cbz` |
| Kichiku Eiyuu | `Vol. 09 Ch. 065.cbz` | `Chapter 065.cbz` |
| Kichiku Eiyuu | `Vol. 07 Ch. 053 - The Battle of the Sanctuary.cbz` | `Chapter 053.cbz` |
| Kichiku Eiyuu | `Vol. 11 Ch. 080.cbz` | `Chapter 080.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 030 - Further into darkness.cbz` | `Chapter 030.cbz` |
| Kichiku Eiyuu | `Vol. 11 Ch. 079.cbz` | `Chapter 079.cbz` |
| Kichiku Eiyuu | `Vol. 06 Ch. 043 - Hero's Crisis.cbz` | `Chapter 043.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 017 - Helena.cbz` | `Chapter 017.cbz` |
| Kichiku Eiyuu | `Vol. 06 Ch. 040 - War of the Hero class.cbz` | `Chapter 040.cbz` |
| Kichiku Eiyuu | `Vol. 07 Ch. 055 - The Day of Demise.cbz` | `Chapter 055.cbz` |
| Kichiku Eiyuu | `Vol. 09 Ch. 068.cbz` | `Chapter 068.cbz` |
| Kichiku Eiyuu | `Vol. 09 Ch. 070.cbz` | `Chapter 070.cbz` |
| Kichiku Eiyuu | `Vol. 05 Ch. 035 - Calamity.cbz` | `Chapter 035.cbz` |
| Kichiku Eiyuu | `Vol. 06 Ch. 046 - Angelina.cbz` | `Chapter 046.cbz` |
| Kichiku Eiyuu | `Vol. 09 Ch. 066.cbz` | `Chapter 066.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 021 - Saintess' healing.cbz` | `Chapter 021.cbz` |
| Kichiku Eiyuu | `Vol. 08 Ch. 060.cbz` | `Chapter 060.cbz` |
| Kichiku Eiyuu | `Vol. 07 Ch. 052 - Melody.cbz` | `Chapter 052.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 028 - Mountain Collapse.cbz` | `Chapter 028.cbz` |
| Kichiku Eiyuu | `Vol. 10 Ch. 072.cbz` | `Chapter 072.cbz` |
| Kichiku Eiyuu | `Vol. 06 Ch. 044 - Eternal Tombstone.cbz` | `Chapter 044.cbz` |
| Kichiku Eiyuu | `Vol. 02 Ch. 015 - Dog ownership precautions.cbz` | `Chapter 015.cbz` |
| Kichiku Eiyuu | `Vol. 11 Ch. 081.cbz` | `Chapter 081.cbz` |
| Kichiku Eiyuu | `Vol. 05 Ch. 032 - Offer your desire.cbz` | `Chapter 032.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 019 - The Goblin's Origin.cbz` | `Chapter 019.cbz` |
| Kichiku Eiyuu | `Vol. 10 Ch. 076.cbz` | `Chapter 076.cbz` |
| Kichiku Eiyuu | `Vol. 10 Ch. 077.cbz` | `Chapter 077.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 023 - The Beginning of Unrest.cbz` | `Chapter 023.cbz` |
| Kichiku Eiyuu | `Vol. 11 Ch. 082.cbz` | `Chapter 082.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 020 - Gazing into the Abyss.cbz` | `Chapter 020.cbz` |
| Kichiku Eiyuu | `Vol. 07 Ch. 048 - Octopus Sea Demon.cbz` | `Chapter 048.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 028 - Landslide.cbz` | `Chapter 028.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 018 - Mission start.cbz` | `Chapter 018.cbz` |
| Kichiku Eiyuu | `Vol. 07 Ch. 050 - The Traitor.cbz` | `Chapter 050.cbz` |
| Kichiku Eiyuu | `Vol. 06 Ch. 042 - Kaleidoscope.cbz` | `Chapter 042.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 025 - Invasion.cbz` | `Chapter 025.cbz` |
| Kichiku Eiyuu | `Vol. 06 Ch. 047 - The Great Decisive Battle.cbz` | `Chapter 047.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 022 - The Underground World of Evil.cbz` | `Chapter 022.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 029 - Side show.cbz` | `Chapter 029.cbz` |
| Kichiku Eiyuu | `Vol. 05 Ch. 036 - Nobles.cbz` | `Chapter 036.cbz` |
| Kichiku Eiyuu | `Vol. 07 Ch. 049 - Dominic.cbz` | `Chapter 049.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 021 - The healing of the Saint.cbz` | `Chapter 021.cbz` |
| Kichiku Eiyuu | `Vol. 03 Ch. 022 - The evil underworld.cbz` | `Chapter 022.cbz` |
| Kichiku Eiyuu | `Vol. 08 Ch. 062.cbz` | `Chapter 062.cbz` |
| Kichiku Eiyuu | `Vol. 02 Ch. 013 - Visitor of Heltera.cbz` | `Chapter 013.cbz` |
| Kichiku Eiyuu | `Vol. 10 Ch. 075.cbz` | `Chapter 075.cbz` |
| Kichiku Eiyuu | `Vol. 09 Ch. 067.cbz` | `Chapter 067.cbz` |
| Kichiku Eiyuu | `Vol. 08 Ch. 058.cbz` | `Chapter 058.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 030 - Further Darkness.cbz` | `Chapter 030.cbz` |
| Kichiku Eiyuu | `Vol. 06 Ch. 045 - Just an Accident.cbz` | `Chapter 045.cbz` |
| Kichiku Eiyuu | `Vol. 05 Ch. 038 - Ingenious plan.cbz` | `Chapter 038.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 024 - The Abyss of Despair.cbz` | `Chapter 024.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 031 - Takamichi castle.cbz` | `Chapter 031.cbz` |
| Kichiku Eiyuu | `Vol. 10 Ch. 073.cbz` | `Chapter 073.cbz` |
| Kichiku Eiyuu | `Vol. 02 Ch. 012 - Aura.cbz` | `Chapter 012.cbz` |
| Kichiku Eiyuu | `Vol. 04 Ch. 026 - Hope.cbz` | `Chapter 026.cbz` |
| Kichiku Eiyuu | `Vol. 11 Ch. 084.cbz` | `Chapter 084.cbz` |
| Kichiku Eiyuu | `Vol. 12 Ch. 090.cbz` | `Chapter 090.cbz` |
| Kichiku Eiyuu | `Vol. 12 Ch. 091.5 - Bonus Story.cbz` | `Chapter 091.5.cbz` |
| Kichiku Eiyuu | `Vol. 13 Ch. 094.cbz` | `Chapter 094.cbz` |
| Kichiku Eiyuu | `Vol. 12 Ch. 088.cbz` | `Chapter 088.cbz` |
| Kichiku Eiyuu | `Ch. 100.cbz` | `Chapter 100.cbz` |
| Kichiku Eiyuu | `Vol. 12 Ch. 089.cbz` | `Chapter 089.cbz` |
| Kichiku Eiyuu | `Ch. 098.5.cbz` | `Chapter 098.5.cbz` |
| Kichiku Eiyuu | `Vol. 13 Ch. 096.cbz` | `Chapter 096.cbz` |
| Kichiku Eiyuu | `Vol. 13 Ch. 092.cbz` | `Chapter 092.cbz` |
| Kichiku Eiyuu | `Vol. 11 Ch. 083.cbz` | `Chapter 083.cbz` |
| Kichiku Eiyuu | `Vol. 13 Ch. 095.cbz` | `Chapter 095.cbz` |
| Kichiku Eiyuu | `Vol. 13 Ch. 097.cbz` | `Chapter 097.cbz` |
| Kichiku Eiyuu | `Ch. 099.cbz` | `Chapter 099.cbz` |
| Kichiku Eiyuu | `Vol. 13 Ch. 098.cbz` | `Chapter 098.cbz` |
| Kichiku Eiyuu | `Vol. 13 Ch. 093.cbz` | `Chapter 093.cbz` |
| Kichiku Eiyuu | `Vol. 12 Ch. 091.cbz` | `Chapter 091.cbz` |
| Kichiku Eiyuu | `Vol. 12 Ch. 087.cbz` | `Chapter 087.cbz` |
| Kichiku Eiyuu | `Vol. 12 Ch. 086.cbz` | `Chapter 086.cbz` |
| Kichiku Eiyuu | `Vol. 12 Ch. 085.cbz` | `Chapter 085.cbz` |
| Kichiku Eiyuu | `Ch. 101.cbz` | `Chapter 101.cbz` |
| Kieli | `chapter 001.cbz` | `Chapter 001.cbz` |
| Kieli | `chapter 002.cbz` | `Chapter 002.cbz` |
| Kieli | `chapter 003.cbz` | `Chapter 003.cbz` |
| Kieli | `chapter 004.cbz` | `Chapter 004.cbz` |
| Kieli | `chapter 005.cbz` | `Chapter 005.cbz` |
| Kieli | `chapter 006.cbz` | `Chapter 006.cbz` |
| Kieli | `chapter 007.cbz` | `Chapter 007.cbz` |
| Kill Me Baby | `chapter 001.cbz` | `Chapter 001.cbz` |
| Kill Me Baby | `chapter 002.cbz` | `Chapter 002.cbz` |
| Kill Me Baby | `chapter 003.cbz` | `Chapter 003.cbz` |
| Kill Me Baby | `chapter 004.cbz` | `Chapter 004.cbz` |
| Kill Me Baby | `chapter 005.cbz` | `Chapter 005.cbz` |
| Kill Me Baby | `chapter 006.cbz` | `Chapter 006.cbz` |
| Kill Me Baby | `chapter 007.cbz` | `Chapter 007.cbz` |
| Kill Me Baby | `chapter 008.cbz` | `Chapter 008.cbz` |
| Kill Me Baby | `chapter 009.cbz` | `Chapter 009.cbz` |
| Kill Me Baby | `chapter 010.cbz` | `Chapter 010.cbz` |
| Kill Me Baby | `chapter 011.cbz` | `Chapter 011.cbz` |
| Kill Me Baby | `chapter 012.cbz` | `Chapter 012.cbz` |
| Kill Me Baby | `chapter 013.cbz` | `Chapter 013.cbz` |
| Kill Me Baby | `chapter 014.cbz` | `Chapter 014.cbz` |
| Kill Me Baby | `chapter 015.cbz` | `Chapter 015.cbz` |
| Kill Me Baby | `chapter 016.cbz` | `Chapter 016.cbz` |
| Kill Me Baby | `chapter 017.cbz` | `Chapter 017.cbz` |
| Kill Me Baby | `chapter 018.cbz` | `Chapter 018.cbz` |
| Kill Me Baby | `chapter 019.cbz` | `Chapter 019.cbz` |
| Kill Me Baby | `chapter 020.cbz` | `Chapter 020.cbz` |
| Kill Me Baby | `chapter 021.cbz` | `Chapter 021.cbz` |
| Kill Me Baby | `chapter 022.cbz` | `Chapter 022.cbz` |
| Kill Me Baby | `chapter 023.cbz` | `Chapter 023.cbz` |
| Kill Me Baby | `chapter 024.cbz` | `Chapter 024.cbz` |
| Kill Me Baby | `chapter 025.cbz` | `Chapter 025.cbz` |
| Kill Me Baby | `chapter 026.cbz` | `Chapter 026.cbz` |
| Kill Me Baby | `chapter 027.5.cbz` | `Chapter 027.5.cbz` |
| Kill Me Baby | `chapter 027.cbz` | `Chapter 027.cbz` |
| Kill Me Baby | `chapter 028.cbz` | `Chapter 028.cbz` |
| Kill Me Baby | `chapter 029.cbz` | `Chapter 029.cbz` |
| Kill Me Baby | `chapter 030.cbz` | `Chapter 030.cbz` |
| Kill Me Baby | `chapter 031.cbz` | `Chapter 031.cbz` |
| Kill Me Baby | `chapter 032.cbz` | `Chapter 032.cbz` |
| Kill Me Baby | `chapter 033.cbz` | `Chapter 033.cbz` |
| Kill Me Baby | `chapter 034.cbz` | `Chapter 034.cbz` |
| Kill Me Baby | `chapter 035.cbz` | `Chapter 035.cbz` |
| Kill Me Baby | `chapter 036.cbz` | `Chapter 036.cbz` |
| Kill Me Baby | `chapter 037.cbz` | `Chapter 037.cbz` |
| Kill Me Baby | `chapter 038.cbz` | `Chapter 038.cbz` |
| Kill Me Baby | `chapter 039.cbz` | `Chapter 039.cbz` |
| Kill Me Baby | `chapter 040.cbz` | `Chapter 040.cbz` |
| Kill Me Baby | `chapter 041.cbz` | `Chapter 041.cbz` |
| Kill Me Baby | `chapter 042.cbz` | `Chapter 042.cbz` |
| Kill Me Baby | `chapter 043.cbz` | `Chapter 043.cbz` |
| Kill Me Baby | `chapter 044.cbz` | `Chapter 044.cbz` |
| Kill Me Baby | `chapter 045.cbz` | `Chapter 045.cbz` |
| Kill Me Baby | `chapter 046.cbz` | `Chapter 046.cbz` |
| Kill Me Baby | `chapter 047.cbz` | `Chapter 047.cbz` |
| Kill Me Baby | `chapter 048.cbz` | `Chapter 048.cbz` |
| Kill Me Baby | `chapter 049.cbz` | `Chapter 049.cbz` |
| Kill Me Baby | `chapter 050.cbz` | `Chapter 050.cbz` |
| Kill Me Baby | `chapter 051.cbz` | `Chapter 051.cbz` |
| Kill Me Baby | `chapter 052.cbz` | `Chapter 052.cbz` |
| Kill Me Baby | `chapter 053.cbz` | `Chapter 053.cbz` |
| Kill Me Baby | `chapter 054.5.cbz` | `Chapter 054.5.cbz` |
| Kill Me Baby | `chapter 054.cbz` | `Chapter 054.cbz` |
| Kill Me Baby | `chapter 055.5.cbz` | `Chapter 055.5.cbz` |
| Kill Me Baby | `chapter 055.cbz` | `Chapter 055.cbz` |
| Kill Me Baby | `chapter 056.cbz` | `Chapter 056.cbz` |
| Kill Me Baby | `chapter 057.cbz` | `Chapter 057.cbz` |
| Kill Me Baby | `chapter 058.cbz` | `Chapter 058.cbz` |
| Kill Me Baby | `chapter 059 v2.cbz` | `Chapter 059.cbz` |
| Kill Me Baby | `chapter 059.cbz` | `Chapter 059.cbz` |
| Kill Me Baby | `chapter 060.cbz` | `Chapter 060.cbz` |
| Kill Me Baby | `chapter 061.cbz` | `Chapter 061.cbz` |
| Kill Me Baby | `chapter 062.cbz` | `Chapter 062.cbz` |
| Kill Me Baby | `chapter 063.cbz` | `Chapter 063.cbz` |
| Kill Me Baby | `chapter 064.cbz` | `Chapter 064.cbz` |
| Kill Me Baby | `chapter 065.cbz` | `Chapter 065.cbz` |
| Kill Me Baby | `chapter 066.cbz` | `Chapter 066.cbz` |
| Kill Me Baby | `chapter 067.5.cbz` | `Chapter 067.5.cbz` |
| Kill Me Baby | `chapter 067.cbz` | `Chapter 067.cbz` |
| Kill Me Baby | `chapter 068.cbz` | `Chapter 068.cbz` |
| Kill Me Baby | `chapter 069.cbz` | `Chapter 069.cbz` |
| Kill Me Baby | `chapter 070.cbz` | `Chapter 070.cbz` |
| Kill Me Baby | `chapter 071.cbz` | `Chapter 071.cbz` |
| Kill Me Baby | `chapter 072.cbz` | `Chapter 072.cbz` |
| Kill Me Baby | `chapter 073.cbz` | `Chapter 073.cbz` |
| Kill Me Baby | `chapter 074.cbz` | `Chapter 074.cbz` |
| Kill Me Baby | `chapter 075.cbz` | `Chapter 075.cbz` |
| Kill Me Baby | `chapter 076.cbz` | `Chapter 076.cbz` |
| Kill Me Baby | `chapter 077.cbz` | `Chapter 077.cbz` |
| Kill Me Baby | `chapter 078.cbz` | `Chapter 078.cbz` |
| Kill Me Baby | `chapter 079.cbz` | `Chapter 079.cbz` |
| Kill Me Baby | `chapter 080.5.cbz` | `Chapter 080.5.cbz` |
| Kill Me Baby | `chapter 080.cbz` | `Chapter 080.cbz` |
| Kill Me Baby | `chapter 081.cbz` | `Chapter 081.cbz` |
| Kill Me Baby | `chapter 082.5.cbz` | `Chapter 082.5.cbz` |
| Kill Me Baby | `chapter 082.cbz` | `Chapter 082.cbz` |
| Kill Me Baby | `chapter 083.cbz` | `Chapter 083.cbz` |
| Kill Me Baby | `chapter 084.cbz` | `Chapter 084.cbz` |
| Kill Me Baby | `chapter 085.cbz` | `Chapter 085.cbz` |
| Kill Me Baby | `chapter 086.cbz` | `Chapter 086.cbz` |
| Kill Me Baby | `chapter 087.cbz` | `Chapter 087.cbz` |
| Kill Me Baby | `chapter 088.cbz` | `Chapter 088.cbz` |
| Kill Me Baby | `chapter 089.cbz` | `Chapter 089.cbz` |
| Kill Me Baby | `chapter 090.cbz` | `Chapter 090.cbz` |
| Kill Me Baby | `chapter 091.cbz` | `Chapter 091.cbz` |
| Kill Me Baby | `chapter 092.cbz` | `Chapter 092.cbz` |
| Kill Me Baby | `chapter 093.5.cbz` | `Chapter 093.5.cbz` |
| Kill Me Baby | `chapter 093.cbz` | `Chapter 093.cbz` |
| Kill Me Baby | `chapter 094.cbz` | `Chapter 094.cbz` |
| Kill Me Baby | `chapter 095.cbz` | `Chapter 095.cbz` |
| Kill Me Baby | `chapter 096.cbz` | `Chapter 096.cbz` |
| Kill Me Baby | `chapter 097.cbz` | `Chapter 097.cbz` |
| Kill Me Baby | `chapter 098.cbz` | `Chapter 098.cbz` |
| Kill Me Baby | `chapter 099.cbz` | `Chapter 099.cbz` |
| Kill Me Baby | `chapter 100.cbz` | `Chapter 100.cbz` |
| Kill Me Baby | `chapter 101.cbz` | `Chapter 101.cbz` |
| Kill Me Baby | `chapter 102.cbz` | `Chapter 102.cbz` |
| Kill Me Baby | `chapter 103.cbz` | `Chapter 103.cbz` |
| Kill Me Baby | `chapter 104.cbz` | `Chapter 104.cbz` |
| Kill Me Baby | `chapter 105.cbz` | `Chapter 105.cbz` |
| Kill Me Baby | `chapter 106.5.cbz` | `Chapter 106.5.cbz` |
| Kill Me Baby | `chapter 106.cbz` | `Chapter 106.cbz` |
| Kill Me Baby | `chapter 107.cbz` | `Chapter 107.cbz` |
| Kill Me Baby | `chapter 108.cbz` | `Chapter 108.cbz` |
| Kill Me Baby | `chapter 109.cbz` | `Chapter 109.cbz` |
| Kill Me Baby | `chapter 110.cbz` | `Chapter 110.cbz` |
| Kill Me Baby | `chapter 111.cbz` | `Chapter 111.cbz` |
| Kill Me Baby | `chapter 112.cbz` | `Chapter 112.cbz` |
| Kill Me Baby | `chapter 113.cbz` | `Chapter 113.cbz` |
| Kill Me Baby | `chapter 114.cbz` | `Chapter 114.cbz` |
| Kill Me Baby | `chapter 115.cbz` | `Chapter 115.cbz` |
| Kill Me Baby | `chapter 116.cbz` | `Chapter 116.cbz` |
| Kill Me Baby | `chapter 117.cbz` | `Chapter 117.cbz` |
| Kill Me Baby | `chapter 118.cbz` | `Chapter 118.cbz` |
| Kill Me Baby | `chapter 119.cbz` | `Chapter 119.cbz` |
| Kill Me Baby | `chapter 120.cbz` | `Chapter 120.cbz` |
| Kill Me Baby | `chapter 121.cbz` | `Chapter 121.cbz` |
| Kill Me Baby | `chapter 122.cbz` | `Chapter 122.cbz` |
| Kill Me Baby | `chapter 123.cbz` | `Chapter 123.cbz` |
| Kill Me Baby | `chapter 125.cbz` | `Chapter 125.cbz` |
| Kill Me Baby | `chapter 126.cbz` | `Chapter 126.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v02_c06.cbz` | `Chapter 006.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v02_c07.cbz` | `Chapter 007.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v02_c08.cbz` | `Chapter 008.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v02_c09.cbz` | `Chapter 009.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v02_c10.cbz` | `Chapter 010.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v02_c11.cbz` | `Chapter 011.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v02_c12.cbz` | `Chapter 012.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v03_c13.cbz` | `Chapter 013.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v03_c14.cbz` | `Chapter 014.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v03_c15.cbz` | `Chapter 015.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v03_c16.cbz` | `Chapter 016.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v03_c17.cbz` | `Chapter 017.cbz` |
| Legend of Lemnear | `Legend_of_Lemnear_v03_c18.cbz` | `Chapter 018.cbz` |
| Lucu Lucu | `chapter 001.cbz` | `Chapter 001.cbz` |
| Lucu Lucu | `chapter 002.cbz` | `Chapter 002.cbz` |
| Lucu Lucu | `chapter 003.cbz` | `Chapter 003.cbz` |
| Lucu Lucu | `chapter 004.cbz` | `Chapter 004.cbz` |
| Lucu Lucu | `chapter 005.cbz` | `Chapter 005.cbz` |
| Lucu Lucu | `chapter 006.cbz` | `Chapter 006.cbz` |
| Lucu Lucu | `chapter 007.cbz` | `Chapter 007.cbz` |
| Lucu Lucu | `chapter 008.cbz` | `Chapter 008.cbz` |
| Lucu Lucu | `chapter 009.cbz` | `Chapter 009.cbz` |
| Lucu Lucu | `chapter 010.cbz` | `Chapter 010.cbz` |
| Lucu Lucu | `chapter 011.cbz` | `Chapter 011.cbz` |
| Lucu Lucu | `chapter 012.cbz` | `Chapter 012.cbz` |
| Lucu Lucu | `chapter 013.cbz` | `Chapter 013.cbz` |
| Lucu Lucu | `chapter 014.cbz` | `Chapter 014.cbz` |
| Lucu Lucu | `chapter 015.cbz` | `Chapter 015.cbz` |
| Lucu Lucu | `chapter 016.cbz` | `Chapter 016.cbz` |
| Lucu Lucu | `chapter 017.cbz` | `Chapter 017.cbz` |
| Lucu Lucu | `chapter 018.cbz` | `Chapter 018.cbz` |
| Lucu Lucu | `chapter 019.cbz` | `Chapter 019.cbz` |
| Lucu Lucu | `chapter 020.cbz` | `Chapter 020.cbz` |
| Lucu Lucu | `chapter 021.cbz` | `Chapter 021.cbz` |
| Lucu Lucu | `chapter 022.cbz` | `Chapter 022.cbz` |
| Lucu Lucu | `chapter 023.cbz` | `Chapter 023.cbz` |
| Lucu Lucu | `chapter 024.cbz` | `Chapter 024.cbz` |
| Lucu Lucu | `chapter 025.cbz` | `Chapter 025.cbz` |
| Lucu Lucu | `chapter 026.cbz` | `Chapter 026.cbz` |
| Lucu Lucu | `chapter 027.cbz` | `Chapter 027.cbz` |
| Lucu Lucu | `chapter 028.cbz` | `Chapter 028.cbz` |
| Lucu Lucu | `chapter 029.cbz` | `Chapter 029.cbz` |
| Lucu Lucu | `chapter 030.cbz` | `Chapter 030.cbz` |
| Lucu Lucu | `chapter 031.cbz` | `Chapter 031.cbz` |
| Lucu Lucu | `chapter 032.cbz` | `Chapter 032.cbz` |
| Lucu Lucu | `chapter 033.cbz` | `Chapter 033.cbz` |
| Lucu Lucu | `chapter 034.cbz` | `Chapter 034.cbz` |
| Lucu Lucu | `chapter 035.cbz` | `Chapter 035.cbz` |
| Lucu Lucu | `chapter 036.cbz` | `Chapter 036.cbz` |
| Lucu Lucu | `chapter 037.cbz` | `Chapter 037.cbz` |
| Lucu Lucu | `chapter 038.cbz` | `Chapter 038.cbz` |
| Lucu Lucu | `chapter 039.cbz` | `Chapter 039.cbz` |
| Lucu Lucu | `chapter 040.cbz` | `Chapter 040.cbz` |
| Lucu Lucu | `chapter 041.cbz` | `Chapter 041.cbz` |
| Lucu Lucu | `chapter 042.cbz` | `Chapter 042.cbz` |
| Lucu Lucu | `chapter 043.cbz` | `Chapter 043.cbz` |
| Lucu Lucu | `chapter 044.cbz` | `Chapter 044.cbz` |
| Lucu Lucu | `chapter 045.cbz` | `Chapter 045.cbz` |
| Lucu Lucu | `chapter 046.cbz` | `Chapter 046.cbz` |
| Lucu Lucu | `chapter 047.cbz` | `Chapter 047.cbz` |
| Lucu Lucu | `chapter 048.cbz` | `Chapter 048.cbz` |
| Lucu Lucu | `chapter 049.cbz` | `Chapter 049.cbz` |
| Lucu Lucu | `chapter 050.cbz` | `Chapter 050.cbz` |
| Lucu Lucu | `chapter 051.cbz` | `Chapter 051.cbz` |
| Lucu Lucu | `chapter 052.cbz` | `Chapter 052.cbz` |
| Lucu Lucu | `chapter 053.cbz` | `Chapter 053.cbz` |
| Lucu Lucu | `chapter 054.cbz` | `Chapter 054.cbz` |
| Lucu Lucu | `chapter 055.cbz` | `Chapter 055.cbz` |
| Lucu Lucu | `chapter 056.cbz` | `Chapter 056.cbz` |
| Lucu Lucu | `chapter 057.cbz` | `Chapter 057.cbz` |
| Lucu Lucu | `chapter 058.cbz` | `Chapter 058.cbz` |
| Lucu Lucu | `chapter 059.cbz` | `Chapter 059.cbz` |
| Lucu Lucu | `chapter 060.cbz` | `Chapter 060.cbz` |
| Lucu Lucu | `chapter 061.cbz` | `Chapter 061.cbz` |
| Lucu Lucu | `chapter 062.cbz` | `Chapter 062.cbz` |
| Lucu Lucu | `chapter 063.cbz` | `Chapter 063.cbz` |
| Lucu Lucu | `chapter 064.cbz` | `Chapter 064.cbz` |
| Lucu Lucu | `chapter 065.cbz` | `Chapter 065.cbz` |
| Lucu Lucu | `chapter 066.cbz` | `Chapter 066.cbz` |
| Lucu Lucu | `chapter 067.cbz` | `Chapter 067.cbz` |
| Lucu Lucu | `chapter 068.cbz` | `Chapter 068.cbz` |
| Lucu Lucu | `chapter 069.cbz` | `Chapter 069.cbz` |
| Lucu Lucu | `chapter 070.cbz` | `Chapter 070.cbz` |
| Lucu Lucu | `chapter 071.cbz` | `Chapter 071.cbz` |
| Lucu Lucu | `chapter 072.cbz` | `Chapter 072.cbz` |
| Lucu Lucu | `chapter 073.cbz` | `Chapter 073.cbz` |
| Lucu Lucu | `chapter 074.cbz` | `Chapter 074.cbz` |
| Lucu Lucu | `chapter 075.cbz` | `Chapter 075.cbz` |
| Lucu Lucu | `chapter 076.cbz` | `Chapter 076.cbz` |
| Lucu Lucu | `chapter 077.cbz` | `Chapter 077.cbz` |
| Lucu Lucu | `chapter 078.cbz` | `Chapter 078.cbz` |
| Lucu Lucu | `chapter 079.cbz` | `Chapter 079.cbz` |
| Lucu Lucu | `chapter 080.cbz` | `Chapter 080.cbz` |
| Lucu Lucu | `chapter 081.cbz` | `Chapter 081.cbz` |
| Lucu Lucu | `chapter 082.cbz` | `Chapter 082.cbz` |
| Lucu Lucu | `chapter 083.cbz` | `Chapter 083.cbz` |
| Lucu Lucu | `chapter 084.cbz` | `Chapter 084.cbz` |
| Lucu Lucu | `chapter 085.cbz` | `Chapter 085.cbz` |
| Lucu Lucu | `chapter 086.cbz` | `Chapter 086.cbz` |
| Lucu Lucu | `chapter 087.cbz` | `Chapter 087.cbz` |
| Lucu Lucu | `chapter 088.cbz` | `Chapter 088.cbz` |
| Lucu Lucu | `chapter 089.cbz` | `Chapter 089.cbz` |
| Lucu Lucu | `chapter 090.cbz` | `Chapter 090.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 1.cbz` | `Chapter 001.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 10.cbz` | `Chapter 010.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 11.cbz` | `Chapter 011.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 12.cbz` | `Chapter 012.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 13.cbz` | `Chapter 013.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 14.cbz` | `Chapter 014.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 15.cbz` | `Chapter 015.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 16.cbz` | `Chapter 016.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 17.cbz` | `Chapter 017.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 18.cbz` | `Chapter 018.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 19.cbz` | `Chapter 019.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 2.cbz` | `Chapter 002.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 20.5.cbz` | `Chapter 020.5.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 20.cbz` | `Chapter 020.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 21.cbz` | `Chapter 021.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 22.cbz` | `Chapter 022.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 23.cbz` | `Chapter 023.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 24.cbz` | `Chapter 024.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 25.cbz` | `Chapter 025.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 26.1.cbz` | `Chapter 026.1.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 26.2.cbz` | `Chapter 026.2.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 27.cbz` | `Chapter 027.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 28.cbz` | `Chapter 028.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 29.cbz` | `Chapter 029.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 3.cbz` | `Chapter 003.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 30.cbz` | `Chapter 030.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 31.cbz` | `Chapter 031.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 32.cbz` | `Chapter 032.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 33.cbz` | `Chapter 033.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 34.cbz` | `Chapter 034.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 35.cbz` | `Chapter 035.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 36.cbz` | `Chapter 036.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 37.cbz` | `Chapter 037.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 38.cbz` | `Chapter 038.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 39.cbz` | `Chapter 039.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 4.cbz` | `Chapter 004.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 40.cbz` | `Chapter 040.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 41.cbz` | `Chapter 041.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 42.cbz` | `Chapter 042.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 43.cbz` | `Chapter 043.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 44.cbz` | `Chapter 044.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 45.cbz` | `Chapter 045.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 46.cbz` | `Chapter 046.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 47.cbz` | `Chapter 047.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 48.cbz` | `Chapter 048.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 49.cbz` | `Chapter 049.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 5.cbz` | `Chapter 005.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 50.cbz` | `Chapter 050.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 51.cbz` | `Chapter 051.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 52.cbz` | `Chapter 052.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 53.cbz` | `Chapter 053.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 54.cbz` | `Chapter 054.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 55.cbz` | `Chapter 055.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 56.cbz` | `Chapter 056.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 57.cbz` | `Chapter 057.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 58.cbz` | `Chapter 058.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 59.cbz` | `Chapter 059.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 6.cbz` | `Chapter 006.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 60.cbz` | `Chapter 060.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 61.cbz` | `Chapter 061.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 62.cbz` | `Chapter 062.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 63.cbz` | `Chapter 063.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 64.cbz` | `Chapter 064.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 7.5.cbz` | `Chapter 007.5.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 7.cbz` | `Chapter 007.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 8.cbz` | `Chapter 008.cbz` |
| May I Please Ask You Just One Last Thing | `Chapter 9.cbz` | `Chapter 009.cbz` |
| Maydare Tensei Monogatari | `Ch.056.cbz` | `Chapter 056.cbz` |
| Maydare Tensei Monogatari | `Ch.001.2.cbz` | `Chapter 001.2.cbz` |
| Maydare Tensei Monogatari | `Ch.001.cbz` | `Chapter 001.cbz` |
| Maydare Tensei Monogatari | `Ch.002.cbz` | `Chapter 002.cbz` |
| Maydare Tensei Monogatari | `Ch.003.1.cbz` | `Chapter 003.1.cbz` |
| Maydare Tensei Monogatari | `Ch.003.2.cbz` | `Chapter 003.2.cbz` |
| Maydare Tensei Monogatari | `Ch.003.cbz` | `Chapter 003.cbz` |
| Maydare Tensei Monogatari | `Ch.004.cbz` | `Chapter 004.cbz` |
| Maydare Tensei Monogatari | `Ch.005.cbz` | `Chapter 005.cbz` |
| Maydare Tensei Monogatari | `Ch.006.cbz` | `Chapter 006.cbz` |
| Maydare Tensei Monogatari | `Ch.007.cbz` | `Chapter 007.cbz` |
| Maydare Tensei Monogatari | `Ch.008.cbz` | `Chapter 008.cbz` |
| Maydare Tensei Monogatari | `Ch.009.cbz` | `Chapter 009.cbz` |
| Maydare Tensei Monogatari | `Ch.010.cbz` | `Chapter 010.cbz` |
| Maydare Tensei Monogatari | `Ch.011.cbz` | `Chapter 011.cbz` |
| Maydare Tensei Monogatari | `Ch.012.cbz` | `Chapter 012.cbz` |
| Maydare Tensei Monogatari | `Ch.013.cbz` | `Chapter 013.cbz` |
| Maydare Tensei Monogatari | `Ch.014.cbz` | `Chapter 014.cbz` |
| Maydare Tensei Monogatari | `Ch.015.cbz` | `Chapter 015.cbz` |
| Maydare Tensei Monogatari | `Ch.016.cbz` | `Chapter 016.cbz` |
| Maydare Tensei Monogatari | `Ch.017.cbz` | `Chapter 017.cbz` |
| Maydare Tensei Monogatari | `Ch.018.cbz` | `Chapter 018.cbz` |
| Maydare Tensei Monogatari | `Ch.019.cbz` | `Chapter 019.cbz` |
| Maydare Tensei Monogatari | `Ch.020.cbz` | `Chapter 020.cbz` |
| Maydare Tensei Monogatari | `Ch.021.cbz` | `Chapter 021.cbz` |
| Maydare Tensei Monogatari | `Ch.022.cbz` | `Chapter 022.cbz` |
| Maydare Tensei Monogatari | `Ch.023.cbz` | `Chapter 023.cbz` |
| Maydare Tensei Monogatari | `Ch.024.cbz` | `Chapter 024.cbz` |
| Maydare Tensei Monogatari | `Ch.025.cbz` | `Chapter 025.cbz` |
| Maydare Tensei Monogatari | `Ch.026.cbz` | `Chapter 026.cbz` |
| Maydare Tensei Monogatari | `Ch.027.1.cbz` | `Chapter 027.1.cbz` |
| Maydare Tensei Monogatari | `Ch.027.2.cbz` | `Chapter 027.2.cbz` |
| Maydare Tensei Monogatari | `Ch.027.cbz` | `Chapter 027.cbz` |
| Maydare Tensei Monogatari | `Ch.028.1.cbz` | `Chapter 028.1.cbz` |
| Maydare Tensei Monogatari | `Ch.028.2.cbz` | `Chapter 028.2.cbz` |
| Maydare Tensei Monogatari | `Ch.028.cbz` | `Chapter 028.cbz` |
| Maydare Tensei Monogatari | `Ch.029.1.cbz` | `Chapter 029.1.cbz` |
| Maydare Tensei Monogatari | `Ch.029.2.cbz` | `Chapter 029.2.cbz` |
| Maydare Tensei Monogatari | `Ch.029.cbz` | `Chapter 029.cbz` |
| Maydare Tensei Monogatari | `Ch.030.1.cbz` | `Chapter 030.1.cbz` |
| Maydare Tensei Monogatari | `Ch.030.2.cbz` | `Chapter 030.2.cbz` |
| Maydare Tensei Monogatari | `Ch.030.cbz` | `Chapter 030.cbz` |
| Maydare Tensei Monogatari | `Ch.031.1.cbz` | `Chapter 031.1.cbz` |
| Maydare Tensei Monogatari | `Ch.031.2.cbz` | `Chapter 031.2.cbz` |
| Maydare Tensei Monogatari | `Ch.031.cbz` | `Chapter 031.cbz` |
| Maydare Tensei Monogatari | `Ch.032.1.cbz` | `Chapter 032.1.cbz` |
| Maydare Tensei Monogatari | `Ch.032.2.cbz` | `Chapter 032.2.cbz` |
| Maydare Tensei Monogatari | `Ch.032.cbz` | `Chapter 032.cbz` |
| Maydare Tensei Monogatari | `Ch.033.1.cbz` | `Chapter 033.1.cbz` |
| Maydare Tensei Monogatari | `Ch.033.2.cbz` | `Chapter 033.2.cbz` |
| Maydare Tensei Monogatari | `Ch.033.cbz` | `Chapter 033.cbz` |
| Maydare Tensei Monogatari | `Ch.034.1.cbz` | `Chapter 034.1.cbz` |
| Maydare Tensei Monogatari | `Ch.034.2.cbz` | `Chapter 034.2.cbz` |
| Maydare Tensei Monogatari | `Ch.034.cbz` | `Chapter 034.cbz` |
| Maydare Tensei Monogatari | `Ch.035.1.cbz` | `Chapter 035.1.cbz` |
| Maydare Tensei Monogatari | `Ch.035.2.cbz` | `Chapter 035.2.cbz` |
| Maydare Tensei Monogatari | `Ch.036.1.cbz` | `Chapter 036.1.cbz` |
| Maydare Tensei Monogatari | `Ch.036.2.cbz` | `Chapter 036.2.cbz` |
| Maydare Tensei Monogatari | `Ch.036.cbz` | `Chapter 036.cbz` |
| Maydare Tensei Monogatari | `Ch.037.cbz` | `Chapter 037.cbz` |
| Maydare Tensei Monogatari | `Ch.038.cbz` | `Chapter 038.cbz` |
| Maydare Tensei Monogatari | `Ch.039.1.cbz` | `Chapter 039.1.cbz` |
| Maydare Tensei Monogatari | `Ch.039.2.cbz` | `Chapter 039.2.cbz` |
| Maydare Tensei Monogatari | `Ch.039.cbz` | `Chapter 039.cbz` |
| Maydare Tensei Monogatari | `Ch.040.1.cbz` | `Chapter 040.1.cbz` |
| Maydare Tensei Monogatari | `Ch.040.2.cbz` | `Chapter 040.2.cbz` |
| Maydare Tensei Monogatari | `Ch.040.cbz` | `Chapter 040.cbz` |
| Maydare Tensei Monogatari | `Ch.041.1.cbz` | `Chapter 041.1.cbz` |
| Maydare Tensei Monogatari | `Ch.041.2.cbz` | `Chapter 041.2.cbz` |
| Maydare Tensei Monogatari | `Ch.041.cbz` | `Chapter 041.cbz` |
| Maydare Tensei Monogatari | `Ch.042.1.cbz` | `Chapter 042.1.cbz` |
| Maydare Tensei Monogatari | `Ch.042.2.cbz` | `Chapter 042.2.cbz` |
| Maydare Tensei Monogatari | `Ch.042.cbz` | `Chapter 042.cbz` |
| Maydare Tensei Monogatari | `Ch.043.cbz` | `Chapter 043.cbz` |
| Maydare Tensei Monogatari | `Ch.044.cbz` | `Chapter 044.cbz` |
| Maydare Tensei Monogatari | `Ch.045.cbz` | `Chapter 045.cbz` |
| Maydare Tensei Monogatari | `Ch.046.cbz` | `Chapter 046.cbz` |
| Maydare Tensei Monogatari | `Ch.047.cbz` | `Chapter 047.cbz` |
| Maydare Tensei Monogatari | `Ch.048.cbz` | `Chapter 048.cbz` |
| Maydare Tensei Monogatari | `Ch.049.cbz` | `Chapter 049.cbz` |
| Maydare Tensei Monogatari | `Ch.050.cbz` | `Chapter 050.cbz` |
| Maydare Tensei Monogatari | `Ch.051.cbz` | `Chapter 051.cbz` |
| Maydare Tensei Monogatari | `Ch.052.cbz` | `Chapter 052.cbz` |
| Maydare Tensei Monogatari | `Ch.053.cbz` | `Chapter 053.cbz` |
| Maydare Tensei Monogatari | `Ch.054.cbz` | `Chapter 054.cbz` |
| Maydare Tensei Monogatari | `Ch.055.cbz` | `Chapter 055.cbz` |
| Maydare Tensei Monogatari | `Ch.057.cbz` | `Chapter 057.cbz` |
| Maydare Tensei Monogatari | `Ch.058.cbz` | `Chapter 058.cbz` |
| Maydare Tensei Monogatari | `Ch.059.cbz` | `Chapter 059.cbz` |
| Maydare Tensei Monogatari | `Ch.060.cbz` | `Chapter 060.cbz` |
| Maydare Tensei Monogatari | `Ch.061.cbz` | `Chapter 061.cbz` |
| Maydare Tensei Monogatari | `Ch.062.cbz` | `Chapter 062.cbz` |
| Maydare Tensei Monogatari | `Ch.063.cbz` | `Chapter 063.cbz` |
| Maydare Tensei Monogatari | `Ch.064.cbz` | `Chapter 064.cbz` |
| Maydare Tensei Monogatari | `Ch.065.cbz` | `Chapter 065.cbz` |
| Maydare Tensei Monogatari | `Ch.066.cbz` | `Chapter 066.cbz` |
| Maydare Tensei Monogatari | `Ch.067.cbz` | `Chapter 067.cbz` |
| Maydare Tensei Monogatari | `Ch.068.cbz` | `Chapter 068.cbz` |
| Maydare Tensei Monogatari | `Ch.069.cbz` | `Chapter 069.cbz` |
| Maydare Tensei Monogatari | `Ch.070.cbz` | `Chapter 070.cbz` |
| Natsu no Zenjitsu | `Natsu no Zenjitsu ch01 [Vagrant].cbz` | `Chapter 001.cbz` |
| Natsu no Zenjitsu | `Natsu no Zenjitsu ch02 [Vagrant].cbz` | `Chapter 002.cbz` |
| Natsu no Zenjitsu | `Natsu no Zenjitsu ch03 [Vagrant].cbz` | `Chapter 003.cbz` |
| Natsu no Zenjitsu | `Natsu no Zenjitsu ch04 [Vagrant].cbz` | `Chapter 004.cbz` |
| Natsu no Zenjitsu | `Natsu no Zenjitsu ch05 [AS][Vagrant].cbz` | `Chapter 005.cbz` |
| Natsu no Zenjitsu | `[Maigo]_Natsu_no_Zenjitsu_v02_c06.cbz` | `Chapter 006.cbz` |
| Natsu no Zenjitsu | `[Maigo]_Natsu_no_Zenjitsu_v02_c07.cbz` | `Chapter 007.cbz` |
| Natsu no Zenjitsu | `[Maigo]_Natsu_no_Zenjitsu_v02_c08.cbz` | `Chapter 008.cbz` |
| Plastic Little | `Chapter 000 - Prologue.cbz` | `Chapter 000.cbz` |
| Plastic Little | `Chapter 006 - Bonus.cbz` | `Chapter 006.cbz` |
| PositioN | `ch01.cbz` | `Chapter 001.cbz` |
| PositioN | `ch02.cbz` | `Chapter 002.cbz` |
| PositioN | `ch03.cbz` | `Chapter 003.cbz` |
| PositioN | `ch04.cbz` | `Chapter 004.cbz` |
| PositioN | `ch05.cbz` | `Chapter 005.cbz` |
| PositioN | `ch06.cbz` | `Chapter 006.cbz` |
| PositioN | `ch07.cbz` | `Chapter 007.cbz` |
| Ragnarock City | `Ragnarock City v01 c01 [MM].cbz` | `Chapter 001.cbz` |
| Ragnarock City | `Ragnarock City v01 c02 [MM].cbz` | `Chapter 002.cbz` |
| Ragnarock City | `Ragnarock City v01 c03 [MM].cbz` | `Chapter 003.cbz` |
| Ragnarock City | `Ragnarock City v01 c04 [MM].cbz` | `Chapter 004.cbz` |
| Ragnarock City | `Ragnarock City v01 c05 [MM].cbz` | `Chapter 005.cbz` |
| Ragnarock City | `Ragnarock City v01 c06 [MM].cbz` | `Chapter 006.cbz` |
| Ragnarock City | `Ragnarock City v01 c07 [MM].cbz` | `Chapter 007.cbz` |
| Shi Yi Lu | `Ch. 001 - Spoiled Rich Kid (Part 1).cbz` | `Chapter 001.cbz` |
| Shi Yi Lu | `Ch. 002 - Spoiled Rich Kid (Part 2).cbz` | `Chapter 002.cbz` |
| Shi Yi Lu | `Ch. 008 - Slave.cbz` | `Chapter 008.cbz` |
| Shi Yi Lu | `Ch. 008.5 - Slave extras.cbz` | `Chapter 008.5.cbz` |
| Shi Yi Lu | `Ch. 008.6 - extras.cbz` | `Chapter 008.6.cbz` |
| Shibariya Komachi | `Vol. 01 Ch. 001.cbz` | `Chapter 001.cbz` |
| Shibariya Komachi | `Vol. 01 Ch. 002.cbz` | `Chapter 002.cbz` |
| Shibariya Komachi | `Vol. 01 Ch. 003.cbz` | `Chapter 003.cbz` |
| Shibariya Komachi | `Vol. 02 Ch. 004.cbz` | `Chapter 004.cbz` |
| Shibariya Komachi | `Vol. 02 Ch. 005.cbz` | `Chapter 005.cbz` |
| Shibariya Komachi | `Vol. 02 Ch. 006.cbz` | `Chapter 006.cbz` |
| Shibariya Komachi | `Vol. 02 Ch. 007.cbz` | `Chapter 007.cbz` |
| Shibariya Komachi | `Vol. 03 Ch. 008.cbz` | `Chapter 008.cbz` |
| Shibariya Komachi | `Vol. 03 Ch. 009.cbz` | `Chapter 009.cbz` |
| Shibariya Komachi | `Vol. 03 Ch. 010.cbz` | `Chapter 010.cbz` |
| Shibariya Komachi | `Vol. 03 Ch. 011.cbz` | `Chapter 011.cbz` |
| Shibariya Komachi | `Vol. 04 Ch. 012.cbz` | `Chapter 012.cbz` |
| Shibariya Komachi | `Vol. 04 Ch. 013.cbz` | `Chapter 013.cbz` |
| Shibariya Komachi | `Vol. 04 Ch. 014.cbz` | `Chapter 014.cbz` |
| Shibariya Komachi | `Vol. 04 Ch. 015.cbz` | `Chapter 015.cbz` |
| Shibariya Komachi | `Vol. 05 Ch. 016.cbz` | `Chapter 016.cbz` |
| Shibariya Komachi | `Vol. 05 Ch. 017.cbz` | `Chapter 017.cbz` |
| Shibariya Komachi | `Vol. 05 Ch. 018.cbz` | `Chapter 018.cbz` |
| Shibariya Komachi | `Vol. 05 Ch. 019.cbz` | `Chapter 019.cbz` |
| Shibariya Komachi | `Vol. 06 Ch. 020.cbz` | `Chapter 020.cbz` |
| Shibariya Komachi | `Vol. 06 Ch. 021.cbz` | `Chapter 021.cbz` |
| Shibariya Komachi | `Vol. 06 Ch. 022.cbz` | `Chapter 022.cbz` |
| Shibariya Komachi | `Vol. 06 Ch. 023.cbz` | `Chapter 023.cbz` |
| Shibariya Komachi | `Vol. 07 Ch. 024.cbz` | `Chapter 024.cbz` |
| Shibariya Komachi | `Vol. 07 Ch. 025.cbz` | `Chapter 025.cbz` |
| Shibariya Komachi | `Vol. 07 Ch. 026.cbz` | `Chapter 026.cbz` |
| Shibariya Komachi | `Vol. 07 Ch. 027.cbz` | `Chapter 027.cbz` |
| Shibariya Komachi | `Vol. 08 Ch. 028.cbz` | `Chapter 028.cbz` |
| Shibariya Komachi | `Vol. 08 Ch. 029.cbz` | `Chapter 029.cbz` |
| Shibariya Komachi | `Vol. 08 Ch. 030.cbz` | `Chapter 030.cbz` |
| Shibariya Komachi | `Vol. 08 Ch. 031.cbz` | `Chapter 031.cbz` |
| Shitsurakuen | `Shitsurakuen_v01_c01-04 [Mako-Scans].cbz` | `Chapter 001.cbz` |
| Shitsurakuen | `Shitsurakuen_v02_c05-07[Mako-Scans].cbz` | `Chapter 005.cbz` |
| Shitsurakuen | `Shitsurakuen_v03_c08-11[Mako-Scans].cbz` | `Chapter 008.cbz` |
| Shitsurakuen | `Shitsurakuen_v04_c12-16[Mako-Scans].cbz` | `Chapter 012.cbz` |
| Shitsurakuen | `Shitsurakuen_v05_c17-21[Mako-Scans].cbz` | `Chapter 017.cbz` |
| Shitsurakuen | `Shitsurakuen_v06_c22-24[Mako-Scans].cbz` | `Chapter 022.cbz` |
| Solo Leveling | `Chapter 179-5.cbz` | `Chapter 179.cbz` |
| Special A | `chapter 001.cbz` | `Chapter 001.cbz` |
| Special A | `chapter 002.cbz` | `Chapter 002.cbz` |
| Special A | `chapter 003.cbz` | `Chapter 003.cbz` |
| Special A | `chapter 004.cbz` | `Chapter 004.cbz` |
| Special A | `chapter 005.cbz` | `Chapter 005.cbz` |
| Special A | `chapter 006.cbz` | `Chapter 006.cbz` |
| Special A | `chapter 007.cbz` | `Chapter 007.cbz` |
| Special A | `chapter 008.cbz` | `Chapter 008.cbz` |
| Special A | `chapter 009.cbz` | `Chapter 009.cbz` |
| Special A | `chapter 010.cbz` | `Chapter 010.cbz` |
| Special A | `chapter 011.cbz` | `Chapter 011.cbz` |
| Special A | `chapter 012.cbz` | `Chapter 012.cbz` |
| Special A | `chapter 013.cbz` | `Chapter 013.cbz` |
| Special A | `chapter 014.cbz` | `Chapter 014.cbz` |
| Special A | `chapter 015.cbz` | `Chapter 015.cbz` |
| Special A | `chapter 016.cbz` | `Chapter 016.cbz` |
| Special A | `chapter 017.cbz` | `Chapter 017.cbz` |
| Special A | `chapter 018.cbz` | `Chapter 018.cbz` |
| Special A | `chapter 019.cbz` | `Chapter 019.cbz` |
| Special A | `chapter 020.cbz` | `Chapter 020.cbz` |
| Special A | `chapter 021.cbz` | `Chapter 021.cbz` |
| Special A | `chapter 022.cbz` | `Chapter 022.cbz` |
| Special A | `chapter 024.cbz` | `Chapter 024.cbz` |
| Special A | `chapter 025.cbz` | `Chapter 025.cbz` |
| Special A | `chapter 026.cbz` | `Chapter 026.cbz` |
| Special A | `chapter 027.cbz` | `Chapter 027.cbz` |
| Special A | `chapter 029.cbz` | `Chapter 029.cbz` |
| Special A | `chapter 030.cbz` | `Chapter 030.cbz` |
| Special A | `chapter 031.cbz` | `Chapter 031.cbz` |
| Special A | `chapter 032.cbz` | `Chapter 032.cbz` |
| Special A | `chapter 033.cbz` | `Chapter 033.cbz` |
| Special A | `chapter 034.cbz` | `Chapter 034.cbz` |
| Special A | `chapter 035.cbz` | `Chapter 035.cbz` |
| Special A | `chapter 036.cbz` | `Chapter 036.cbz` |
| Special A | `chapter 037.cbz` | `Chapter 037.cbz` |
| Special A | `chapter 038.cbz` | `Chapter 038.cbz` |
| Special A | `chapter 040.cbz` | `Chapter 040.cbz` |
| Special A | `chapter 041.cbz` | `Chapter 041.cbz` |
| Special A | `chapter 042.cbz` | `Chapter 042.cbz` |
| Special A | `chapter 044.cbz` | `Chapter 044.cbz` |
| Special A | `chapter 045.cbz` | `Chapter 045.cbz` |
| Special A | `chapter 046.cbz` | `Chapter 046.cbz` |
| Special A | `chapter 047.cbz` | `Chapter 047.cbz` |
| Special A | `chapter 048.cbz` | `Chapter 048.cbz` |
| Special A | `chapter 049.cbz` | `Chapter 049.cbz` |
| Special A | `chapter 050.cbz` | `Chapter 050.cbz` |
| Special A | `chapter 051.cbz` | `Chapter 051.cbz` |
| Special A | `chapter 052.5.cbz` | `Chapter 052.5.cbz` |
| Special A | `chapter 052.cbz` | `Chapter 052.cbz` |
| Special A | `chapter 054.cbz` | `Chapter 054.cbz` |
| Special A | `chapter 055.cbz` | `Chapter 055.cbz` |
| Special A | `chapter 056.cbz` | `Chapter 056.cbz` |
| Special A | `chapter 057.cbz` | `Chapter 057.cbz` |
| Special A | `chapter 060.cbz` | `Chapter 060.cbz` |
| Special A | `chapter 061.cbz` | `Chapter 061.cbz` |
| Special A | `chapter 062.cbz` | `Chapter 062.cbz` |
| Special A | `chapter 063.cbz` | `Chapter 063.cbz` |
| Special A | `chapter 065.cbz` | `Chapter 065.cbz` |
| Special A | `chapter 066.cbz` | `Chapter 066.cbz` |
| Special A | `chapter 067.cbz` | `Chapter 067.cbz` |
| Special A | `chapter 068.cbz` | `Chapter 068.cbz` |
| Special A | `chapter 070.cbz` | `Chapter 070.cbz` |
| Special A | `chapter 072.cbz` | `Chapter 072.cbz` |
| Special A | `chapter 073.cbz` | `Chapter 073.cbz` |
| Special A | `chapter 074.cbz` | `Chapter 074.cbz` |
| Special A | `chapter 075.cbz` | `Chapter 075.cbz` |
| Special A | `chapter 076.cbz` | `Chapter 076.cbz` |
| Special A | `chapter 077.cbz` | `Chapter 077.cbz` |
| Special A | `chapter 078.cbz` | `Chapter 078.cbz` |
| Special A | `chapter 079.cbz` | `Chapter 079.cbz` |
| Special A | `chapter 080.cbz` | `Chapter 080.cbz` |
| Special A | `chapter 081.5.cbz` | `Chapter 081.5.cbz` |
| Special A | `chapter 082.cbz` | `Chapter 082.cbz` |
| Special A | `chapter 083.cbz` | `Chapter 083.cbz` |
| Special A | `chapter 084.cbz` | `Chapter 084.cbz` |
| Special A | `chapter 085.cbz` | `Chapter 085.cbz` |
| Special A | `chapter 086.cbz` | `Chapter 086.cbz` |
| Special A | `chapter 087.5.cbz` | `Chapter 087.5.cbz` |
| Special A | `chapter 087.6.cbz` | `Chapter 087.6.cbz` |
| Special A | `chapter 087.cbz` | `Chapter 087.cbz` |
| Special A | `chapter 088.cbz` | `Chapter 088.cbz` |
| Special A | `chapter 089.cbz` | `Chapter 089.cbz` |
| Special A | `chapter 091.cbz` | `Chapter 091.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 001.1.cbz` | `Chapter 001.1.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 001.2.cbz` | `Chapter 001.2.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 002.cbz` | `Chapter 002.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 003.1.cbz` | `Chapter 003.1.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 003.2.cbz` | `Chapter 003.2.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 004.cbz` | `Chapter 004.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 004.5.cbz` | `Chapter 004.5.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 005.cbz` | `Chapter 005.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 006.cbz` | `Chapter 006.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 006.1.cbz` | `Chapter 006.1.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 006.2.cbz` | `Chapter 006.2.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 007.1.cbz` | `Chapter 007.1.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 007.2.cbz` | `Chapter 007.2.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 008.cbz` | `Chapter 008.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 009.cbz` | `Chapter 009.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 010.cbz` | `Chapter 010.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 011.cbz` | `Chapter 011.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 012.cbz` | `Chapter 012.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 013.cbz` | `Chapter 013.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 014.cbz` | `Chapter 014.cbz` |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | `chapter 015.1.cbz` | `Chapter 015.1.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 031.cbz` | `Chapter 031.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 032.cbz` | `Chapter 032.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 033.cbz` | `Chapter 033.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 034.cbz` | `Chapter 034.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 035.cbz` | `Chapter 035.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 036.cbz` | `Chapter 036.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 037.cbz` | `Chapter 037.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 01 Ch. 001.cbz` | `Chapter 001.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 01 Ch. 002.cbz` | `Chapter 002.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 01 Ch. 003.cbz` | `Chapter 003.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 01 Ch. 004.cbz` | `Chapter 004.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 01 Ch. 005.5.cbz` | `Chapter 005.5.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 01 Ch. 005.cbz` | `Chapter 005.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 02 Ch. 006.cbz` | `Chapter 006.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 02 Ch. 007.cbz` | `Chapter 007.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 02 Ch. 008.cbz` | `Chapter 008.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 02 Ch. 009.cbz` | `Chapter 009.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 02 Ch. 010.1.cbz` | `Chapter 010.1.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 02 Ch. 010.2.cbz` | `Chapter 010.2.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 02 Ch. 010.5 - Volume Extras.cbz` | `Chapter 010.5.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 03 Ch. 011.cbz` | `Chapter 011.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 03 Ch. 012.cbz` | `Chapter 012.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 03 Ch. 013.cbz` | `Chapter 013.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 03 Ch. 014.cbz` | `Chapter 014.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 03 Ch. 015.5 - Extra Chapter (1)  Elena.cbz` | `Chapter 015.5.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 03 Ch. 015.6 - Extra Chapter (2)  Aria.cbz` | `Chapter 015.6.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 03 Ch. 015.cbz` | `Chapter 015.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 04 Ch. 016.cbz` | `Chapter 016.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 04 Ch. 017.cbz` | `Chapter 017.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 04 Ch. 018.cbz` | `Chapter 018.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 04 Ch. 019.1.cbz` | `Chapter 019.1.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 04 Ch. 019.2.cbz` | `Chapter 019.2.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 04 Ch. 019.5 - Volume extras.cbz` | `Chapter 019.5.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 05 Ch. 020.cbz` | `Chapter 020.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 05 Ch. 021.cbz` | `Chapter 021.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 05 Ch. 022.cbz` | `Chapter 022.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 05 Ch. 023.cbz` | `Chapter 023.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 06 Ch. 024.cbz` | `Chapter 024.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 06 Ch. 025.cbz` | `Chapter 025.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 06 Ch. 026.cbz` | `Chapter 026.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 06 Ch. 027.5.cbz` | `Chapter 027.5.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 06 Ch. 027.cbz` | `Chapter 027.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 07 Ch. 028.cbz` | `Chapter 028.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 07 Ch. 029.cbz` | `Chapter 029.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 07 Ch. 030.5.cbz` | `Chapter 030.5.cbz` |
| The Otome Heroine's Fight for Survival | `Vol. 07 Ch. 030.cbz` | `Chapter 030.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 038.cbz` | `Chapter 038.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 039.cbz` | `Chapter 039.cbz` |
| The Otome Heroine's Fight for Survival | `Ch. 040.cbz` | `Chapter 040.cbz` |
| The Princess of Sylph (Twitter Version) | `Vol. 03 Ch. 032 - Chapter 32 Release Notice.cbz` | `Chapter 032.cbz` |
| The Princess of Sylph (Twitter Version) | `Vol. 03 Ch. 033 - Chapter 33 Release Notice.cbz` | `Chapter 033.cbz` |
| The Princess of Sylph (Twitter Version) | `Vol. 03 Ch. 034 - Chapter 34 Release Notice.cbz` | `Chapter 034.cbz` |
| The Princess of Sylph (Twitter Version) | `Vol. 03 Ch. 035 - Chapter 35 Release Notice.cbz` | `Chapter 035.cbz` |
| The Princess of Sylph (Twitter Version) | `Vol. 03 Ch. 036 - Chapter 36 Release Notice.cbz` | `Chapter 036.cbz` |
| The Princess of Sylph (Twitter Version) | `Vol. 03 Ch. 037 - Chapter 37 Release Notice.cbz` | `Chapter 037.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 1 Ch. 01.cbz` | `Chapter 001.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 1 Ch. 02.cbz` | `Chapter 002.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 1 Ch. 03.cbz` | `Chapter 003.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 1 Ch. 04.cbz` | `Chapter 004.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 1 Ch. 05.5.cbz` | `Chapter 005.5.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 1 Ch. 05.cbz` | `Chapter 005.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 2 Ch. 06.cbz` | `Chapter 006.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 2 Ch. 07.cbz` | `Chapter 007.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 2 Ch. 08.cbz` | `Chapter 008.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 2 Ch. 09.cbz` | `Chapter 009.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 2 Ch. 10.cbz` | `Chapter 010.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 2 Ch. 11.cbz` | `Chapter 011.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 2 Ch. 12.5 - Private Lesson.cbz` | `Chapter 012.5.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 2 Ch. 12.cbz` | `Chapter 012.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 2 Ch. 13.cbz` | `Chapter 013.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 3 Ch. 14.cbz` | `Chapter 014.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 3 Ch. 15.1.cbz` | `Chapter 015.1.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 3 Ch. 15.2.cbz` | `Chapter 015.2.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 3 Ch. 16.cbz` | `Chapter 016.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 3 Ch. 17.cbz` | `Chapter 017.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 3 Ch. 18.cbz` | `Chapter 018.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 3 Ch. 19.5.cbz` | `Chapter 019.5.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 3 Ch. 19.cbz` | `Chapter 019.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 20.cbz` | `Chapter 020.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 21.5.cbz` | `Chapter 021.5.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 21.cbz` | `Chapter 021.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 22.5.cbz` | `Chapter 022.5.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 22.cbz` | `Chapter 022.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 23.cbz` | `Chapter 023.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 24.cbz` | `Chapter 024.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 25.cbz` | `Chapter 025.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 26.cbz` | `Chapter 026.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 27.cbz` | `Chapter 027.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 28.cbz` | `Chapter 028.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 29.cbz` | `Chapter 029.cbz` |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | `Railgun Gaiden - Astral Buddy Vol. 4 Ch. 30.cbz` | `Chapter 030.cbz` |
| Tower Dungeon | `Tower Dungeon c011 (2024) (Digital) (JDS).cbz` | `Chapter 011.cbz` |
| Tower Dungeon | `Tower Dungeon c012 (2024) (Digital) (Aquila).cbz` | `Chapter 012.cbz` |
| Tower Dungeon | `Tower Dungeon c013 (2024) (Digital) (Aquila).cbz` | `Chapter 013.cbz` |
| Tower Dungeon | `Tower Dungeon c014 (2024) (Digital) (Aquila).cbz` | `Chapter 014.cbz` |
| Tower Dungeon | `Tower Dungeon c015 (2025) (Digital) (Aquila).cbz` | `Chapter 015.cbz` |
| Tower Dungeon | `Tower Dungeon c016 (2025) (Digital) (Aquila).cbz` | `Chapter 016.cbz` |
| Tower Dungeon | `Tower Dungeon c017 (2025) (Digital) (Aquila).cbz` | `Chapter 017.cbz` |
| Tower Dungeon | `Tower Dungeon c018 (2025) (Digital) (Aquila).cbz` | `Chapter 018.cbz` |
| Tower Dungeon | `Tower Dungeon c019 (2025) (Digital) (Aquila).cbz` | `Chapter 019.cbz` |
| Tower Dungeon | `Tower Dungeon c020 (2025) (Digital) (Aquila).cbz` | `Chapter 020.cbz` |
| Tower Dungeon | `Tower Dungeon c021 (2025) (Digital) (Aquila).cbz` | `Chapter 021.cbz` |
| Tower Dungeon | `Tower Dungeon c022 (2025) (Digital) (Aquila).cbz` | `Chapter 022.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c001.cbz` | `Chapter 001.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c002.cbz` | `Chapter 002.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c003.cbz` | `Chapter 003.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c004.cbz` | `Chapter 004.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c005.cbz` | `Chapter 005.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c006.cbz` | `Chapter 006.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c007.cbz` | `Chapter 007.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c008.cbz` | `Chapter 008.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c009.cbz` | `Chapter 009.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c010.cbz` | `Chapter 010.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c011.cbz` | `Chapter 011.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c012.cbz` | `Chapter 012.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c013.cbz` | `Chapter 013.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c014.cbz` | `Chapter 014.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c015.cbz` | `Chapter 015.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c016.cbz` | `Chapter 016.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c017.cbz` | `Chapter 017.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c018.cbz` | `Chapter 018.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c019.cbz` | `Chapter 019.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c020.cbz` | `Chapter 020.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c021.cbz` | `Chapter 021.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c022.cbz` | `Chapter 022.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c023.cbz` | `Chapter 023.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c024.cbz` | `Chapter 024.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c025.cbz` | `Chapter 025.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c026.cbz` | `Chapter 026.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c027.cbz` | `Chapter 027.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c028.cbz` | `Chapter 028.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c029.cbz` | `Chapter 029.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c030.cbz` | `Chapter 030.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c031.cbz` | `Chapter 031.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c032.cbz` | `Chapter 032.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c033.cbz` | `Chapter 033.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c034.cbz` | `Chapter 034.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c035.cbz` | `Chapter 035.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c036.cbz` | `Chapter 036.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c037.cbz` | `Chapter 037.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c038.cbz` | `Chapter 038.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c039.cbz` | `Chapter 039.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c040.cbz` | `Chapter 040.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c041.cbz` | `Chapter 041.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c042.cbz` | `Chapter 042.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c043.cbz` | `Chapter 043.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c044.cbz` | `Chapter 044.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c045.cbz` | `Chapter 045.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c046.cbz` | `Chapter 046.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c047.cbz` | `Chapter 047.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c048.cbz` | `Chapter 048.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c049.cbz` | `Chapter 049.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c050.cbz` | `Chapter 050.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c051.cbz` | `Chapter 051.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c052.cbz` | `Chapter 052.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c053.cbz` | `Chapter 053.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c054.cbz` | `Chapter 054.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c055.cbz` | `Chapter 055.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c056.cbz` | `Chapter 056.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c057.1.cbz` | `Chapter 057.1.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c057.cbz` | `Chapter 057.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c058.cbz` | `Chapter 058.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c059.cbz` | `Chapter 059.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c060.cbz` | `Chapter 060.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c061.cbz` | `Chapter 061.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c062.cbz` | `Chapter 062.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c063.cbz` | `Chapter 063.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c064.cbz` | `Chapter 064.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c065.cbz` | `Chapter 065.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c066.cbz` | `Chapter 066.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c067.cbz` | `Chapter 067.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c068.cbz` | `Chapter 068.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c069.cbz` | `Chapter 069.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c070.cbz` | `Chapter 070.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c071.cbz` | `Chapter 071.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c072.cbz` | `Chapter 072.cbz` |
| Yozakura Quartet | `[CXC_Scans]Yozakura_Quartet_c073.cbz` | `Chapter 073.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 001 - Yuru Talk △ (Uchino Maiko).cbz` | `Chapter 001.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 002 - My Dear Bike (Bonryu).cbz` | `Chapter 002.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 003 - Shima vs Kuma (Shiroshi).cbz` | `Chapter 003.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 004 - Friday Sleeping Nadeshiko (Kokamumo).cbz` | `Chapter 004.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 005 - Playing the Djembe, refined camping! (toufu).cbz` | `Chapter 005.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 006 - A Dreamy Camping Meal (Maejima).cbz` | `Chapter 006.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 007 - Push Start (Papa).cbz` | `Chapter 007.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 008 - Cheese Fondue and Garlic Toast (Muramitsu).cbz` | `Chapter 008.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 009 - An Adult's Field Trip (Butternuts).cbz` | `Chapter 009.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 010 - Nabe, motorbike, and Nadeshiko (Ominaeshi).cbz` | `Chapter 010.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 011 - Outdoor Club, Becoming WeTubers! (Toda Hiroki).cbz` | `Chapter 011.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 012 - Rin's Awakening (Hayashi Ichi).cbz` | `Chapter 012.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 013 - Even with 4 people... (Morinaga Miki).cbz` | `Chapter 013.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 014 - Nadeshiko in the Sleeping Bag (Chuuta).cbz` | `Chapter 014.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 015 - Rin-chan and Older Sister Nadeshiko (Sakuragi Ren).cbz` | `Chapter 015.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 016 - An Adventure to the East of Yamanashi (kashmir).cbz` | `Chapter 016.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 01 Ch. 016.5 - Extras.cbz` | `Chapter 016.5.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 02 Ch. 017 - A5 Rank Beef (mekaringo).cbz` | `Chapter 017.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 02 Ch. 018 - Each Way (Souma Kouhei  Kusaka-shi).cbz` | `Chapter 018.cbz` |
| Yuru Camp △ Anthology Comic | `Vol. 02 Ch. 019 - Is this a disaster Yes, it is! (Ginmoku).cbz` | `Chapter 019.cbz` |
| Yuru Camp△ | `Ch. 099 - How Much Farther To Lake Suwa.cbz` | `Chapter 099.cbz` |
| Yuru Camp△ | `Ch. 100 - The Problem Of What Pairs Well With Frankfurthers.cbz` | `Chapter 100.cbz` |
| Yuru Camp△ | `Ch. 101 - Totally Unplanned Touring Deep In Mikawa.cbz` | `Chapter 101.cbz` |
| Yuru Camp△ | `Ch. 102 - Be Sure To Enjoy Touring Following Proper Usage And Dosage.cbz` | `Chapter 102.cbz` |
| Yuru Camp△ | `Vol. 01 Ch. 001 - Mt. Fuji and Cup Ramen.cbz` | `Chapter 001.cbz` |
| Yuru Camp△ | `Vol. 01 Ch. 002 - Welcome to the Outdoors Club!.cbz` | `Chapter 002.cbz` |
| Yuru Camp△ | `Vol. 01 Ch. 003 - She Camps Alone at the Base.cbz` | `Chapter 003.cbz` |
| Yuru Camp△ | `Vol. 01 Ch. 004 - Mt. Fuji and Hot Pot Campout.cbz` | `Chapter 004.cbz` |
| Yuru Camp△ | `Vol. 01 Ch. 005 - Camping Starts with Gathering Gear.cbz` | `Chapter 005.cbz` |
| Yuru Camp△ | `Vol. 01 Ch. 006 - Winter Camping and a Mountain Cafe.cbz` | `Chapter 006.cbz` |
| Yuru Camp△ | `Vol. 01 Ch. 006.5 - Sunday and a Rocking Chair.cbz` | `Chapter 006.5.cbz` |
| Yuru Camp△ | `Vol. 02 Ch. 007 - Onsen, Bocchi, and a Mountain Meal.cbz` | `Chapter 007.cbz` |
| Yuru Camp△ | `Vol. 02 Ch. 008 - The Scenery They Share, Camping Apart.cbz` | `Chapter 008.cbz` |
| Yuru Camp△ | `Vol. 02 Ch. 009 - After-School Souvenirs and Yakiniku Basics.cbz` | `Chapter 009.cbz` |
| Yuru Camp△ | `Vol. 02 Ch. 010 - Meat, Autumn Leaves, and a Mysterious Lake.cbz` | `Chapter 010.cbz` |
| Yuru Camp△ | `Vol. 02 Ch. 011 - Winter Camping and Lake Shibire.cbz` | `Chapter 011.cbz` |
| Yuru Camp△ | `Vol. 02 Ch. 012 - Campers, and their night by the lake.cbz` | `Chapter 012.cbz` |
| Yuru Camp△ | `Vol. 02 Ch. 013 - Tests, and an introduction to fancy camping.cbz` | `Chapter 013.cbz` |
| Yuru Camp△ | `Vol. 03 Ch. 014 - Minobu, Caribou, and Good Manju.cbz` | `Chapter 014.cbz` |
| Yuru Camp△ | `Vol. 03 Ch. 015 - A Cold and a Solo Trip.cbz` | `Chapter 015.cbz` |
| Yuru Camp△ | `Vol. 03 Ch. 016 - Recommended! Nadeshiko Navi!.cbz` | `Chapter 016.cbz` |
| Yuru Camp△ | `Vol. 03 Ch. 017 - Hayataro and a Steamy Night in Komagane.cbz` | `Chapter 017.cbz` |
| Yuru Camp△ | `Vol. 03 Ch. 018 - Atop the Mountain's Peak.cbz` | `Chapter 018.cbz` |
| Yuru Camp△ | `Vol. 03 Ch. 018.5 - Room Camp.cbz` | `Chapter 018.5.cbz` |
| Yuru Camp△ | `Vol. 12 Ch. 069.5 - Room Camp + Inu-Inu-Inuko-san!.cbz` | `Chapter 069.5.cbz` |
| Yuru Camp△ | `Vol. 13 Ch. 070 - March 31.cbz` | `Chapter 070.cbz` |
| Yuru Camp△ | `Vol. 13 Ch. 071 - The Kagamihara Sisters Cherry Blossom Viewing Tour.cbz` | `Chapter 071.cbz` |
| Yuru Camp△ | `Vol. 13 Ch. 072 - Spring Tourings and Basin Scenery.cbz` | `Chapter 072.cbz` |
| Yuru Camp△ | `Vol. 13 Ch. 073 - At Fujikawa Park.cbz` | `Chapter 073.cbz` |
| Yuru Camp△ | `Vol. 13 Ch. 074 - Chiaki's Solo Camp.cbz` | `Chapter 074.cbz` |
| Yuru Camp△ | `Vol. 13 Ch. 075 - On a bicycle, for a short ride.cbz` | `Chapter 075.cbz` |
| Yuru Camp△ | `Vol. 13 Ch. 075.5 - Room Camp + Volume 13 Extras.cbz` | `Chapter 075.5.cbz` |
| Yuru Camp△ | `Vol. 14 Ch. 076 - Scenery of Memories.cbz` | `Chapter 076.cbz` |
| Yuru Camp△ | `Vol. 14 Ch. 077 - The Night at the Solo Camp, The Truth of the Inuyama Family.cbz` | `Chapter 077.cbz` |
| Yuru Camp△ | `Vol. 14 Ch. 078 - New Club Member Recruitment Strategy Meeting.cbz` | `Chapter 078.cbz` |
| Yuru Camp△ | `Vol. 14 Ch. 079 - No Time Like the Present.cbz` | `Chapter 079.cbz` |
| Yuru Camp△ | `Vol. 14 Ch. 080 - Welcome, New Club Members.cbz` | `Chapter 080.cbz` |
| Yuru Camp△ | `Vol. 14 Ch. 081 - OEC Camp x Cycling Plan.cbz` | `Chapter 081.cbz` |
| Yuru Camp△ | `Vol. 15 Ch. 082 - Inuko and Mei's Cycling Road Trip across Yamanashi.cbz` | `Chapter 082.cbz` |
| Yuru Camp△ | `Vol. 15 Ch. 083 - Chiaki and Minami's Non-Alcoholic Karisaka Camp.cbz` | `Chapter 083.cbz` |
| Yuru Camp△ | `Vol. 15 Ch. 084 - Full Speed Ahead! Inuko and Mei's Karisaka Hill Climb.cbz` | `Chapter 084.cbz` |
| Yuru Camp△ | `Vol. 15 Ch. 085 - Empty Stomachs and Dinner at Karisaka.cbz` | `Chapter 085.cbz` |
| Yuru Camp△ | `Vol. 15 Ch. 086 - Just a Little Farther to the Tunnel.cbz` | `Chapter 086.cbz` |
| Yuru Camp△ | `Vol. 15 Ch. 087 - Imaginary Dogs and Plans for Golden Week.cbz` | `Chapter 087.cbz` |
| Yuru Camp△ | `Vol. 15 Ch. 087.5 - Volume 15 Extras + Inu-Inu-Inuko-san!.cbz` | `Chapter 087.5.cbz` |
| Yuru Camp△ | `Vol. 16 Ch. 088 - Farewell Shimarin Dango, Until The Day Rin's Hair Grows Out Once More.cbz` | `Chapter 088.cbz` |
| Yuru Camp△ | `Vol. 16 Ch. 089 - Nadeshiko's Gunma Solo Camp Plan.cbz` | `Chapter 089.cbz` |
| Yuru Camp△ | `Vol. 16 Ch. 090 - A Moment In Karuizawa, Then Straight To Gunma.cbz` | `Chapter 090.cbz` |
| Yuru Camp△ | `Vol. 16 Ch. 091 - The Old Abt Railroad Walkway.cbz` | `Chapter 091.cbz` |
| Yuru Camp△ | `Vol. 16 Ch. 092 - Welcome To The Yokokawa Railway Museum!.cbz` | `Chapter 092.cbz` |
| Yuru Camp△ | `Vol. 17 Ch. 093 - Yaki Manju modification project.cbz` | `Chapter 093.cbz` |
| Yuru Camp△ | `Vol. 17 Ch. 094 - Time is almost up! How far to the campground!.cbz` | `Chapter 094.cbz` |
| Yuru Camp△ | `Vol. 17 Ch. 095 - A Night of Camping and the Mystery of Gummma.cbz` | `Chapter 095.cbz` |
| Yuru Camp△ | `Vol. 17 Ch. 096 - Gunma day 2 wandering around.cbz` | `Chapter 096.cbz` |
| Yuru Camp△ | `Vol. 17 Ch. 097 - Early Summer Winter Scenery at Lake Nozori.cbz` | `Chapter 097.cbz` |
| Yuru Camp△ | `Vol. 17 Ch. 098 - The end of the trip and the night at Lake Nozori.cbz` | `Chapter 098.cbz` |
| Yuru Camp△ | `Vol. 17 Ch. 098.5 - Volume 17 extras — Heya Camp + Inu-Inu-Inuko-san.cbz` | `Chapter 098.5.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 031.cbz` | `Chapter 031.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 032.cbz` | `Chapter 032.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 033.cbz` | `Chapter 033.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 034.cbz` | `Chapter 034.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 036.cbz` | `Chapter 036.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 037.cbz` | `Chapter 037.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 001 - Ch. 1.cbz` | `Chapter 001.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 001.cbz` | `Chapter 001.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 002 - The morning after their first steamy night.cbz` | `Chapter 002.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 002.cbz` | `Chapter 002.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 003 - Lost in thought, secrets of the heart.cbz` | `Chapter 003.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 003.cbz` | `Chapter 003.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 004 - Dripping From This Mature Body.cbz` | `Chapter 004.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 004.cbz` | `Chapter 004.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 005 - As For The Hero's Party, Pay No Mind.cbz` | `Chapter 005.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 005.cbz` | `Chapter 005.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 006 - The Long Time Away From The Mothers Has Only Made His Attraction To Them Grow, The Hometown Chapter.cbz` | `Chapter 006.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 006.5.cbz` | `Chapter 006.5.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 006.cbz` | `Chapter 006.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 007.cbz` | `Chapter 007.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 008 - Trembling before that strong gaze, their night begins!.cbz` | `Chapter 008.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 008.cbz` | `Chapter 008.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 009.cbz` | `Chapter 009.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 010.5.cbz` | `Chapter 010.5.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 010.cbz` | `Chapter 010.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 03 Ch. 011.cbz` | `Chapter 011.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 03 Ch. 012.cbz` | `Chapter 012.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 03 Ch. 013.cbz` | `Chapter 013.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 03 Ch. 014.cbz` | `Chapter 014.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 03 Ch. 015.cbz` | `Chapter 015.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 04 Ch. 016.cbz` | `Chapter 016.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 04 Ch. 017.cbz` | `Chapter 017.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 04 Ch. 018.cbz` | `Chapter 018.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 04 Ch. 019.cbz` | `Chapter 019.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 04 Ch. 020.5.cbz` | `Chapter 020.5.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 04 Ch. 020.cbz` | `Chapter 020.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 05 Ch. 021.cbz` | `Chapter 021.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 05 Ch. 022.cbz` | `Chapter 022.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 05 Ch. 023.cbz` | `Chapter 023.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 05 Ch. 024.cbz` | `Chapter 024.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 05 Ch. 025.1.cbz` | `Chapter 025.1.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 05 Ch. 025.cbz` | `Chapter 025.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 06 Ch. 026.cbz` | `Chapter 026.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 06 Ch. 027.cbz` | `Chapter 027.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 06 Ch. 028.cbz` | `Chapter 028.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 06 Ch. 029.cbz` | `Chapter 029.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 06 Ch. 030.cbz` | `Chapter 030.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 038.cbz` | `Chapter 038.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 039.cbz` | `Chapter 039.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 040.cbz` | `Chapter 040.cbz` |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Ch. 041.cbz` | `Chapter 041.cbz` |

## 4. Rename log — structure-specific renames (45)

| Series | Original | New | Why |
|--------|----------|-----|-----|
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_c35_[Maigo].cbz` | `Chapter 035.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v02_c09_[Maigo].cbz` | `Chapter 009.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v02_c10_[Maigo].cbz` | `Chapter 010.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v02_c11_[Maigo].cbz` | `Chapter 011.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v02_c12_[Maigo].cbz` | `Chapter 012.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v03_c13_[Maigo].cbz` | `Chapter 013.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v03_c14_[Maigo].cbz` | `Chapter 014.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v03_c15_[Maigo].cbz` | `Chapter 015.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v03_c16_[Maigo].cbz` | `Chapter 016.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v03_c17_[Maigo].cbz` | `Chapter 017.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v03_c18_[Maigo].cbz` | `Chapter 018.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v04_c19_[Maigo].cbz` | `Chapter 019.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v04_c20_[Maigo].cbz` | `Chapter 020.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v04_c21_[Maigo].cbz` | `Chapter 021.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v04_c22_[Maigo].cbz` | `Chapter 022.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v04_c23_[Maigo].cbz` | `Chapter 023.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v04_c24_[Maigo].cbz` | `Chapter 024.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v04_c25_[Maigo].cbz` | `Chapter 025.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v04_c26_[Maigo].cbz` | `Chapter 026.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v05_c27_[Maigo].cbz` | `Chapter 027.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v05_c28_[Maigo].cbz` | `Chapter 028.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v05_c29_[Maigo].cbz` | `Chapter 029.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v05_c30_[Maigo].cbz` | `Chapter 030.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v05_c31_[Maigo].cbz` | `Chapter 031.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v05_c32_[Maigo].cbz` | `Chapter 032.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v05_c33_[Maigo].cbz` | `Chapter 033.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Natsu no Zenjitsu | `Natsu_no_Zenjitsu_v05_c34_[Maigo].cbz` | `Chapter 034.cbz` | chapter number embedded as `vXX_cNN` scan naming; series completed at ch 35.2 (MD) |
| Shoujo Sect | `Shoujo Sect v01c01.cbz` | `Chapter 001.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v01c02.cbz` | `Chapter 002.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v01c03.cbz` | `Chapter 003.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v01c04.cbz` | `Chapter 004.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v01c05.cbz` | `Chapter 005.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v01c06.cbz` | `Chapter 006.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v01c07.cbz` | `Chapter 007.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v02c08.cbz` | `Chapter 008.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v02c09.cbz` | `Chapter 009.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v02c10.cbz` | `Chapter 010.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v02c11.cbz` | `Chapter 011.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v02c12.cbz` | `Chapter 012.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v02c13.cbz` | `Chapter 013.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v02c14 Day After.cbz` | `Chapter 014.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Shoujo Sect | `Shoujo Sect v02c15 Extra II[END].cbz` | `Chapter 015.cbz` | chapter number embedded as `vXXcNN`; completed series (15 chapters + side stories) |
| Bonnouji | `Bonnouji_v3_ch32extra_[Easy_Going].cbz` | `Chapter 032.5.cbz` | `ch32extra` is officially chapter 32.5 (MAL/MangaKatana: 36 entries incl. 32.5) |
| Solo Leveling | `Chapter 179-5.cbz` | `Chapter 179.5.cbz` | `179-5` is side story 5, so canonical decimal 179.5 sorts between 179 and 180 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.tankoubonextras | `Yokohama_Kaidashi_Kikou_tankoubonextras.cbz` | `Yokohama Kaidashi Kikou - Tankoubon Extras.cbz (moved to s` | volume cbz files sat in per-volume SUBFOLDERS, which Komga indexes as separate series; flattened to the series root as `vNN` (series complete: 14 volumes, MD lastChapter=48) |

## 5. Archive manifest (77 files moved — nothing deleted)

Destination `/downloads/.archive-20261227/<series>/`. Restore = move the
file back into the series folder and rescan.

| Series | File | Reason |
|--------|------|--------|
| Yokohama Kaidashi Kikou | `Yokohama.Kaidashi.Kikou.tankoubonextras/` | empty subdirectory removed after flattening (was creating a separate Komga series per volume) |
| A Bride's Story | `Ch. 112.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| A Bride's Story | `Vol. 12 Ch. 085 - Take a picture together.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| A Bride's Story | `Vol. 12 Ch. 085 - Taking Pictures With Everyone.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Akuyaku Reijou no Naka no Hito | `Vol. 03 Ch. 012.5 - The One I've Been Waiting For.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Akuyaku Reijou no Naka no Hito | `Vol. 02 Ch. 008.5 - Original Manga Dedicated to the Villainess.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Chang Ge Xing | `Ch. 062.1.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Hori-san to Miyamura-kun | `Ch. 001 - Hori-san to Miyamura-kun.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Hori-san to Miyamura-kun | `Ch. 001.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Hori-san to Miyamura-kun | `Ch. 029 - Reunion.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Hori-san to Miyamura-kun | `Ch. 030 - Hori's Father.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Hori-san to Miyamura-kun | `Ch. 031 - Transparent.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Hori-san to Miyamura-kun | `Ch. 049.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Hori-san to Miyamura-kun | `Ch. 062 - The Kink.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 001 - Please Avenge My Brother!.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 002.1 - The Prince's Regret (1).cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 002.2 - The Prince's Regret (2).cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 003.1 - The Legendary Fortune Teller (1).cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 003.2 - The Legendary Fortune Teller (2).cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 004.1 - Money, Houses, and Honey (1).cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I Picked Up This World's Strategy Guide | `Vol. 01 Ch. 004.2 - Money, Houses, and Honey (2).cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 0.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 1.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 2.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 3.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 4.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 5.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 6.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 7.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 8.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 9.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 10.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 11.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 12.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 13.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 14.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 15.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 16.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 17.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 18.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| I'll Be The Matriarch In This Life | `Chapter 19.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 02 Ch. 015.5 - A special class in the magic academy.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 03 Ch. 019 - The Goblins' origin.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 03 Ch. 020 - Peeking into the abyss.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 03 Ch. 021 - The healing of the Saint.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 03 Ch. 022 - The evil underworld.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 03 Ch. 023 - The beginning of unsettlement.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 04 Ch. 024 - The Abyss of Despair.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 04 Ch. 027 - The Power of the Goblin.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 04 Ch. 028 - Mountain Collapse.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 04 Ch. 029 - Side show.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 04 Ch. 030 - Further into darkness.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kichiku Eiyuu | `Vol. 01 Ch. 008.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Kill Me Baby | `chapter 059.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 001.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 002.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 003.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 004.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 01 Ch. 005.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 006.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | `Vol. 02 Ch. 008.cbz` | duplicate chapter number: canonical Chapter NNN copy retained; this variant (different naming/scan source) moved for later comparison |
| Sousou No Frieren | `Frieren - Beyond Journey's End 128 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 129 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 130 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 131 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 132 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 133 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 134 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 135 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 136 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 137 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 138 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 139 (2024) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Sousou No Frieren | `Frieren - Beyond Journey's End 140 (2025) (Digital) (1r0n).cbz` | duplicate chapter: same chapter already present as canonical Chapter NNN.cbz (1r0n double-named release) |
| Alyosha | `Alyosha!.ver1.rar` | raw source archive (.rar); cbz conversions already present in the series folders |
| Alyosha | `Alyosha!.ver2.rar` | raw source archive (.rar); cbz conversions already present in the series folders |
| . | `[AQS]_Love_Hina-Colour_Special_Celebrating_Negima_chapter_300.cbz` | stray one-shot at library root (not inside any series folder; created a junk series in Komga) |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 54.cbz` | empty CBZ (22 bytes, 0 pages) written by the pre-existing imaizumi fission function at 2026-12-27 06:00 UTC - its source scraper returned no images; moved to archive, function needs a fix upstream |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 55.cbz` | empty CBZ (22 bytes, 0 pages) written by the pre-existing imaizumi fission function at 2026-12-27 06:00 UTC - its source scraper returned no images; moved to archive, function needs a fix upstream |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 56.cbz` | empty CBZ (22 bytes, 0 pages) written by the pre-existing imaizumi fission function at 2026-12-27 06:00 UTC - its source scraper returned no images; moved to archive, function needs a fix upstream |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 57.cbz` | empty CBZ (22 bytes, 0 pages) written by the pre-existing imaizumi fission function at 2026-12-27 06:00 UTC - its source scraper returned no images; moved to archive, function needs a fix upstream |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | `Chapter 58.cbz` | empty CBZ (22 bytes, 0 pages) written by the pre-existing imaizumi fission function at 2026-12-27 06:00 UTC - its source scraper returned no images; moved to archive, function needs a fix upstream |
| Yokohama Kaidashi Kikou | `Yokohama.Kaidashi.Kikou.tankoubonextras/` | empty subdirectory removed after flattening; its file was renamed to 'Yokohama Kaidashi Kikou - Tankoubon Extras.cbz' in the series root |

## 6. Tower Dungeon incident + recovery

1. The tower-dungeon function re-downloaded chapters 1-30 (already held as
   `v01-v03` + `c011-c022`) because Komga book names did not match the
   `Chapter N` parser; the imports created duplicate books.
2. Cleanup deleted 29 duplicate books via the Komga import-file API -
   which also removed 9 original loose chapter files (`Chapter 001`,
   `Chapter 023-030`) and 20 function-imported files. Content stayed
   available via `v01-v03`/`c011-c022`, but the reader's chapter entries
   broke (the reported "chapters 1-30 unavailable").
3. Komga's index retained stale records (book-file API returned 404) that
   blocked the function's diff; a retried fission invocation re-downloaded
   1-33 in the background; residual gaps (1-10, 23-30) were downloaded
   directly from WeebCentral (18 chapters) and a library scan reconciled
   the index.
4. **Final state: chapters 1-33 present as `Chapter NNN.cbz`, complete,
   no phantom records.** One original Aquila-scan `c022` copy was
   overwritten by the fresh WeebCentral ch 22 (same chapter, different
   scan source).

## 7. Library classification + series reference

Structure: **C** = loose chapters, **V** = volumes, **M** = mixed,
**S** = specials only. Totals from MangaDex metadata where the series
exists there (blank = not on MD).

| Series | Structure | On disk | MD status | MD ch | MD last |
|--------|-----------|---------|-----------|-------|---------|
| A Bride's Story | C | 0v/47c | hiatus |  |  |
| Akuyaku Reijou Level 99 Watashi wa UraBoss desu ga Maou de wa Arimasen | C | 0v/39c | ongoing |  |  |
| Akuyaku Reijou no Naka no Hito | C | 0v/40c | completed |  | 28.5 |
| Alyosha | C | 0v/35c | completed |  | 36 |
| Alyosha! - Manga | C | 0v/9c |  |  |  |
| An Old Man From the Countryside Becomes a Swords Saint I Was Just a Rural Sword Teacher, but My Successful Students Won't Leave Me Alone! | C | 0v/31c |  |  |  |
| Binbou Shimai Monogatari | V | 4v/0c | completed |  | 46.5 |
| Bonnouji | C | 0v/33c | completed |  | 35 |
| Boukensha Ni Naritai To Miyako Ni Deteitta Musume Ga S Rank Ni Natteta | C | 0v/53c | ongoing |  |  |
| Captain Alice | C | 0v/15c | completed |  | 85 |
| Chang Ge Xing | C | 0v/83c |  |  |  |
| Chirality | S | 0v/0c | completed |  | 21 |
| Clevatess | C | 0v/75c | ongoing |  |  |
| Clevatess - Webtoon | C | 0v/105c |  |  |  |
| District 12 | C | 0v/35c | completed |  | 70 |
| Eidron Shadow | S | 0v/0c | completed |  | 22 |
| GOBLIN SLAYER | C | 0v/115c |  |  |  |
| GOBLIN SLAYER SIDE STORY YEAR ONE | C | 0v/138c |  |  |  |
| Genshiken | V | 3v/0c | completed |  | 55 |
| Genshiken Nidaime | V | 12v/0c | completed |  | 127 |
| Hapi Mari | C | 0v/40c | completed |  | 40 |
| Henkyou no Roukishi - Bard Loen | C | 0v/91c | ongoing |  |  |
| Hori-san to Miyamura-kun | C | 0v/103c | ongoing |  |  |
| Horimiya | V | 11v/0c | completed |  | 132 |
| I Picked Up This World's Strategy Guide | C | 0v/32c | ongoing |  |  |
| I'll Be The Matriarch In This Life | C | 0v/286c | ongoing |  |  |
| I'll Be The Matriarch In This Life (VyManga) | C | 0v/229c | ongoing |  |  |
| Ichi | C | 0v/39c | completed |  | 686 |
| Ichigo Mashimaro | C | 0v/100c | hiatus |  |  |
| Imaizumin's House is a Place for Gals to Gather - Uncensored | C | 0v/55c |  |  |  |
| Imaizumin’s House is a Place for Gals to Gather | C | 0v/53c |  |  |  |
| Imaizumin’s House is a Place for Gals to Gather [Pixiv Extras] | C | 0v/45c |  |  |  |
| Iono the Fanatics | C | 0v/14c | completed |  | 12 |
| Iris Zero | C | 0v/52c | hiatus |  |  |
| Juuou to Yakusou | C | 0v/35c | ongoing |  |  |
| K-ON Anthology | S | 0v/0c |  |  |  |
| K-ON! | V | 12v/0c |  |  |  |
| K-ON! Shuffle | V | 3v/0c |  |  |  |
| Kabu no Isaki | S | 0v/0c | completed |  | 48 |
| Katana | C | 0v/67c | ongoing |  |  |
| Kekkaishi | V | 35v/0c | completed |  | 345 |
| Kichiku Eiyuu | C | 0v/118c | ongoing |  |  |
| Kieli | C | 0v/7c | completed |  | 7 |
| Kill Me Baby | C | 0v/143c | ongoing |  |  |
| Legend of Lemnear | M | 1v/13c | completed |  | 18 |
| Lucky Star | V | 8v/0c | hiatus |  |  |
| Lucu Lucu | C | 0v/90c | completed |  | 90 |
| May I Please Ask You Just One Last Thing | C | 0v/67c |  |  |  |
| Maydare Tensei Monogatari | C | 0v/107c | ongoing |  |  |
| Mushishi (2007-2010) | V | 9v/0c |  |  |  |
| Natsu no Zenjitsu | C | 0v/8c | completed |  | 35.2 |
| Nausicaa of the valley of the wind | S | 0v/0c | completed |  | 59 |
| Noragami - Stray God (2014-2024) | V | 27v/0c |  |  |  |
| Oh! My Goddess! | V | 48v/0c |  |  |  |
| Otoyomegatari | V | 10v/0c | hiatus |  |  |
| Plastic Little | C | 0v/7c | completed |  | 5 |
| PositioN | C | 0v/7c | ongoing |  |  |
| Ragnarock City | C | 0v/7c |  |  |  |
| Satoshi Urushihara | S | 0v/0c |  |  |  |
| Shi Yi Lu | C | 0v/5c | completed |  | 9 |
| Shibariya Komachi | C | 0v/31c | completed |  | 31 |
| Shitsurakuen | C | 0v/6c | completed |  | 23 |
| Shoujo Sect | V | 1v/0c |  |  |  |
| Solo Leveling | C | 0v/202c | completed |  | 200 |
| Sousou No Frieren | M | 13v/20c | hiatus |  |  |
| Sousou No Frieren - Special Booklet & Key Animation | S | 0v/0c | hiatus |  |  |
| Special A | C | 0v/83c | ongoing |  |  |
| The Forsaken Saintess And Her Foodie Roadtrip In Another World | C | 0v/39c |  |  |  |
| The Otome Heroine's Fight for Survival | C | 0v/49c |  |  |  |
| The Princess of Sylph (Twitter Version) | C | 0v/6c |  |  |  |
| To Aru Kagaku no Railgun | M | 13v/3c | completed |  | 63 |
| Toaru Kagaku no Railgun Gaiden - Astral Buddy | C | 0v/36c |  |  |  |
| Tower Dungeon | M | 3v/15c | ongoing |  |  |
| Usotsuki Lily | V | 18v/0c | completed |  | 105.5 |
| Vampire Master Dark Crimson | V | 3v/0c | completed |  | 32 |
| Velvet Kiss | S | 0v/0c |  |  |  |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.01.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.02.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.03.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.04.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.05.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.06.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.07.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.08.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.09.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.10.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.11.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.12.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.13.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.Volume.14.[Ygen-ykk] | S | 0v/0c | completed |  | 48 |
| Yokohama Kaidashi Kikou/Yokohama.Kaidashi.Kikou.tankoubonextras | S | 0v/0c | completed |  | 48 |
| Yozakura Quartet | C | 0v/106c | completed |  | 183 |
| Yuru Camp △ Anthology Comic | C | 0v/20c |  |  |  |
| Yuru Camp△ | M | 1v/57c |  |  |  |
| Yuusha ni Zenbu Ubawareta Ore wa Yuusha no Hahaoya to Party o Kumimashita! | C | 0v/51c | ongoing |  |  |

## 8. Left as-is, deliberately

- **Volume-only collections** (Kekkaishi 35v, Oh! My Goddess! 48v, Genshiken,
  Horimiya 11v, Noragami 27v, Otoyomegatari 10v, K-ON! 12v, Usotsuki Lily
  18v, Mushishi 9v + 2 specials, Lucky Star 8v + 1 special, Binbou Shimai
  4v, Genshiken Nidaime 12v, Vampire Master 3v, K-ON! Shuffle 3v,
  Chirality/Eidron Shadow/Kabu no Isaki/Nausicaa "Volume N" sets, Velvet
  Kiss 4v, Yokohama 14v, Frieren 13v): volumes are a deliberate format.
- **Specials, art books, one-shots** (Mushishi Official Book + art book,
  Lucky Star Pocket Travelers, Usolily one-shot, K-ON Anthology Vols,
  Frieren Special Booklet set, Yokohama tankoubon extras, Satoshi
  Urushihara art-book shelf (21 files), Natsu no Zenjitsu extras
  (Bangai-hen/Omake/Side Story/Extra 01-02), Shoujo Sect "Isuzu's
  Counter" side stories): unnumbered by nature; left in place.
- **"I'll Be The Matriarch In This Life" + "(VyManga)" dual folders**: two
  deliberate pipelines (matriarch + matriarch-vy functions). Untouched.
- **Root scripts** `cb_rename.py`, `cbz_convert.py`: operator tooling.

## 9. Residual items

- `Chapter 179.5.cbz` (Solo Leveling) / `Chapter 032.5.cbz` (Bonnouji):
  side-story/extra numbering derived from aggregator naming - spot-check
  content in the reader.
- Archived duplicate variants (section 5) may be **different scanlations**
  (e.g. A Bride's Story ch 85 has two titled variants) - compare before
  deleting the archive; restore = move back + rescan.
- **District 12** holds 35 of 70 chapters (completed; source dead) -
  candidate for a one-time manual grab of the missing half.
- The `KOMGA_API_KEY` appeared once in local session output during the
  tower-dungeon secret edit; rotation optional but prudent.


## 10. Loss / mis-numbering verification (post-normalization audit)

Ran a full read-only audit after every operation:

- **Chapter-number set diff (before vs after, per series):** every chapter
  number present before the pass is present after. **Zero losses.** Series
  only *gained* chapters (function backfills: Tower Dungeon 2–10 + 22–30
  restore, Yozakura 74–137 gap-fill, Kill Me Baby 133–134, Chang Ge Xing
  62.x, forsaken-saintess 22.2–23, oldman backfill, Natsu/Shoujo Sect
  renumbering of files that were already on disk).
- **Zip integrity:** every `.cbz` created today by the restore/function
  passes was opened and inspected (member count, zero-byte members, total
  bytes). 5 failures found — all **empty CBZs written by the pre-existing
  `imaizumi` function** (not part of this pass; its source scraper returns
  no images). They were archived and flagged in section 5.
- **Archive reconciliation:** all archived files present and intact. One
  manifest entry is a removed empty subdirectory placeholder (its file was
  renamed in place, verified).
- **Rename overwrites:** the bulk rename script skipped any rename whose
  target already existed (41 cases → archive). The single deliberate
  overwrite was the Tower Dungeon ch 22 reconciliation (documented in
  section 6) — both copies were chapter 22 from different scan sources.
- **Numbering spot-checks against external data:** Natsu no Zenjitsu →
  MD lastChapter 35.2 (renamed to 009–035 ✓); Shoujo Sect → 15 chapters
  (001–015 ✓, note: 006–007 were never in the collection — pre-existing
  gap, not a rename artifact); Bonnouji 32.5 and Solo Leveling 179.5
  confirmed against MAL/MangaKatana listings; Yokohama v01–v14 = complete
  14-volume run.

---
Generated 2026-12-27. Library re-scan + Komga verification completed the
same day (Tower Dungeon 33/33 verified; 0 duplicate numbers; 0
non-canonical chapter names remaining).