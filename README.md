# Soundcheck

Site for Soundcheck, a homemade music timeline card game. Each edition (e.g. `tr` = Türkçe) has its own card list in `cards/<code>.json`.

Each card's QR code points to `https://boraozgen.github.io/soundcheck-game/?trNNNN` (edition code + card number; a bare number means `tr`).
`index.html` looks the card up in `cards/<code>.json` and opens the song.

To change a song's link, edit the edition's JSON file. Printed cards keep working.
