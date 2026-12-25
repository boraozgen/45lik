# Soundcheck

Site for Soundcheck, a homemade music timeline card game. Each edition (e.g. `tr` = Türkçe) has its own card list in `cards/<code>.json`.

Each card's QR code points to `https://soundcheck.ozgen.me/?trNNNN` (edition code + card number; a bare number means `tr`).
`index.html` looks the card up in `cards/<code>.json` and opens the song.

To change a song's link, edit the edition's JSON file. Printed cards keep working.

## Making cards (`tools/`)

- `sarkilar.csv`: the song list (`no,yil,sanatci,sarki,link`). Card numbers are in random order, so the number shown on screen gives no hint about the year. Once printed, numbers are permanent: add new songs at the end (0121, 0122, …) and never reuse a number.
- `spotify_eslestir.py`: fills empty `link` cells with the exact Spotify track and writes `eslesme_raporu.csv` to check years and matches. Needs Spotify API credentials (client credentials flow).
- `kartlari_olustur.py`: writes the printable PDF (`tools/soundcheck-<edition>-v<version>.pdf`) and `cards/<edition>.json`. Game name, edition, edition code, version and site address are set at the top of the script.

```
pip install -r tools/requirements.txt
python3 tools/spotify_eslestir.py
python3 tools/kartlari_olustur.py
```

Print double-sided, flip on long edge, and cut along the grey lines. Commit and push `cards/<edition>.json` after any change.
